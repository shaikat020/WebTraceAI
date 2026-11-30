import axios from "axios";

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");
export const TOKEN_STORAGE_KEY = "webtrace-token";
export const USER_STORAGE_KEY = "webtrace-user";

export function getStoredToken() {
  try {
    return window.localStorage.getItem(TOKEN_STORAGE_KEY) || "";
  } catch {
    return "";
  }
}

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
  timeout: 65000,
});

export function extractApiError(err, fallback) {
  if (!err?.response) {
    if (err?.code === "ECONNABORTED") {
      return "Request timed out while waking up the backend server. Please wait a few seconds and try again.";
    }
    const host = typeof window !== "undefined" ? window.location.hostname : "";
    if (!API_BASE_URL && host && host !== "localhost" && host !== "127.0.0.1") {
      return "Backend API URL is not configured (set VITE_API_BASE_URL in Vercel and redeploy).";
    }
    return "Cannot reach backend server. Check that your Render backend is Live and CORS_ORIGINS includes this site.";
  }

  const { status, data } = err.response;
  const detail = data?.detail;
  if (typeof detail === "string" && detail.trim()) {
    return detail;
  }
  if (Array.isArray(detail) && detail.length > 0) {
    return detail
      .map((item) => item?.msg || item?.message || "")
      .filter(Boolean)
      .join(" ");
  }
  if (status === 404 || status === 405) {
    return `API endpoint returned HTTP ${status}. Check that VITE_API_BASE_URL points to your Render backend.`;
  }
  if (status >= 500) {
    return `Backend server error (HTTP ${status}). Check Render logs and database connection.`;
  }
  return fallback;
}

apiClient.interceptors.request.use((config) => {
  const token = getStoredToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export async function getHealth() {
  const { data } = await apiClient.get("/api/health");
  return data;
}

export async function registerUser(payload) {
  const { data } = await apiClient.post("/api/auth/register", payload);
  return data;
}

export async function loginUser(payload) {
  const { data } = await apiClient.post("/api/auth/login", payload);
  return data;
}

export async function getCurrentUser() {
  const { data } = await apiClient.get("/api/auth/me");
  return data;
}

export async function startResearch(payload) {
  const { data } = await apiClient.post("/api/research", payload);
  return data;
}

export async function getResearchTask(taskId) {
  const { data } = await apiClient.get(`/api/research/${taskId}`);
  return data;
}

export async function listResearchHistory(limit = 25) {
  const { data } = await apiClient.get("/api/research", { params: { limit } });
  return data;
}

export async function deleteResearchTask(taskId) {
  await apiClient.delete(`/api/research/${taskId}`);
}

export async function listCollections() {
  const { data } = await apiClient.get("/api/collections");
  return data;
}

export async function createCollection(payload) {
  const { data } = await apiClient.post("/api/collections", payload);
  return data;
}

export async function deleteCollection(collectionId) {
  await apiClient.delete(`/api/collections/${collectionId}`);
}

export async function assignTaskCollection(taskId, collectionId) {
  const { data } = await apiClient.patch(`/api/research/${taskId}/collection`, {
    collection_id: collectionId || null,
  });
  return data;
}

export async function sendFollowUp(taskId, question) {
  const { data } = await apiClient.post(`/api/research/${taskId}/follow-up`, {
    question,
  });
  return data;
}

export async function getCurrencyRates(base = "USD") {
  const { data } = await apiClient.get("/api/currency/rates", { params: { base } });
  return data;
}

export function getResearchEventsUrl(taskId) {
  const token = getStoredToken();
  const base = `${API_BASE_URL}/api/research/${taskId}/events`;
  return token ? `${base}?token=${encodeURIComponent(token)}` : base;
}
