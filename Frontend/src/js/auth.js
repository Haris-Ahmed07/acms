import axios from "axios";
import { BACKEND_URL } from "./config";

// Calls the backend auth endpoint and returns { userId, username, email, token }.
// Throws an Error whose message is safe to show to the user.
const postAuth = async (path, payload) => {
  try {
    const { data } = await axios.post(`${BACKEND_URL}/auth/${path}`, payload);
    return data;
  } catch (err) {
    const status = err.response?.status;
    const message = err.response?.data?.error;
    if (message && status && status < 500) {
      const error = new Error(message);
      error.status = status;
      throw error;
    }
    throw new Error("Could not reach the server. Check your connection and try again.");
  }
};

export const loginUser = (username, password) => postAuth("login", { username, password });

export const signupUser = (username, email, password) =>
  postAuth("signup", { username, email, password });

// Same keys the rest of the app reads (App, Header, Home).
export const saveSession = ({ userId, username, token }) => {
  localStorage.setItem("isLoggedIn", "true");
  localStorage.setItem("user", JSON.stringify({ userId, username }));
  localStorage.setItem("authToken", token);
};

export const clearSession = () => {
  localStorage.removeItem("isLoggedIn");
  localStorage.removeItem("user");
  localStorage.removeItem("authToken");
};

export const getAuthToken = () => localStorage.getItem("authToken");
