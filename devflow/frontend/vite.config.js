import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// In dev, Vite proxies /api/* to the individual backend services.
// In production (Docker), nginx handles the proxying instead.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    proxy: {
      '/api/v1/users': { target: 'http://localhost:8000', changeOrigin: true },
      '/api/v1/products': { target: 'http://localhost:8001', changeOrigin: true },
      '/health/user':    { target: 'http://localhost:8000/health', changeOrigin: true, rewrite: () => '/health' },
      '/health/product': { target: 'http://localhost:8001/health', changeOrigin: true, rewrite: () => '/health' },
    },
  },
});
