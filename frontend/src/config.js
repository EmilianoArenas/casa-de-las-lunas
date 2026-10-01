// Direccion del backend.
// En desarrollo es el uvicorn local; en produccion se define VITE_API_URL en .env.production
// ("/api": Firebase Hosting reenvia esas rutas a Cloud Run, en el mismo dominio).
export const API = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000";
