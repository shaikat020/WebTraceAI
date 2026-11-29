import axios from "axios";

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
  timeout: 20000,
});

export async function getHealth() {
  const { data } = await apiClient.get("/api/health");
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

export async function getCurrencyRates(base = "USD") {
  const { data } = await apiClient.get("/api/currency/rates", { params: { base } });
  return data;
}

export function getResearchEventsUrl(taskId) {
  return `${API_BASE_URL}/api/research/${taskId}/events`;
}
