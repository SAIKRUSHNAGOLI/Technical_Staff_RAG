# ---------- build stage ----------
FROM node:20-bookworm-slim AS builder

# 依存管理は pnpm 派なら pnpm、npm 派なら npm に置き換えてください
RUN npm install -g pnpm \
  && corepack enable

WORKDIR /app

ENV HOST 0.0.0.0

ENV NODE_ENV=prod

# System Server URLを設定
ARG VITE_SERVER_URL="https://ai-agent-system-server-741867225250.asia-northeast1.run.app"
ENV VITE_SERVER_URL=$VITE_SERVER_URL

# lock file だけコピーしてインストール
COPY package.json pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile

# アプリのソースをコピーしてビルド
COPY . .

# build 後、dist/ が生成される
RUN pnpm run build

# ---------- production stage ----------
FROM nginx:1.27-alpine

# Cloud Run は $PORT に流入します。既定値 8080 に合わせておくと楽です
ENV PORT 3333

# デフォルト conf を潰して独自 conf を配置
RUN rm /etc/nginx/conf.d/default.conf
COPY nginx.conf /etc/nginx/conf.d/app.conf

# Vite が作成した、静的ファイルをドキュメントルートへ
COPY --from=builder /app/dist /usr/share/nginx/html

# ローカル動作確認用。Cloud Run 側で自動的に $PORT を注入
EXPOSE 3333

CMD ["nginx", "-g", "daemon off;"]
