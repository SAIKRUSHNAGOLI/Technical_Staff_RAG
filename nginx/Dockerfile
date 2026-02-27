# ===================================
# Nginx リバースプロキシ - Dockerfile
# マルチクラウド対応（Google Cloud / Azure / Docker Compose）
# ===================================

FROM nginx:1.27-alpine

# メタデータ
LABEL maintainer="ai-agent"
LABEL description="Multi-cloud nginx reverse proxy for GCP Cloud Run and Azure Container Apps"

# 作業ディレクトリ
WORKDIR /etc/nginx

# 不要なデフォルト設定を削除
RUN rm -f /etc/nginx/conf.d/default.conf

# gettext パッケージをインストール（envsubst 用）
RUN apk add --no-cache gettext

# 設定ファイルをコピー
COPY nginx.dev.conf /etc/nginx/nginx.dev.conf
COPY nginx.gcp.conf /etc/nginx/nginx.gcp.conf
COPY nginx.azure.conf /etc/nginx/nginx.azure.conf

# エラーページをコピー
COPY error-pages/ /usr/share/nginx/html/error-pages/

# 起動スクリプトをコピー
COPY scripts/entrypoint.sh /entrypoint.sh

# 実行権限を付与
RUN chmod +x /entrypoint.sh

# エントリーポイント設定
ENTRYPOINT ["/entrypoint.sh"]

# デフォルトコマンド
CMD ["nginx", "-g", "daemon off;"]

# ヘルスチェック
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD wget --quiet --tries=1 --spider http://localhost:${PORT:-80}/health || exit 1

# ポート公開
# - 開発環境: 80
# - GCP/Azure: 8080 (PORT 環境変数で上書き)
EXPOSE 80 8080
