// Single place that reads Vite env vars. Fails fast with a clear message if one is missing.
const REQUIRED_VARS = ["VITE_BACKEND_URL"];

const missing = REQUIRED_VARS.filter((name) => !import.meta.env[name]);
if (missing.length > 0) {
  throw new Error(
    `Missing environment variables: ${missing.join(", ")}. Copy .env.example to .env and fill them in.`
  );
}

export const BACKEND_URL = import.meta.env.VITE_BACKEND_URL.replace(/\/+$/, "");
