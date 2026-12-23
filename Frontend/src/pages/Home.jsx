/**
 * Home Component
 * 
 * Main dashboard component that displays real-time health and motion data.
 * Handles Bangle.js watch connection, 3D visualization, and data charting.
 * 
 * @module Home
 */

import React, { useRef, useState, useEffect } from 'react';
import {
  init3D, initChart, update3DCube,
  connectToBangle, disconnectFromBangle, setCurrentUser
} from '../js/Home';
import axios from 'axios';
import { FaBluetoothB, FaHeartPulse, FaTriangleExclamation, FaCloudArrowUp } from 'react-icons/fa6';
import Spinner from '../components/Spinner';

// Same limits as the caregiver app and the backend threshold (>110 is hyperactive).
const HR_WARNING_BPM = 90;
const HR_HYPER_BPM = 110;
// Reset the "connecting" state if the watch never answers.
const CONNECT_TIMEOUT_MS = 30000;
// Matches the backend POST made in js/Home.js.
const SEND_URL_SUFFIX = '/receive';

const STATUS = {
  normal: { label: 'Normal', text: 'text-status-normal', bg: 'bg-status-normal/10' },
  warning: { label: 'Warning', text: 'text-status-warning', bg: 'bg-status-warning/10' },
  hyper: { label: 'Hyperactive', text: 'text-status-hyper', bg: 'bg-status-hyper/10' },
  off: { label: 'Disconnected', text: 'text-status-off', bg: 'bg-status-off/10' },
};

const getHeartStatus = (isConnected, bpm) => {
  if (!isConnected) return STATUS.off;
  if (bpm > HR_HYPER_BPM) return STATUS.hyper;
  if (bpm >= HR_WARNING_BPM) return STATUS.warning;
  return STATUS.normal;
};

/**
 * Home Component
 * 
 * @param {Object} props - Component props
 * @param {Function} props.setIsLoggedIn - Function to update authentication state
 * @returns {JSX.Element} The main dashboard component
 */
