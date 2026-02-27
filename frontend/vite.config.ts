import path from "path";
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react-swc";
import tailwindcss from "@tailwindcss/vite";

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    host: "0.0.0.0",
    port: 3333,
    strictPort: true, // ポート3333を強制（他のポートにフォールバックしない）
    hmr: {
      host: "localhost", // HMR用のホスト（Nginx経由でアクセス）
      protocol: "ws", // WebSocketプロトコル
      clientPort: 80, // クライアントがNginx経由（ポート80）でWebSocketに接続
    },
    watch: {
      usePolling: true, // Dockerボリュームマウント環境でのファイル変更検知
      interval: 1000, // ポーリング間隔（ミリ秒）
    },
  },
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
});
