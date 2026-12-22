import axios from "axios";
const base = import.meta.env.VITE_API_URL || "http://localhost:8000";
export const api = axios.create({ baseURL: base, timeout: 8000 });
api.interceptors.request.use((cfg) => {
  const t = localStorage.getItem("cp_token");
  if (t) cfg.headers.Authorization = `Bearer ${t}`;
  return cfg;
});
export async function tryApi(fn, fallback) {
  try { const r = await fn(); return { data: r.data, live: true }; }
  catch { return { data: typeof fallback === "function" ? fallback() : fallback, live: false }; }
}