function Home() {
  // State for sensor data and connection status
  const [heartRate, setHeartRate] = useState(0);
  const [accelerometer, setAccelerometer] = useState([0, 0, 0]);
  const [isConnected, setIsConnected] = useState(false);
  const [isBangleAvailable, setIsBangleAvailable] = useState(true);
  // UI-only state for the connect button and the server-sync indicator
  const [isConnecting, setIsConnecting] = useState(false);
  const [connectError, setConnectError] = useState("");
  const [sendState, setSendState] = useState('idle'); // idle | sending | ok | failed
  const [lastSent, setLastSent] = useState(null);
  const connectTimerRef = useRef(null);

  // Refs for DOM elements and Three.js objects
  const chartContainerRef = useRef(null);
  const threeDContainerRef = useRef(null);
  const chartRef = useRef(null);
  const dpsRef = useRef([]); // Data points for the chart
  const sceneRef = useRef(null);
  const cameraRef = useRef(null);
  const rendererRef = useRef(null);
  const cubeRef = useRef(null);
  const connectionRef = useRef(null); // Web Bluetooth connection reference

  /**
   * Effect hook for component initialization and cleanup
   * - Initializes 3D scene and chart
   * - Sets up event listeners
   * - Handles cleanup on unmount
   */
  useEffect(() => {
    // Initialize 3D visualization if Three.js is available
    if (typeof THREE !== 'undefined' && threeDContainerRef.current) {
      init3D(sceneRef, cameraRef, rendererRef, cubeRef, threeDContainerRef);
      // Trigger resize after a short delay to ensure proper rendering
      setTimeout(() => window.dispatchEvent(new Event('resize')), 100);
    } else {
      console.warn("THREE.js is not loaded. Cannot initialize 3D cube.");
    }

    // Initialize chart if CanvasJS is available
    if (typeof CanvasJS !== 'undefined' && chartContainerRef.current) {
      initChart(chartRef, dpsRef, chartContainerRef);
    } else {
      console.warn("CanvasJS is not loaded. Cannot initialize chart.");
    }

    // Check for Bangle.js Puck.js library availability
    if (typeof window.Puck === 'undefined') {
      setIsBangleAvailable(false);
      console.error("Puck.js library is not available. Please ensure it is loaded.");
    } else {
      setIsBangleAvailable(true);
    }

    // Cleanup function for component unmount
    return () => {
      // Dispose of Three.js resources
      if (rendererRef.current) {
        if (sceneRef.current) {
          // Remove all objects from the scene
          while (sceneRef.current.children.length > 0) {
            sceneRef.current.remove(sceneRef.current.children[0]);
          }
        }
        rendererRef.current.dispose();
      }
      
      // Close the Web Bluetooth connection if it exists
      disconnectFromBangle(connectionRef);

      // Clear references to prevent memory leaks
      sceneRef.current = null;
      cameraRef.current = null;
      rendererRef.current = null;
      cubeRef.current = null;
    };
  }, []); // Empty dependency array means this runs once on mount

  /**
   * Watches the existing backend POST to drive the "sending" indicator.
   * Observes only; it does not change the request.
   */
  useEffect(() => {
    const isSendCall = (config) => Boolean(config?.url?.endsWith(SEND_URL_SUFFIX));
    const reqId = axios.interceptors.request.use((config) => {
      if (isSendCall(config)) setSendState('sending');
      return config;
    });
    const resId = axios.interceptors.response.use(
      (response) => {
        if (isSendCall(response.config)) {
          setSendState('ok');
          setLastSent(new Date());
        }
        return response;
      },
      (error) => {
        if (isSendCall(error?.config)) setSendState('failed');
        return Promise.reject(error);
      }
    );
    return () => {
      axios.interceptors.request.eject(reqId);
      axios.interceptors.response.eject(resId);
      clearTimeout(connectTimerRef.current);
    };
  }, []);

  /**
   * Effect hook to load and set the current user from localStorage
   * - Runs once on component mount
   * - Handles user data parsing and validation
   */
  useEffect(() => {
    const savedUser = localStorage.getItem("user");

    if (!savedUser) {
      console.warn("No user found in localStorage");
      return;
    }

    try {
      const user = JSON.parse(savedUser);

      if (user) {
        setCurrentUser(user);
      } else {
        console.warn("User object is malformed:", user);
      }
    } catch (e) {
      console.error("Error parsing user from localStorage:", e);
    }
  }, []); // Empty dependency array means this runs once on mount

  /**
   * Handler for Bangle.js watch connection
   * Initiates the Bluetooth connection and sets up data handlers
   */
  const handleConnect = () => {
    if (!isBangleAvailable) {
      setConnectError("Bluetooth library did not load. Reload the page and try again.");
      return;
    }
    setConnectError("");
    setIsConnecting(true);
    connectTimerRef.current = setTimeout(() => {
      setIsConnecting(false);
      setConnectError("Could not connect to the watch. Make sure it is on and nearby, then try again.");
    }, CONNECT_TIMEOUT_MS);

    const onConnectedChange = (value) => {
      clearTimeout(connectTimerRef.current);
      setIsConnecting(false);
      setIsConnected(value);
    };

    connectToBangle(
      onConnectedChange,
      chartRef,
      dpsRef,
      setHeartRate,
      setAccelerometer,
      update3DCube,
      sceneRef,
      cameraRef,
      rendererRef,
      cubeRef,
      connectionRef
    );
  };

  /**
   * Handler for disconnecting from Bangle.js watch
   * Closes the connection and updates UI state
   */
  const handleDisconnect = () => {
    disconnectFromBangle(connectionRef);
    setIsConnected(false);
    setSendState('idle');
  };

  const heartStatus = getHeartStatus(isConnected, heartRate);
  const [accX, accY, accZ] = accelerometer;
  const axes = [
    { id: 'barX', name: 'X', value: accX, color: 'bg-brand' },
    { id: 'barY', name: 'Y', value: accY, color: 'bg-status-warning' },
    { id: 'barZ', name: 'Z', value: accZ, color: 'bg-brand-dark' },
  ];

  const sendLabel = {
    idle: isConnected ? 'Waiting to send' : 'Not sending',
    sending: 'Sending to server...',
    ok: 'Sending to server',
    failed: 'Last send failed, retrying',
  }[sendState];
  const sendColor = { idle: 'text-muted', sending: 'text-brand', ok: 'text-status-normal', failed: 'text-status-hyper' }[sendState];

  return (
    <div className="mx-auto w-full max-w-5xl space-y-4 px-4 py-6">
      {/* Connection */}
      <section className="card flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between" aria-labelledby="conn-title">
        <div>
          <h2 id="conn-title" className="text-lg font-semibold">Watch connection</h2>
          <p className="mt-1 flex items-center gap-2 text-sm text-muted" role="status">
            <span
              className={`h-2.5 w-2.5 rounded-full ${isConnected ? 'bg-status-normal' : connectError ? 'bg-status-hyper' : 'bg-status-off'}`}
              aria-hidden="true"
            />
            {isConnecting
              ? 'Connecting... choose your watch in the Bluetooth prompt'
              : isConnected
                ? 'Watch is connected'
                : 'Watch is disconnected'}
          </p>
        </div>
        {isConnected ? (
          <button type="button" onClick={handleDisconnect} className="btn btn-secondary w-full sm:w-auto">
            Disconnect
          </button>
        ) : (
          <button
            type="button"
            onClick={handleConnect}
            disabled={isConnecting}
            className="btn btn-primary w-full sm:w-auto"
          >
            {isConnecting ? <Spinner /> : <FaBluetoothB aria-hidden="true" />}
            {isConnecting ? 'Connecting...' : connectError ? 'Try again' : 'Connect watch'}
          </button>
        )}
        {connectError && !isConnecting && (
          <p role="alert" className="flex items-start gap-2 text-sm text-status-hyper sm:basis-full">
            <FaTriangleExclamation className="mt-0.5 shrink-0" aria-hidden="true" />
            {connectError}
          </p>
        )}
      </section>

      {/* Heart rate + accelerometer */}
      <div className="grid gap-4 md:grid-cols-2">
        <section className="card" aria-labelledby="hr-title">
          <div className="flex items-center justify-between">
            <h2 id="hr-title" className="label">Heart rate</h2>
            <span className={`rounded-full px-3 py-1 text-xs font-semibold ${heartStatus.bg} ${heartStatus.text}`}>
              {heartStatus.label}
            </span>
          </div>
          <div className="mt-4 flex items-end gap-2" aria-live="polite">
            <FaHeartPulse size={32} className={`mb-2 ${heartStatus.text}`} aria-hidden="true" />
            <span className={`text-6xl font-bold leading-none ${heartStatus.text}`}>
              {isConnected && heartRate > 0 ? heartRate : '--'}
            </span>
            <span className="mb-1 text-base text-muted">BPM</span>
          </div>
          <p className="mt-3 text-sm text-muted">
            {isConnected ? (heartRate > 0 ? 'Live reading from the watch' : 'Waiting for the first reading...') : 'Connect your watch to see live readings'}
          </p>
        </section>

        <section className="card" aria-labelledby="acc-title">
          <h2 id="acc-title" className="label">Accelerometer</h2>
          <div className="mt-4 space-y-3">
            {axes.map(({ id, name, value, color }) => (
              <div key={name} className="flex items-center gap-3">
                <span className="w-5 text-sm font-semibold" aria-hidden="true">{name}</span>
                <div className="axis-track flex-1" role="img" aria-label={`${name} axis ${isConnected ? value.toFixed(2) : '0.00'} g`}>
                  <span id={id} className={`axis-bar ${color}`} />
                </div>
                <span className="w-14 text-right text-sm tabular-nums text-muted">{isConnected ? value.toFixed(2) : '0.00'} g</span>
              </div>
            ))}
          </div>
        </section>
      </div>

      {/* Orientation + chart */}
      <div className="grid gap-4 lg:grid-cols-3">
        <section className="card lg:col-span-1" aria-labelledby="3d-title">
          <h2 id="3d-title" className="label">Orientation</h2>
          <div className="mt-3 h-48 overflow-hidden">
            <div id="threeDContainer" ref={threeDContainerRef} className="flex h-full w-full justify-center" />
          </div>
        </section>

        <section className="card lg:col-span-2" aria-labelledby="chart-title">
          <h2 id="chart-title" className="label">Heart rate history</h2>
          <div className="relative mt-3 h-64 w-full" id="chartWrapper">
            <div ref={chartContainerRef} id="chartContainer" className="h-full w-full" />
            {!isConnected && dpsRef.current.length === 0 && (
              <p className="pointer-events-none absolute inset-0 flex items-center justify-center text-sm text-muted">
                No data yet. Connect your watch to start.
              </p>
            )}
          </div>
        </section>
      </div>

      {/* Server sync */}
      <section className="card flex items-center gap-3 !py-4" aria-label="Server sync status">
        <FaCloudArrowUp size={22} className={sendColor} aria-hidden="true" />
        <div className="flex-1" role="status">
          <p className={`text-sm font-semibold ${sendColor}`}>{sendLabel}</p>
          <p className="text-sm text-muted">
            {lastSent ? `Last sent at ${lastSent.toLocaleTimeString()}` : 'Nothing sent yet'}
          </p>
        </div>
      </section>
    </div>
  );
}

export default Home;
