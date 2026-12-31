import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  // With `npm run dev`, /api calls go to the API running in Docker
  server: { proxy: { '/api': 'http://localhost:8090' } },
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: './src/setupTests.js',
  },
});
