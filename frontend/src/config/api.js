const isLocalDevelopment = typeof window !== "undefined" && ["localhost", "127.0.0.1"].includes(window.location.hostname);
const unifiedApi = (process.env.REACT_APP_API_BASE_URL || (isLocalDevelopment ? "http://localhost:7002" : "")).trim().replace(/\/$/, "");

// En local, une seule API FastAPI sert toutes les routes. En production,
// REACT_APP_API_BASE_URL peut pointer vers l’API Render; les anciennes
// variables par service restent disponibles comme solution de repli.
export const apiUrl = (serviceUrl = "") => (unifiedApi || serviceUrl || "").trim().replace(/\/$/, "");
export const staticUrl = (serviceUrl = "") => unifiedApi ? `${unifiedApi}/static/` : serviceUrl;
