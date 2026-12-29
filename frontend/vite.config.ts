import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    watch: process.env.VITE_DOCKER_POLLING === "true" ? { usePolling: true, interval: 500 } : undefined,
  },
});
