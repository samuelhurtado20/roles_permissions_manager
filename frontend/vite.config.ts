import { defineConfig } from "vite";
import react from "@vitejs/plugin-react-swc";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    allowedHosts: [process.env.RAILWAY_PUBLIC_DOMAIN, process.env.FRONTEND_ALLOWED_HOST]
      .filter((host): host is string => Boolean(host)),
  },
});
