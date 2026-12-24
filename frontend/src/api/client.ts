import axios, { type InternalAxiosRequestConfig } from "axios";
import { discardSessionToken, getSessionToken } from "./session";

const BASE_URL = import.meta.env.VITE_API_URL || "/api/v1";

type SessionRequestConfig = InternalAxiosRequestConfig & {
  sessionToken?: string;
  sessionRetried?: boolean;
};

export const apiClient = axios.create({
  baseURL: BASE_URL,
  headers: { "Content-Type": "application/json" },
  timeout: 60000,
});

apiClient.interceptors.request.use(async (config: SessionRequestConfig) => {
  const token = await getSessionToken(BASE_URL);
  config.sessionToken = token;
  config.headers.set("Authorization", `Bearer ${token}`);
  return config;
});

function errorMessage(err: unknown): string {
  if (!axios.isAxiosError(err)) {
    return err instanceof Error ? err.message : "An unexpected error occurred";
  }
  const detail = err.response?.data?.detail;
  // FastAPI validation errors arrive as a list of { msg } objects
  if (Array.isArray(detail)) return detail.map((d) => d?.msg).filter(Boolean).join("; ");
  return String(detail || err.response?.data?.message || err.message);
}

apiClient.interceptors.response.use(
  (res) => res,
  (err) => {
    const config = err.config as SessionRequestConfig | undefined;
    if (err.response?.status === 401 && config?.sessionToken && !config.sessionRetried) {
      discardSessionToken(config.sessionToken);
      config.sessionRetried = true;
      return apiClient.request(config);
    }
    return Promise.reject(new Error(errorMessage(err)));
  }
);
