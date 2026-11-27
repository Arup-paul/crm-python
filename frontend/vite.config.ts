/// <reference types="vitest/config" />
// The line above adds Vitest's `test` key to Vite's config type, so `tsc -b` accepts it.
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    host: true, // listen on all interfaces inside the container (compose publishes it on 127.0.0.1 only)
    port: 5173,
    strictPort: true, // fail instead of silently moving to 5174
    proxy: {
      // Same origin for the browser: no CORS. No `changeOrigin`, so Host stays localhost:5173, which Django's
      // ALLOWED_HOSTS accepts (web:8000 would get 400), and Origin matches Host for CSRF.
      // API_PROXY_TARGET has no VITE_ prefix on purpose: VITE_* variables are exposed to browser code.
      "/api/": { target: process.env.API_PROXY_TARGET ?? "http://localhost:8000" },
    },
  },
  test: {
    environment: "node", // the unit tests need no DOM yet
    unstubGlobals: true, // undo vi.stubGlobal("fetch", ...) after each test
  },
});
