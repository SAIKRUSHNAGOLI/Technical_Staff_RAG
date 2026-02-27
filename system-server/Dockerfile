FROM node:20-bookworm-slim AS base
RUN apt-get update -y && apt-get install -y \
    openssl \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

FROM base AS builder
WORKDIR /app

RUN npm install -g pnpm

COPY package.json pnpm-*.yaml tsconfig.json ./
COPY src ./src

RUN pnpm install && \
    pnpm prisma generate && \
    pnpm build

FROM base AS runner
WORKDIR /app

RUN npm install -g pnpm

# Userの設定
RUN addgroup --system --gid 1001 nodejs
RUN adduser --system --uid 1001 hono

COPY --from=builder --chown=hono:nodejs /app/node_modules /app/node_modules
COPY --from=builder --chown=hono:nodejs /app/dist /app/dist
COPY --from=builder --chown=hono:nodejs /app/package.json /app/package.json

USER hono

# サーバーのポートを公開
EXPOSE 3755

# 環境変数 Prodを設定する。
ENV NODE_ENV=prod
ENV PORT=3755

# .env を作成する。
COPY .env.example .env

# TODO: あとで対応する。
# ビルド: @などのパスエイリアスを解決するために `tsc-alias` を実行する必要がある。
# @ref: package.json の build スクリプト
# RUN pnpm run build

# 起動
CMD ["pnpm", "start"]
