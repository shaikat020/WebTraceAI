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
  timeout: 20000,
});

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
