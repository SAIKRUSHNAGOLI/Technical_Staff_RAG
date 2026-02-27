#!/bin/sh
set -e

# ===================================
# Nginx エントリーポイントスクリプト
# マルチクラウド対応（GCP / Azure / Docker Compose）
# ===================================

# 環境変数のデフォルト値設定
CLOUD_PROVIDER="${CLOUD_PROVIDER:-local}"
PORT="${PORT:-80}"

echo "========================================="
echo "🚀 Starting Nginx in ${CLOUD_PROVIDER} mode on port ${PORT}..."
echo "========================================="

# 環境に応じた設定ファイルを選択
case "$CLOUD_PROVIDER" in
  gcp)
    echo "📦 Loading Google Cloud Run configuration..."
    CONFIG_FILE="/etc/nginx/nginx.gcp.conf"

    # 環境変数のバリデーション
    if [ -z "$GCP_FRONTEND_URL" ] || [ -z "$GCP_SYSTEM_SERVER_URL" ] || [ -z "$GCP_AI_AGENT_SERVER_URL" ]; then
        echo "❌ Error: GCP environment variables are not set!"
        echo "   Required: GCP_FRONTEND_URL, GCP_SYSTEM_SERVER_URL, GCP_AI_AGENT_SERVER_URL"
        exit 1
    fi

    # envsubst で環境変数を nginx.conf に埋め込む
    envsubst '${GCP_FRONTEND_URL} ${GCP_SYSTEM_SERVER_URL} ${GCP_AI_AGENT_SERVER_URL} ${PORT}' \
        < "$CONFIG_FILE" > /etc/nginx/nginx.conf

    echo "✅ Google Cloud Run configuration applied"
    echo "   - Frontend: ${GCP_FRONTEND_URL}"
    echo "   - System Server: ${GCP_SYSTEM_SERVER_URL}"
    echo "   - AI Agent Server: ${GCP_AI_AGENT_SERVER_URL}"
    ;;

  azure)
    echo "📦 Loading Azure Container Apps configuration..."
    CONFIG_FILE="/etc/nginx/nginx.azure.conf"

    # 環境変数のバリデーション
    if [ -z "$AZURE_FRONTEND_URL" ] || [ -z "$AZURE_SYSTEM_SERVER_URL" ] || [ -z "$AZURE_AI_AGENT_SERVER_URL" ]; then
        echo "❌ Error: Azure environment variables are not set!"
        echo "   Required: AZURE_FRONTEND_URL, AZURE_SYSTEM_SERVER_URL, AZURE_AI_AGENT_SERVER_URL"
        exit 1
    fi

    # envsubst で環境変数を nginx.conf に埋め込む
    envsubst '${AZURE_FRONTEND_URL} ${AZURE_SYSTEM_SERVER_URL} ${AZURE_AI_AGENT_SERVER_URL} ${PORT}' \
        < "$CONFIG_FILE" > /etc/nginx/nginx.conf

    echo "✅ Azure Container Apps configuration applied"
    echo "   - Frontend: ${AZURE_FRONTEND_URL}"
    echo "   - System Server: ${AZURE_SYSTEM_SERVER_URL}"
    echo "   - AI Agent Server: ${AZURE_AI_AGENT_SERVER_URL}"
    ;;

  local|*)
    echo "📦 Loading Docker Compose development configuration..."
    CONFIG_FILE="/etc/nginx/nginx.dev.conf"
    cp "$CONFIG_FILE" /etc/nginx/nginx.conf

    echo "✅ Docker Compose development configuration applied"
    echo "   - Frontend: http://frontend:3333"
    echo "   - System Server: http://system-server:3755"
    echo "   - AI Agent Server: http://ai-agent-server:8222"
    ;;
esac

echo "========================================="
echo "🔍 Testing nginx configuration..."
echo "========================================="

# 設定ファイルのシンタックスチェック
if nginx -t; then
    echo "✅ Nginx configuration test passed"
else
    echo "❌ Nginx configuration test failed"
    exit 1
fi

echo "========================================="
echo "✅ Nginx is starting..."
echo "========================================="

# Nginx を起動
exec "$@"
