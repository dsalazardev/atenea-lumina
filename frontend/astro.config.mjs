// Astro solo construye la interfaz: output estático en dist/, que sirve FastAPI en 127.0.0.1:8000.
// Sin SSR, sin adaptador, sin integraciones de UI, sin CDN ni fuentes externas.
import { defineConfig } from "astro/config";

const API = "http://127.0.0.1:8000";

export default defineConfig({
  output: "static",
  outDir: "./dist",
  devToolbar: { enabled: false },
  build: {
    // CSS y JS como archivos propios en /_astro/: la CSP de FastAPI no permite estilos ni scripts en línea.
    inlineStylesheets: "never",
  },
  server: { host: "127.0.0.1", port: 4321 },
  vite: {
    build: { assetsInlineLimit: 0 },
    // Solo en desarrollo (npm run dev): la API sigue siendo FastAPI.
    server: {
      proxy: { "/chat": API, "/aprobar": API, "/trace": API, "/health": API },
    },
  },
});
