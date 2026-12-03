
import axios from "axios";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://127.0.0.1:8000",
  timeout: 10000,
  headers: {
    "Content-Type": "application/json",
  },
});

export const getApiErrorMessage = (error, fallback) => {
  if (error.code === "ECONNABORTED") {
    return "The request timed out. Check that the API is running, then try again.";
  }

  if (error.code === "ERR_NETWORK" || error.message === "Network Error") {
    return "Could not connect to the API. Check that the backend is running, then try again.";
  }

  const detail = error.response?.data?.detail;
  if (Array.isArray(detail)) {
    return detail.map((item) => item.msg).join(", ");
  }

  return detail || error.message || fallback;
};

// Automatically attach JWT token to requests
api.interceptors.request.use(
  (config) => {
    const token =
      localStorage.getItem("access_token") ||
      sessionStorage.getItem("access_token");

    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }

    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

export default api;
