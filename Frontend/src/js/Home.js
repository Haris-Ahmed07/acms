import { BACKEND_URL } from './config';
import { init3D, initChart, update3DCube, setBarPos, updateAccelerometer, updateHeartRate } from './DataVisualization';
import axios from 'axios';
import { clearSession, getAuthToken } from './auth';
export {
  init3D,
  initChart,
  update3DCube,
  setBarPos,
  updateAccelerometer,
  updateHeartRate
};

// 📥 Process incoming serial data from Bangle.js
export const processIncomingData = (
  line,
  setHeartRate,
  setAccelerometer,
  update3DCube,
  chartRef,
  dpsRef,
  sceneRef,
  cameraRef,
  rendererRef,
  cubeRef
) => {
  const d = line.split(",");
  if (d[0] === "A" && d.length === 4) {
    const [x, y, z] = [parseFloat(d[1]), parseFloat(d[2]), parseFloat(d[3])];
    latestData.accelerometer = [x, y, z];

    setAccelerometer([x, y, z]);
    updateAccelerometer(x, y, z);
    update3DCube(x, y, z, cubeRef, rendererRef, sceneRef, cameraRef);
  } else if (d[0] === "H" && d.length === 2) {
    const hr = parseInt(d[1], 10);
    // A bad line gives NaN. Keep the last good value and show nothing new for it.
    if (Number.isNaN(hr)) return;
    latestData.heartRate = hr;

    setHeartRate(hr);
    updateHeartRate(hr, setHeartRate, chartRef, dpsRef);
  }

  // ⏱ Trigger save (throttled to 1 Hz inside the function)
  saveSensorData();
};

// 🔗 Connect to Bangle.js
export const connectToBangle = (
  setIsConnected,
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
) => {
  if (typeof window.Puck === "undefined") {
    alert("Puck.js not loaded. Make sure the script is included in public/index.html");
    return;
  }

  const BANGLE_CODE = `
    Bangle.setHRMPower(1);
    Bangle.on('HRM', function(hrm) {
      Bluetooth.println("H," + hrm.bpm);
    });
    Bangle.on('accel', function(accel) {
      Bluetooth.println("A," + accel.x.toFixed(3) + "," + accel.y.toFixed(3) + "," + accel.z.toFixed(3));
    });
  `;

  window.Puck.connect((c) => {
    if (!c) {
      console.log("❌ Couldn't connect!");
      return;
    }

    connectionRef.current = c;
    setIsConnected(true);

    let buf = "";
    c.on("data", (d) => {
      buf += d;
      const lines = buf.split("\n");
      buf = lines.pop();
      lines.forEach((line) =>
        processIncomingData(
          line,
          setHeartRate,
          setAccelerometer,
          update3DCube,
          chartRef,
          dpsRef,
          sceneRef,
          cameraRef,
          rendererRef,
          cubeRef
        )
      );
    });

    c.write("reset();\n", () => {
      setTimeout(() => {
        c.write("\x03\x10if(1){" + BANGLE_CODE + "}\n", () => {
          console.log("✅ Bangle.js is ready...");
        });
      }, 1500);
    });
  });
};

// 🔌 Disconnect from Bangle.js
export const disconnectFromBangle = (connectionRef) => {
  if (connectionRef.current) {
    connectionRef.current.close();
    connectionRef.current = undefined;
    console.log("🛑 Disconnected Successfully!");
  }
};

// 🔐 Get current user from localStorage
export const getCurrentUsername = () => {
  try {
    const user = JSON.parse(localStorage.getItem("user"));
    return user?.username || null;
  } catch {
    return null;
  }
};

// Optional helper
export const setCurrentUser = (user) => {
  try {
    localStorage.setItem("user", JSON.stringify(user));
  } catch (error) {
    console.error("Failed to set current user", error);
  }
};

// The userId is saved at login, so no Firestore lookup is needed.
export const getCurrentUserId = () => {
  try {
    const user = JSON.parse(localStorage.getItem("user"));
    return user?.userId || null;
  } catch {
    return null;
  }
};

// 🌐 Global sensor data store
let latestData = {
  accelerometer: [],
  heartRate: null,
};

// 🕒 Last save timestamp
let lastSaveTime = 0;
const SAVE_INTERVAL_MS = 1000;


// Send Data to Backend
// 💾 Save unified sensor data (once per second, the rate the ML model trains on)
const saveSensorData = async () => {
  const now = Date.now();
  if (now - lastSaveTime < SAVE_INTERVAL_MS) return;

  lastSaveTime = now;

  // The backend needs a real heart rate and all three axes. Send nothing until the watch has
  // sent both kinds of reading: heartRate starts as null, and 0 is not a reading.
  const { heartRate, accelerometer } = latestData;
  if (!Number.isFinite(heartRate) || heartRate <= 0) return;
  if (accelerometer.length !== 3 || !accelerometer.every(Number.isFinite)) return;

  const username = getCurrentUsername();
  if (!username) return;

  const userId = getCurrentUserId();
  if (!userId) return;

  // ✅ Prepare the payload to match saveSensorData style
  const payload = {
    accelerometer,
    heartRate,
    timestamp: new Date().toISOString(),
    userId: userId,
  };

  try {
    const response = await axios.post(
      `${BACKEND_URL}/receive`,
      payload,
      {
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${getAuthToken()}`
        }
      }
    );
    console.log("✅ Data sent to backend:", response.data);
  } catch (err) {
    if (err.response?.status === 401) {
      // The token is missing, bad or expired: sign in again.
      clearSession();
      window.location.assign("/");
      return;
    }
    console.error("❌ Failed to send data to backend", err);
  }
};


