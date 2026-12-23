/* global CanvasJS */
import * as THREE from "three";

// Chart Setup
export const initChart = (chartRef, dpsRef, chartContainerRef) => {
  if (!chartContainerRef.current) return;

  const container = chartContainerRef.current;
  const width = container.clientWidth;
  const height = container.clientHeight;

  if (width === 0 || height === 0) {
    console.error("Chart container has zero width or height");
    setTimeout(() => initChart(chartRef, dpsRef, chartContainerRef), 100);
    return;
  }

  // Colours come from the Tailwind theme tokens in index.css.
  const css = getComputedStyle(document.documentElement);
  const token = (name) => css.getPropertyValue(name).trim();
  const ink = token("--color-ink");
  const muted = token("--color-muted");
  const line = token("--color-line");
  const brand = token("--color-brand");

  chartRef.current = new CanvasJS.Chart(container, {
    width,
    height,
    backgroundColor: "transparent",
    margin: 8,
    fontFamily: token("--font-sans"),
    axisY: {
      title: "BPM",
      titleFontColor: muted,
      labelFontColor: muted,
      lineColor: line,
      tickColor: line,
      gridColor: line
    },
    axisX: {
      labelFontColor: muted,
      lineColor: line,
      tickColor: line,
      gridColor: line
    },
    toolTip: { fontColor: ink },
    data: [{
      type: "spline",
      lineColor: brand,
      markerColor: brand,
      dataPoints: dpsRef.current
    }]
  });

  chartRef.current.render();

  setTimeout(() => {
    const canvas = container.querySelector('canvas');
    if (canvas && (canvas.width !== width || canvas.height !== height)) {
      canvas.width = width;
      canvas.height = height;
      chartRef.current.set("width", width);
      chartRef.current.set("height", height);
      chartRef.current.render();
    }
  }, 50);

  const handleResize = () => {
    if (!chartRef.current || !container) return;
    const newWidth = container.clientWidth;
    const newHeight = container.clientHeight;
    chartRef.current.set("width", newWidth);
    chartRef.current.set("height", newHeight);
    chartRef.current.render();
    const canvas = container.querySelector('canvas');
    if (canvas) {
      canvas.width = newWidth;
      canvas.height = newHeight;
    }
  };

  window.addEventListener('resize', handleResize);

  return () => {
    window.removeEventListener('resize', handleResize);
    chartRef.current?.destroy();
    chartRef.current = null;
  };
};

// 3D Cube Setup
export const init3D = (sceneRef, cameraRef, rendererRef, cubeRef, containerRef) => {
  if (!containerRef.current) return;

  const container = containerRef.current;
  const width = container.clientWidth;
  const height = container.clientHeight;

  sceneRef.current = new THREE.Scene();

  cameraRef.current = new THREE.PerspectiveCamera(75, width / height, 0.1, 1000);
  cameraRef.current.position.z = 5;

  cubeRef.current = new THREE.Mesh(
    new THREE.BoxGeometry(2, 2, 2),
    new THREE.MeshNormalMaterial()
  );
  sceneRef.current.add(cubeRef.current);

  rendererRef.current = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  rendererRef.current.setSize(width, height);
  rendererRef.current.setPixelRatio(window.devicePixelRatio);
  rendererRef.current.setClearColor(0x000000, 0); // Transparent background

  // Clear container safely
  while (container.firstChild) {
    container.removeChild(container.firstChild);
  }

  container.appendChild(rendererRef.current.domElement);
  rendererRef.current.render(sceneRef.current, cameraRef.current);

  // Responsive handling for 3D renderer
  const handleResize = () => {
    const newWidth = container.clientWidth;
    const newHeight = container.clientHeight;
    cameraRef.current.aspect = newWidth / newHeight;
    cameraRef.current.updateProjectionMatrix();
    rendererRef.current.setSize(newWidth, newHeight);
    rendererRef.current.render(sceneRef.current, cameraRef.current);
  };

  window.addEventListener('resize', handleResize);

  // Cleanup
  return () => {
    window.removeEventListener('resize', handleResize);
    container.removeChild(rendererRef.current.domElement);
    rendererRef.current.dispose();
    rendererRef.current = null;
    sceneRef.current = null;
    cameraRef.current = null;
    cubeRef.current = null;
  };
};

// Update 3D Cube
export const update3DCube = (x, y, z, cubeRef, rendererRef, sceneRef, cameraRef) => {
  if (!cubeRef.current || !rendererRef.current || !sceneRef.current || !cameraRef.current) return;
  // x, y, z are in g, so they map straight to radians
  cubeRef.current.rotation.x = x;
  cubeRef.current.rotation.y = y;
  cubeRef.current.rotation.z = z;
  rendererRef.current.render(sceneRef.current, cameraRef.current);
};

// Accelerometer Bars
export const setBarPos = (axis, d) => {
  const bar = document.getElementById(`bar${axis}`);
  if (!bar) return;
  const s = bar.style;
  const maxG = 1;
  // The bar is a percentage of the track: 1 g fills one half of it.
  const percentValue = Math.max(-maxG, Math.min(maxG, d)) * 100;
  const percent = Math.abs(percentValue) + "%";
  s.left = percentValue >= 0 ? "50%" : `${50 + percentValue / 2}%`;
  s.width = percent;
  s.height = "35px";
};

export const updateAccelerometer = (x, y, z) => {
  setBarPos("X", x);
  setBarPos("Y", y);
  setBarPos("Z", z);
};

// Heart Rate Update
export const updateHeartRate = (hr, setHeartRate, chartRef, dpsRef) => {
  setHeartRate(hr);
  dpsRef.current.push({ x: new Date(), y: hr });
  if (dpsRef.current.length > 30) dpsRef.current.shift();
  chartRef.current?.render();
};
