import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// base: "./" даёт относительные пути, чтобы билд открывался из любой директории.
export default defineConfig({
  plugins: [react()],
  base: "./",
  server: { port: 5173 },
});
