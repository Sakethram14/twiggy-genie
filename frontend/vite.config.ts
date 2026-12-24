import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

const backend = process.env.VITE_DEV_BACKEND ?? "http://localhost:8000";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  // In development Vite forwards API calls. In production FastAPI serves the built files itself.
  server: { proxy: { "/api": backend, "/mcp": backend } },
});
