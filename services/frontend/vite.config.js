import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

// Con `npm run dev` le chiamate alle API passano dal gateway avviato con Docker Compose.
const gateway = "http://127.0.0.1:8080";

export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/api": gateway, "/r/": gateway } },
  test: { environment: "jsdom", setupFiles: "./tests/setup.js" },
});
