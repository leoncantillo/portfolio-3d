import { defineConfig } from 'vite';

// 5173 is one of the two local origins allowed by portfolio-api CORS.
export default defineConfig({
  base: '/portfolio-3d/',
  server: { port: 5173, strictPort: true },
});
