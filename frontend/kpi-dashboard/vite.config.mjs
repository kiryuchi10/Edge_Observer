import { defineConfig } from "vite";

/** Serves prebuilt dist/ with API proxies for realtime webcam demo. */
export default defineConfig({
  build: {
    outDir: "dist",
    emptyOutDir: true,
  },
  server: {
    host: "127.0.0.1",
    port: 5180,
    proxy: {
      "/v1": {
        target: "http://127.0.0.1:8020",
        changeOrigin: true,
      },
      "/api/v1": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
      },
    },
  },
  preview: {
    host: "127.0.0.1",
    port: 5180,
    proxy: {
      "/v1": {
        target: "http://127.0.0.1:8020",
        changeOrigin: true,
      },
      "/api/v1": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
      },
    },
  },
});
