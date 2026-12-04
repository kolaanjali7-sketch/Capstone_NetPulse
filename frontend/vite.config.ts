import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

const apiTarget = process.env.NETPULSE_API_TARGET || "http://127.0.0.1:8000";

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/auth": {
        target: apiTarget,
        changeOrigin: true,
      },
      "/analytics": {
        target: apiTarget,
        changeOrigin: true,
      },
      "/devices": {
        target: apiTarget,
        changeOrigin: true,
      },
      "/alerts": {
        target: apiTarget,
        changeOrigin: true,
      },
    },
  },
});
