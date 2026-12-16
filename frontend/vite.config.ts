import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// 개발 중에는 화면(5175)에서 조회 서버(8770)로 요청을 넘긴다.
const api = process.env.ICP_API ?? 'http://127.0.0.1:8770';

export default defineConfig({
  plugins: [react()],
  server: {
    host: '127.0.0.1',
    port: 5175,
    strictPort: true,
    proxy: { '/api': api, '/reports': api },
  },
});
