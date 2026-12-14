import axios from "axios";

const rawApiUrl = (import.meta.env.VITE_API_URL || "http://127.0.0.1:8000")
  .trim()
  .replace(/^\[|\]$/g, "")
  .replace(/\/+$/, "");

export const API_BASE_URL = rawApiUrl || "http://127.0.0.1:8000";

export function formatErrorMessage(err, fallback = "Something went wrong.") {
  const raw =
    err?.response?.data?.error ??
    err?.response?.data?.detail ??
    err?.message ??
    fallback;
  if (typeof raw === "string") return raw;
  if (raw && typeof raw === "object") {
    return raw.message || JSON.stringify(raw);
  }
  return String(raw ?? fallback);
}

export function getGuestId() {
  let id = localStorage.getItem("forgemind_guest_id");
  if (!id) {
    id =
      typeof crypto !== "undefined" && crypto.randomUUID
        ? crypto.randomUUID()
        : `guest_${Math.random().toString(36).slice(2)}_${Date.now()}`;
    localStorage.setItem("forgemind_guest_id", id);
  }
  return id;
}

export function getAuthHeaders() {
  const headers = {
    "X-Guest-Id": getGuestId(),
  };
  const token = localStorage.getItem("forgemind_token");
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  return headers;
}

const API = axios.create({
  baseURL: API_BASE_URL,
});

API.interceptors.request.use((config) => {
  const authHeaders = getAuthHeaders();
  config.headers = {
    ...config.headers,
    ...authHeaders,
  };
  return config;
});

export default API;
