# Nginx ルーティング設定 - 詳細設計書

## 1. システム構成

### 1.1 アーキテクチャ概要

```
[クライアント]
     |
     | HTTPS (本番) / HTTP (開発)
     |
     v
[Nginx リバースプロキシ]
     |
     +-- / -----------------> [Frontend:3333] (React SPA)
     |
     +-- /api/system/* -----> [System Server:3755] (Hono)
     |
     +-- /api/ai/* ---------> [AI Agent Server:8222] (FastAPI)
     |
     +-- /api/mcp/* --------> [403 Forbidden]
                                 |
                                 | (内部通信のみ)
                                 |
                      [AI Agent Server] ---> [MCP Server:8030]
```

### 1.2 ポート設計

#### 開発環境（Docker Compose）

| サービス | 内部ポート | 公開ポート | 説明 |
|---------|-----------|-----------|------|
| Nginx | 80 | 80 | リバースプロキシ（エントリーポイント） |
| Frontend | 3333 | - | React アプリ（Nginx 経由でアクセス） |
| System Server | 3755 | - | メインAPI（Nginx 経由でアクセス） |
| AI Agent Server | 8222 | - | AI処理API（Nginx 経由でアクセス） |
| MCP Server | 8000 | 8030 | 内部サービス（Nginx 経由不可） |

**アクセス方法**:
- Frontend: `http://localhost/`
- System API: `http://localhost/api/system/*`
- AI Agent API: `http://localhost/api/ai/*`
- MCP Server: `http://localhost:8030/*`（AI Agent Server からのみ）

#### 本番環境（Google Cloud Run）

| サービス | Cloud Run URL | Nginx 経由のパス |
|---------|--------------|-----------------|
| Nginx | `https://company-ai-agent.crowdchem.info` | - |
| Frontend | `https://company-ai-agent-front-741867225250.asia-northeast1.run.app` | `/` |
| System Server | `https://company-ai-agent-system-server-741867225250.asia-northeast1.run.app` | `/api/system/*` |
| AI Agent Server | `https://company-ai-agent-server-741867225250.asia-northeast1.run.app` | `/api/ai/*` |
| MCP Server | `https://company-ai-agent-mcp-server-741867225250.asia-northeast1.run.app` | 非公開 |

**特徴**:
- サービス間通信: 公開 URL（`*.run.app`）経由で HTTPS 接続
- DNS リゾルバー: デフォルト（Google Cloud DNS）

#### 本番環境（Azure Container Apps）

| サービス | 内部 FQDN | Nginx 経由のパス |
|---------|----------|-----------------|
| Nginx | `https://company-nginx.japaneast-01.azurecontainerapps.io` | - |
| Frontend | `company-frontend.internal.japaneast.azurecontainerapps.io:3333` | `/` |
| System Server | `company-system-server.internal.japaneast.azurecontainerapps.io:3755` | `/api/system/*` |
| AI Agent Server | `company-ai-agent-server.internal.japaneast.azurecontainerapps.io:8222` | `/api/ai/*` |
| MCP Server | `company-mcp-server.internal.japaneast.azurecontainerapps.io:8000` | 非公開 |

**特徴**:
- サービス間通信: 内部 FQDN（`*.internal.japaneast.azurecontainerapps.io`）経由で HTTP 接続
- DNS リゾルバー: Azure DNS（168.63.129.16）

---

## 2. Nginx 設定ファイル

### 2.1 ディレクトリ構成

```
nginx/
├── Dockerfile                 # Nginx コンテナビルド設定
├── nginx.dev.conf            # 開発環境用設定（Docker Compose）
├── nginx.gcp.conf            # GCP本番環境用設定（Cloud Run）
├── nginx.azure.conf          # Azure本番環境用設定（Container Apps）
├── error-pages/              # カスタムエラーページ
│   ├── 502.html              # Bad Gateway エラー
│   ├── 503.html              # Service Unavailable エラー
│   └── 504.html              # Gateway Timeout エラー
└── scripts/
    └── entrypoint.sh         # 起動スクリプト（環境切り替え + envsubst）
```

**マルチクラウド対応の仕組み**:
- `CLOUD_PROVIDER` 環境変数（`local` / `gcp` / `azure`）により自動切り替え
- `entrypoint.sh` が起動時に適切な設定ファイルを選択
- 各設定ファイルは `envsubst` により環境変数を展開

### 2.2 nginx.conf（開発環境用）

**ファイルパス**: `nginx/nginx.dev.conf`

```nginx
# ===================================
# Nginx リバースプロキシ設定（開発環境）
# ===================================

# Worker プロセス設定
worker_processes auto;
error_log /var/log/nginx/error.log debug;
pid /var/run/nginx.pid;

events {
    worker_connections 1024;
    use epoll;
}

http {
    # ===================================
    # 基本設定
    # ===================================
    include /etc/nginx/mime.types;
    default_type application/octet-stream;

    # ログフォーマット（JSON形式）
    log_format json_combined escape=json '{'
        '"time":"$time_iso8601",'
        '"remote_addr":"$remote_addr",'
        '"request_method":"$request_method",'
        '"request_uri":"$request_uri",'
        '"status":$status,'
        '"body_bytes_sent":$body_bytes_sent,'
        '"request_time":$request_time,'
        '"upstream_response_time":"$upstream_response_time",'
        '"upstream_addr":"$upstream_addr",'
        '"http_referer":"$http_referer",'
        '"http_user_agent":"$http_user_agent",'
        '"http_x_forwarded_for":"$http_x_forwarded_for"'
    '}';

    access_log /var/log/nginx/access.log json_combined;

    # パフォーマンス設定
    sendfile on;
    tcp_nopush on;
    tcp_nodelay on;
    keepalive_timeout 65;
    types_hash_max_size 2048;

    # アップロードサイズ制限（特許PDF用）
    client_max_body_size 10M;
    client_body_buffer_size 128k;

    # gzip 圧縮
    gzip on;
    gzip_vary on;
    gzip_proxied any;
    gzip_comp_level 6;
    gzip_min_length 256;
    gzip_types
        text/plain
        text/css
        text/xml
        text/javascript
        application/json
        application/javascript
        application/xml+rss
        application/xml
        image/svg+xml;

    # レート制限ゾーン定義
    limit_req_zone $binary_remote_addr zone=api_limit:10m rate=10r/s;
    limit_req_zone $binary_remote_addr zone=frontend_limit:10m rate=50r/s;

    # Upstream 定義（開発環境）
    upstream frontend {
        server frontend:3333;
        keepalive 32;
    }

    upstream system_server {
        server system-server:3755;
        keepalive 32;
    }

    upstream ai_agent_server {
        server ai-agent-server:8222;
        keepalive 32;
    }

    # ===================================
    # Server ブロック
    # ===================================
    server {
        listen 80;
        server_name localhost;

        # セキュリティヘッダー
        add_header X-Content-Type-Options "nosniff" always;
        add_header X-Frame-Options "SAMEORIGIN" always;
        add_header X-XSS-Protection "1; mode=block" always;
        add_header Referrer-Policy "strict-origin-when-cross-origin" always;

        # ヘルスチェックエンドポイント（Nginx 自体）
        location = /health {
            access_log off;
            return 200 '{"status":"healthy"}';
            add_header Content-Type application/json;
        }

        # ===================================
        # System Server へのプロキシ
        # ===================================
        location /api/system/ {
            # レート制限
            limit_req zone=api_limit burst=20 nodelay;

            # パスの書き換え: /api/system/users/me -> /users/me
            rewrite ^/api/system/(.*) /$1 break;

            # プロキシ設定
            proxy_pass http://system_server;
            proxy_http_version 1.1;

            # プロキシヘッダー
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
            proxy_set_header Connection "";

            # タイムアウト設定
            proxy_connect_timeout 60s;
            proxy_send_timeout 60s;
            proxy_read_timeout 60s;

            # SSE 対応（Deep Research 進行状況ストリーム用）
            proxy_buffering off;
            proxy_cache off;
            proxy_set_header Cache-Control no-cache;

            # CORS ヘッダー
            add_header Access-Control-Allow-Origin "http://localhost" always;
            add_header Access-Control-Allow-Methods "GET, POST, PUT, PATCH, DELETE, OPTIONS" always;
            add_header Access-Control-Allow-Headers "Content-Type, Authorization, X-User-Id, Accept, Cache-Control" always;
            add_header Access-Control-Allow-Credentials "true" always;

            # Preflight リクエスト対応
            if ($request_method = 'OPTIONS') {
                add_header Access-Control-Allow-Origin "http://localhost" always;
                add_header Access-Control-Allow-Methods "GET, POST, PUT, PATCH, DELETE, OPTIONS" always;
                add_header Access-Control-Allow-Headers "Content-Type, Authorization, X-User-Id, Accept, Cache-Control" always;
                add_header Access-Control-Allow-Credentials "true" always;
                add_header Access-Control-Max-Age 3600 always;
                add_header Content-Length 0;
                add_header Content-Type text/plain;
                return 204;
            }
        }

        # ===================================
        # AI Agent Server へのプロキシ
        # ===================================
        location /api/ai/ {
            # レート制限
            limit_req zone=api_limit burst=20 nodelay;

            # パスの書き換え: /api/ai/deep-research/execute -> /deep-research/execute
            rewrite ^/api/ai/(.*) /$1 break;

            # プロキシ設定
            proxy_pass http://ai_agent_server;
            proxy_http_version 1.1;

            # プロキシヘッダー
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
            proxy_set_header Connection "";

            # タイムアウト設定（AI 処理の長時間実行に対応）
            proxy_connect_timeout 300s;
            proxy_send_timeout 300s;
            proxy_read_timeout 300s;

            # CORS ヘッダー
            add_header Access-Control-Allow-Origin "http://localhost" always;
            add_header Access-Control-Allow-Methods "GET, POST, PUT, PATCH, DELETE, OPTIONS" always;
            add_header Access-Control-Allow-Headers "Content-Type, Authorization, X-User-Id, Accept" always;
            add_header Access-Control-Allow-Credentials "true" always;

            # Preflight リクエスト対応
            if ($request_method = 'OPTIONS') {
                add_header Access-Control-Allow-Origin "http://localhost" always;
                add_header Access-Control-Allow-Methods "GET, POST, PUT, PATCH, DELETE, OPTIONS" always;
                add_header Access-Control-Allow-Headers "Content-Type, Authorization, X-User-Id, Accept" always;
                add_header Access-Control-Allow-Credentials "true" always;
                add_header Access-Control-Max-Age 3600 always;
                add_header Content-Length 0;
                add_header Content-Type text/plain;
                return 204;
            }
        }

        # ===================================
        # MCP Server へのアクセス拒否
        # ===================================
        location /api/mcp/ {
            access_log off;
            return 403 '{"error":"MCP Server is not accessible from external"}';
            add_header Content-Type application/json;
        }

        # ===================================
        # Frontend へのプロキシ
        # ===================================
        location / {
            # レート制限
            limit_req zone=frontend_limit burst=100 nodelay;

            # プロキシ設定
            proxy_pass http://frontend;
            proxy_http_version 1.1;

            # プロキシヘッダー
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
            proxy_set_header Connection "";

            # タイムアウト設定
            proxy_connect_timeout 60s;
            proxy_send_timeout 60s;
            proxy_read_timeout 60s;
        }

        # ===================================
        # カスタムエラーページ
        # ===================================
        error_page 502 /502.html;
        error_page 503 /503.html;
        error_page 504 /504.html;

        location = /502.html {
            root /usr/share/nginx/html/error-pages;
            internal;
        }

        location = /503.html {
            root /usr/share/nginx/html/error-pages;
            internal;
        }

        location = /504.html {
            root /usr/share/nginx/html/error-pages;
            internal;
        }
    }
}
```

### 2.3 nginx.conf（本番環境用 - 共通テンプレート）

本番環境の Nginx 設定は、クラウドプロバイダーによって異なります:
- **Google Cloud Run**: `nginx/nginx.gcp.conf`（HTTPS プロキシ、公開 URL）
- **Azure Container Apps**: `nginx/nginx.azure.conf`（HTTP プロキシ、内部 FQDN）

以下は共通の設定構造を示すテンプレートです（実際のファイルはクラウド固有の設定が含まれます）。

**ファイルパス（例）**: `nginx/nginx.gcp.conf` / `nginx/nginx.azure.conf`

```nginx
# ===================================
# Nginx リバースプロキシ設定（本番環境）
# ===================================

# Worker プロセス設定
worker_processes auto;
error_log /var/log/nginx/error.log warn;
pid /var/run/nginx.pid;

events {
    worker_connections 1024;
    use epoll;
}

http {
    # ===================================
    # 基本設定
    # ===================================
    include /etc/nginx/mime.types;
    default_type application/octet-stream;

    # ログフォーマット（JSON形式）
    log_format json_combined escape=json '{'
        '"time":"$time_iso8601",'
        '"remote_addr":"$remote_addr",'
        '"request_method":"$request_method",'
        '"request_uri":"$request_uri",'
        '"status":$status,'
        '"body_bytes_sent":$body_bytes_sent,'
        '"request_time":$request_time,'
        '"upstream_response_time":"$upstream_response_time",'
        '"upstream_addr":"$upstream_addr",'
        '"http_referer":"$http_referer",'
        '"http_user_agent":"$http_user_agent",'
        '"http_x_forwarded_for":"$http_x_forwarded_for"'
    '}';

    access_log /var/log/nginx/access.log json_combined;

    # パフォーマンス設定
    sendfile on;
    tcp_nopush on;
    tcp_nodelay on;
    keepalive_timeout 65;
    types_hash_max_size 2048;
    server_tokens off;  # Nginx バージョン非表示

    # アップロードサイズ制限（特許PDF用）
    client_max_body_size 10M;
    client_body_buffer_size 128k;

    # gzip 圧縮
    gzip on;
    gzip_vary on;
    gzip_proxied any;
    gzip_comp_level 6;
    gzip_min_length 256;
    gzip_types
        text/plain
        text/css
        text/xml
        text/javascript
        application/json
        application/javascript
        application/xml+rss
        application/xml
        image/svg+xml;

    # レート制限ゾーン定義
    limit_req_zone $binary_remote_addr zone=api_limit:10m rate=10r/s;
    limit_req_zone $binary_remote_addr zone=frontend_limit:10m rate=50r/s;

    # Upstream 定義（本番環境 - 環境変数から設定）
    upstream frontend {
        server ${FRONTEND_URL};
        keepalive 32;
    }

    upstream system_server {
        server ${SYSTEM_SERVER_URL};
        keepalive 32;
    }

    upstream ai_agent_server {
        server ${AI_AGENT_SERVER_URL};
        keepalive 32;
    }

    # ===================================
    # Server ブロック
    # ===================================
    server {
        listen ${PORT:-8080};
        server_name company-ai-agent.crowdchem.info;

        # セキュリティヘッダー（本番環境）
        add_header X-Content-Type-Options "nosniff" always;
        add_header X-Frame-Options "SAMEORIGIN" always;
        add_header X-XSS-Protection "1; mode=block" always;
        add_header Referrer-Policy "strict-origin-when-cross-origin" always;
        add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;

        # Content Security Policy（Frontend の Swagger UI 対応）
        add_header Content-Security-Policy "default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https:; font-src 'self' data:; connect-src 'self' https://company-ai-agent.crowdchem.info" always;

        # ヘルスチェックエンドポイント（Nginx 自体）
        location = /health {
            access_log off;
            return 200 '{"status":"healthy"}';
            add_header Content-Type application/json;
        }

        # ===================================
        # System Server へのプロキシ
        # ===================================
        location /api/system/ {
            # レート制限
            limit_req zone=api_limit burst=20 nodelay;

            # パスの書き換え: /api/system/users/me -> /users/me
            rewrite ^/api/system/(.*) /$1 break;

            # プロキシ設定（Cloud Run URL）
            proxy_pass https://company-ai-agent-system-server-741867225250.asia-northeast1.run.app;
            proxy_http_version 1.1;
            proxy_ssl_server_name on;

            # プロキシヘッダー
            proxy_set_header Host company-ai-agent-system-server-741867225250.asia-northeast1.run.app;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
            proxy_set_header Connection "";

            # タイムアウト設定
            proxy_connect_timeout 60s;
            proxy_send_timeout 60s;
            proxy_read_timeout 60s;

            # SSE 対応（Deep Research 進行状況ストリーム用）
            proxy_buffering off;
            proxy_cache off;
            proxy_set_header Cache-Control no-cache;

            # CORS ヘッダー
            add_header Access-Control-Allow-Origin "https://company-ai-agent.crowdchem.info" always;
            add_header Access-Control-Allow-Methods "GET, POST, PUT, PATCH, DELETE, OPTIONS" always;
            add_header Access-Control-Allow-Headers "Content-Type, Authorization, X-User-Id, Accept, Cache-Control" always;
            add_header Access-Control-Allow-Credentials "true" always;

            # Preflight リクエスト対応
            if ($request_method = 'OPTIONS') {
                add_header Access-Control-Allow-Origin "https://company-ai-agent.crowdchem.info" always;
                add_header Access-Control-Allow-Methods "GET, POST, PUT, PATCH, DELETE, OPTIONS" always;
                add_header Access-Control-Allow-Headers "Content-Type, Authorization, X-User-Id, Accept, Cache-Control" always;
                add_header Access-Control-Allow-Credentials "true" always;
                add_header Access-Control-Max-Age 3600 always;
                add_header Content-Length 0;
                add_header Content-Type text/plain;
                return 204;
            }
        }

        # ===================================
        # AI Agent Server へのプロキシ
        # ===================================
        location /api/ai/ {
            # レート制限
            limit_req zone=api_limit burst=20 nodelay;

            # パスの書き換え: /api/ai/deep-research/execute -> /deep-research/execute
            rewrite ^/api/ai/(.*) /$1 break;

            # プロキシ設定（Cloud Run URL）
            proxy_pass https://company-ai-agent-server-741867225250.asia-northeast1.run.app;
            proxy_http_version 1.1;
            proxy_ssl_server_name on;

            # プロキシヘッダー
            proxy_set_header Host company-ai-agent-server-741867225250.asia-northeast1.run.app;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
            proxy_set_header Connection "";

            # タイムアウト設定（AI 処理の長時間実行に対応）
            proxy_connect_timeout 300s;
            proxy_send_timeout 300s;
            proxy_read_timeout 300s;

            # CORS ヘッダー
            add_header Access-Control-Allow-Origin "https://company-ai-agent.crowdchem.info" always;
            add_header Access-Control-Allow-Methods "GET, POST, PUT, PATCH, DELETE, OPTIONS" always;
            add_header Access-Control-Allow-Headers "Content-Type, Authorization, X-User-Id, Accept" always;
            add_header Access-Control-Allow-Credentials "true" always;

            # Preflight リクエスト対応
            if ($request_method = 'OPTIONS') {
                add_header Access-Control-Allow-Origin "https://company-ai-agent.crowdchem.info" always;
                add_header Access-Control-Allow-Methods "GET, POST, PUT, PATCH, DELETE, OPTIONS" always;
                add_header Access-Control-Allow-Headers "Content-Type, Authorization, X-User-Id, Accept" always;
                add_header Access-Control-Allow-Credentials "true" always;
                add_header Access-Control-Max-Age 3600 always;
                add_header Content-Length 0;
                add_header Content-Type text/plain;
                return 204;
            }
        }

        # ===================================
        # MCP Server へのアクセス拒否
        # ===================================
        location /api/mcp/ {
            access_log off;
            return 403 '{"error":"MCP Server is not accessible from external"}';
            add_header Content-Type application/json;
        }

        # ===================================
        # Frontend へのプロキシ
        # ===================================
        location / {
            # レート制限
            limit_req zone=frontend_limit burst=100 nodelay;

            # プロキシ設定（Cloud Run URL）
            proxy_pass https://company-ai-agent-front-741867225250.asia-northeast1.run.app;
            proxy_http_version 1.1;
            proxy_ssl_server_name on;

            # プロキシヘッダー
            proxy_set_header Host company-ai-agent-front-741867225250.asia-northeast1.run.app;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
            proxy_set_header Connection "";

            # タイムアウト設定
            proxy_connect_timeout 60s;
            proxy_send_timeout 60s;
            proxy_read_timeout 60s;
        }

        # ===================================
        # カスタムエラーページ
        # ===================================
        error_page 502 /502.html;
        error_page 503 /503.html;
        error_page 504 /504.html;

        location = /502.html {
            root /usr/share/nginx/html/error-pages;
            internal;
        }

        location = /503.html {
            root /usr/share/nginx/html/error-pages;
            internal;
        }

        location = /504.html {
            root /usr/share/nginx/html/error-pages;
            internal;
        }
    }
}
```

**クラウド固有の設定差異**:

| 項目 | Google Cloud Run | Azure Container Apps |
|------|-----------------|---------------------|
| **Upstream URL** | `https://service-name-xxx.run.app` | `service-name.internal.japaneast.azurecontainerapps.io:PORT` |
| **プロキシプロトコル** | HTTPS（`proxy_ssl_server_name on`） | HTTP |
| **DNS リゾルバー** | デフォルト（Google Cloud DNS） | `resolver 168.63.129.16;`（Azure DNS） |
| **環境変数** | `GCP_FRONTEND_URL`, `GCP_SYSTEM_SERVER_URL`, `GCP_AI_AGENT_SERVER_URL` | `AZURE_FRONTEND_URL`, `AZURE_SYSTEM_SERVER_URL`, `AZURE_AI_AGENT_SERVER_URL` |
| **ポート設定** | `PORT=8080` | `PORT=8080` |

### 2.4 Dockerfile

**ファイルパス**: `nginx/Dockerfile`

```dockerfile
# ===================================
# Nginx リバースプロキシ - Dockerfile
# マルチクラウド対応（GCP + Azure）
# ===================================

FROM nginx:1.27-alpine

# 作業ディレクトリ
WORKDIR /etc/nginx

# gettext パッケージをインストール（envsubst コマンド用）
RUN apk add --no-cache gettext

# 不要なデフォルト設定を削除
RUN rm -f /etc/nginx/conf.d/default.conf

# 設定ファイルをコピー（マルチクラウド対応）
COPY nginx.dev.conf /etc/nginx/nginx.dev.conf
COPY nginx.gcp.conf /etc/nginx/nginx.gcp.conf
COPY nginx.azure.conf /etc/nginx/nginx.azure.conf

# エラーページをコピー
COPY error-pages/ /usr/share/nginx/html/error-pages/

# 起動スクリプトをコピー
COPY scripts/entrypoint.sh /entrypoint.sh

# 実行権限を付与
RUN chmod +x /entrypoint.sh

# エントリーポイント設定（環境切り替え処理）
ENTRYPOINT ["/entrypoint.sh"]

# デフォルトコマンド
CMD ["nginx", "-g", "daemon off;"]

# ヘルスチェック
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD wget --quiet --tries=1 --spider http://localhost/health || exit 1

# ポート公開（開発: 80, 本番: 8080）
EXPOSE 80 8080
```

**マルチクラウド対応のポイント**:
- 3つの設定ファイル（dev / gcp / azure）をすべて含める
- `gettext` パッケージで `envsubst` コマンドを使用可能に
- `entrypoint.sh` が `CLOUD_PROVIDER` 環境変数に応じて適切な設定を選択

### 2.5 起動スクリプト（環境変数置換）

**ファイルパス**: `nginx/scripts/entrypoint.sh`

```bash
#!/bin/sh
set -e

# 環境変数のデフォルト値設定
CLOUD_PROVIDER="${CLOUD_PROVIDER:-local}"
PORT="${PORT:-80}"

echo "🚀 Starting Nginx for ${CLOUD_PROVIDER} environment on port ${PORT}..."

# クラウドプロバイダーに応じた設定ファイルを選択
case "$CLOUD_PROVIDER" in
  gcp)
    echo "📦 Google Cloud Run mode detected"
    CONFIG_FILE="/etc/nginx/nginx.gcp.conf"
    # GCP: 環境変数を nginx.conf に埋め込む（envsubst 使用）
    envsubst '${GCP_FRONTEND_URL} ${GCP_SYSTEM_SERVER_URL} ${GCP_AI_AGENT_SERVER_URL} ${PORT}' \
        < "$CONFIG_FILE" > /etc/nginx/nginx.conf
    echo "✅ GCP config applied"
    ;;

  azure)
    echo "📦 Azure Container Apps mode detected"
    CONFIG_FILE="/etc/nginx/nginx.azure.conf"
    # Azure: 環境変数を nginx.conf に埋め込む（envsubst 使用）
    envsubst '${AZURE_FRONTEND_URL} ${AZURE_SYSTEM_SERVER_URL} ${AZURE_AI_AGENT_SERVER_URL} ${PORT}' \
        < "$CONFIG_FILE" > /etc/nginx/nginx.conf
    echo "✅ Azure config applied"
    ;;

  local|*)
    echo "🏠 Local development mode detected"
    CONFIG_FILE="/etc/nginx/nginx.dev.conf"
    cp "$CONFIG_FILE" /etc/nginx/nginx.conf
    echo "✅ Development config applied"
    ;;
esac

# 設定ファイルのシンタックスチェック
echo "🔍 Checking nginx configuration..."
nginx -t

# Nginx を起動
echo "✅ Starting nginx..."
exec "$@"
```

**マルチクラウド切り替えロジック**:
- `CLOUD_PROVIDER` 環境変数で動作モードを判定（`local` / `gcp` / `azure`）
- GCP: `GCP_*` 環境変数を使用、HTTPS プロキシ設定
- Azure: `AZURE_*` 環境変数を使用、HTTP プロキシ + Azure DNS設定
- Local: 環境変数置換なし、Docker Compose サービス名を使用

### 2.6 カスタムエラーページ

#### 502.html

**ファイルパス**: `nginx/error-pages/502.html`

```html
<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>502 Bad Gateway</title>
    <style>
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            display: flex;
            align-items: center;
            justify-content: center;
            height: 100vh;
            margin: 0;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: #fff;
        }
        .error-container {
            text-align: center;
            padding: 2rem;
            background: rgba(255, 255, 255, 0.1);
            border-radius: 1rem;
            backdrop-filter: blur(10px);
        }
        h1 { font-size: 4rem; margin: 0; }
        p { font-size: 1.2rem; margin: 1rem 0; }
    </style>
</head>
<body>
    <div class="error-container">
        <h1>502</h1>
        <p>バックエンドサービスに接続できませんでした。</p>
        <p>しばらくしてから再度お試しください。</p>
    </div>
</body>
</html>
```

#### 503.html

**ファイルパス**: `nginx/error-pages/503.html`

```html
<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>503 Service Unavailable</title>
    <style>
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            display: flex;
            align-items: center;
            justify-content: center;
            height: 100vh;
            margin: 0;
            background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
            color: #fff;
        }
        .error-container {
            text-align: center;
            padding: 2rem;
            background: rgba(255, 255, 255, 0.1);
            border-radius: 1rem;
            backdrop-filter: blur(10px);
        }
        h1 { font-size: 4rem; margin: 0; }
        p { font-size: 1.2rem; margin: 1rem 0; }
    </style>
</head>
<body>
    <div class="error-container">
        <h1>503</h1>
        <p>サービスが一時的に利用できません。</p>
        <p>メンテナンス中の可能性があります。</p>
    </div>
</body>
</html>
```

#### 504.html

**ファイルパス**: `nginx/error-pages/504.html`

```html
<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>504 Gateway Timeout</title>
    <style>
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            display: flex;
            align-items: center;
            justify-content: center;
            height: 100vh;
            margin: 0;
            background: linear-gradient(135deg, #fa709a 0%, #fee140 100%);
            color: #fff;
        }
        .error-container {
            text-align: center;
            padding: 2rem;
            background: rgba(255, 255, 255, 0.1);
            border-radius: 1rem;
            backdrop-filter: blur(10px);
        }
        h1 { font-size: 4rem; margin: 0; }
        p { font-size: 1.2rem; margin: 1rem 0; }
    </style>
</head>
<body>
    <div class="error-container">
        <h1>504</h1>
        <p>リクエストがタイムアウトしました。</p>
        <p>処理に時間がかかっています。再度お試しください。</p>
    </div>
</body>
</html>
```

---

## 3. Docker Compose 統合

### 3.1 docker-compose.yml への追加

**ファイルパス**: `docker-compose.yml`

以下のサービスを追加します：

```yaml
services:
  # ===================================
  # Nginx リバースプロキシ
  # ===================================
  nginx:
    build:
      context: ./nginx
      dockerfile: Dockerfile
    container_name: ak-nginx
    ports:
      - "80:80"
    environment:
      - ENVIRONMENT=development
      - PORT=80
    depends_on:
      - frontend
      - system-server
      - ai-agent-server
    networks:
      - app-network
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "wget", "--quiet", "--tries=1", "--spider", "http://localhost/health"]
      interval: 30s
      timeout: 3s
      retries: 3
      start_period: 5s

  # ===================================
  # Frontend（ポート公開を削除）
  # ===================================
  frontend:
    # ... 既存の設定 ...
    # ports:
    #   - "3333:3333"  # ← コメントアウト（Nginx 経由でアクセス）
    networks:
      - app-network

  # ===================================
  # System Server（ポート公開を削除）
  # ===================================
  system-server:
    # ... 既存の設定 ...
    # ports:
    #   - "3755:3755"  # ← コメントアウト（Nginx 経由でアクセス）
    networks:
      - app-network

  # ===================================
  # AI Agent Server（ポート公開を削除）
  # ===================================
  ai-agent-server:
    # ... 既存の設定 ...
    # ports:
    #   - "8222:8222"  # ← コメントアウト（Nginx 経由でアクセス）
    networks:
      - app-network

  # MCP Server はポート公開を維持（内部サービス用）
  mcp-server:
    # ... 既存の設定 ...
    ports:
      - "8030:8000"  # ← 維持（AI Agent Server からの直接アクセス用）
    networks:
      - app-network

networks:
  app-network:
    driver: bridge
```

### 3.2 開発環境での起動方法

```bash
# すべてのサービスを起動（Nginx を含む）
docker-compose up --build

# Nginx 経由でアクセス
open http://localhost/
```

---

## 4. 本番環境デプロイ設定

### 4.1 Google Cloud Run デプロイ

#### 4.1.1 Cloud Build 設定

**ファイルパス**: `infra/cloud-build/cloudbuild-nginx.yaml`

```yaml
# ===================================
# Cloud Build - Nginx デプロイ設定
# ===================================

steps:
  # ステップ 1: Docker イメージをビルド
  - name: 'gcr.io/cloud-builders/docker'
    args:
      - 'build'
      - '-t'
      - 'asia-northeast1-docker.pkg.dev/aiproduct-crowdchem/cloud-run-source-deploy/nginx:$COMMIT_SHA'
      - '-t'
      - 'asia-northeast1-docker.pkg.dev/aiproduct-crowdchem/cloud-run-source-deploy/nginx:latest'
      - '-f'
      - 'nginx/Dockerfile'
      - 'nginx/'

  # ステップ 2: Artifact Registry にプッシュ
  - name: 'gcr.io/cloud-builders/docker'
    args:
      - 'push'
      - 'asia-northeast1-docker.pkg.dev/aiproduct-crowdchem/cloud-run-source-deploy/nginx:$COMMIT_SHA'

  - name: 'gcr.io/cloud-builders/docker'
    args:
      - 'push'
      - 'asia-northeast1-docker.pkg.dev/aiproduct-crowdchem/cloud-run-source-deploy/nginx:latest'

  # ステップ 3: Cloud Run にデプロイ
  - name: 'gcr.io/google.com/cloudsdktool/cloud-sdk'
    entrypoint: gcloud
    args:
      - 'run'
      - 'deploy'
      - 'company-ai-agent-nginx'
      - '--image'
      - 'asia-northeast1-docker.pkg.dev/aiproduct-crowdchem/cloud-run-source-deploy/nginx:$COMMIT_SHA'
      - '--region'
      - 'asia-northeast1'
      - '--platform'
      - 'managed'
      - '--allow-unauthenticated'
      - '--port'
      - '8080'
      - '--cpu'
      - '1000m'
      - '--memory'
      - '512Mi'
      - '--min-instances'
      - '1'
      - '--max-instances'
      - '10'
      - '--timeout'
      - '300'
      - '--set-env-vars'
      - 'ENVIRONMENT=production,FRONTEND_URL=https://company-ai-agent-front-741867225250.asia-northeast1.run.app,SYSTEM_SERVER_URL=https://company-ai-agent-system-server-741867225250.asia-northeast1.run.app,AI_AGENT_SERVER_URL=https://company-ai-agent-server-741867225250.asia-northeast1.run.app'

options:
  logging: CLOUD_LOGGING_ONLY
  machineType: 'N1_HIGHCPU_8'

timeout: '1200s'
```

#### 4.1.2 Cloud Run サービス設定

**サービス名**: `company-ai-agent-nginx`

**設定**:
- リージョン: `asia-northeast1`
- CPU: 1000m（1 vCPU）
- メモリ: 512Mi
- 最小インスタンス数: 1
- 最大インスタンス数: 10
- リクエストタイムアウト: 300 秒
- 認証: すべてのユーザーに許可（`--allow-unauthenticated`）

**環境変数**:
```bash
CLOUD_PROVIDER=gcp
PORT=8080
GCP_FRONTEND_URL=https://company-ai-agent-front-741867225250.asia-northeast1.run.app
GCP_SYSTEM_SERVER_URL=https://company-ai-agent-system-server-741867225250.asia-northeast1.run.app
GCP_AI_AGENT_SERVER_URL=https://company-ai-agent-server-741867225250.asia-northeast1.run.app
```

#### 4.1.3 カスタムドメインのマッピング

**手順**:

1. **Cloud Run コンソールでドメインマッピングを作成**:
   ```bash
   gcloud run domain-mappings create \
     --service company-ai-agent-nginx \
     --domain company-ai-agent.crowdchem.info \
     --region asia-northeast1
   ```

2. **DNS レコードを設定**:
   - Google Cloud が提供する IP アドレスを確認
   - DNS プロバイダーで A レコードを追加:
     ```
     Type: A
     Name: company-ai-agent
     Value: [Cloud Run の IP アドレス]
     ```

3. **SSL 証明書の自動発行を待つ**:
   - Google 管理証明書が自動的に発行される（数分〜数時間）
   - 証明書のステータスを確認:
     ```bash
     gcloud run domain-mappings describe \
       --domain company-ai-agent.crowdchem.info \
       --region asia-northeast1
     ```

### 4.2 Azure Container Apps デプロイ

#### 4.2.1 Azure Pipelines 設定

**ファイルパス**: `infra/azure-pipelines/build-and-deploy-nginx.yml`

**パイプライン構成**:

```yaml
# ===================================
# Azure Pipelines - Nginx デプロイ設定
# ===================================

trigger:
  branches:
    include:
      - master
  paths:
    include:
      - nginx/*
      - infra/azure-pipelines/build-and-deploy-nginx.yml

stages:
  # ステージ 1: ビルドとプッシュ
  - stage: Build
    jobs:
      - job: BuildImage
        steps:
          # ACR にログイン
          - task: AzureCLI@2
            inputs:
              azureSubscription: 'AzureServiceConnection'
              scriptType: 'bash'
              inlineScript: az acr login --name companyregistry

          # Docker イメージをビルドしてACRにプッシュ
          - task: AzureCLI@2
            inputs:
              azureSubscription: 'AzureServiceConnection'
              scriptType: 'bash'
              inlineScript: |
                az acr build \
                  --registry companyregistry \
                  --image nginx:$BUILD_SOURCEVERSION \
                  --image nginx:latest \
                  --file nginx/Dockerfile \
                  nginx/

  # ステージ 2: Container Apps へのデプロイ
  - stage: Deploy
    dependsOn: Build
    jobs:
      - deployment: DeployToACA
        environment: 'Production'
        strategy:
          runOnce:
            deploy:
              steps:
                # Container Apps Environment の作成（初回のみ）
                - task: AzureCLI@2
                  inputs:
                    azureSubscription: 'AzureServiceConnection'
                    scriptType: 'bash'
                    inlineScript: |
                      if ! az containerapp env show \
                        --resource-group company-ai-agent-rg \
                        --name company-env &> /dev/null; then
                        az containerapp env create \
                          --resource-group company-ai-agent-rg \
                          --name company-env \
                          --location japaneast
                      fi

                # Nginx Container App のデプロイ
                - task: AzureCLI@2
                  inputs:
                    azureSubscription: 'AzureServiceConnection'
                    scriptType: 'bash'
                    inlineScript: |
                      az containerapp update \
                        --resource-group company-ai-agent-rg \
                        --name company-nginx \
                        --image companyregistry.azurecr.io/nginx:$BUILD_SOURCEVERSION \
                        --set-env-vars \
                          CLOUD_PROVIDER=azure \
                          PORT=8080 \
                          AZURE_FRONTEND_URL=company-frontend.internal.japaneast.azurecontainerapps.io:3333 \
                          AZURE_SYSTEM_SERVER_URL=company-system-server.internal.japaneast.azurecontainerapps.io:3755 \
                          AZURE_AI_AGENT_SERVER_URL=company-ai-agent-server.internal.japaneast.azurecontainerapps.io:8222
```

#### 4.2.2 Container App 設定

**Container App 名**: `company-nginx`

**設定**:
- リージョン: `japaneast`
- Container Apps Environment: `company-env`
- CPU: 1.0 コア
- メモリ: 512Mi
- 最小レプリカ数: 1
- 最大レプリカ数: 10
- Ingress: External（外部公開）
- ターゲットポート: 8080

**環境変数**:
```bash
CLOUD_PROVIDER=azure
PORT=8080
AZURE_FRONTEND_URL=company-frontend.internal.japaneast.azurecontainerapps.io:3333
AZURE_SYSTEM_SERVER_URL=company-system-server.internal.japaneast.azurecontainerapps.io:3755
AZURE_AI_AGENT_SERVER_URL=company-ai-agent-server.internal.japaneast.azurecontainerapps.io:8222
```

#### 4.2.3 Azure Container Registry 設定

**レジストリ名**: `companyregistry`
**ログインサーバー**: `companyregistry.azurecr.io`

**認証方法**:
- Container Apps は Managed Identity を使用して ACR にアクセス
- Azure Pipelines は Service Connection を使用

---

## 5. 環境変数管理

### 5.1 開発環境（.env）

Nginx サービスでは環境変数を直接使用しません。`docker-compose.yml` で設定します。

### 5.2 本番環境（Google Cloud Run）

**必須環境変数**:

| 変数名 | 説明 | 例 |
|--------|------|-----|
| `CLOUD_PROVIDER` | クラウドプロバイダー | `gcp` |
| `PORT` | リスンポート | `8080` |
| `GCP_FRONTEND_URL` | Frontend の Cloud Run URL | `https://company-ai-agent-front-741867225250.asia-northeast1.run.app` |
| `GCP_SYSTEM_SERVER_URL` | System Server の Cloud Run URL | `https://company-ai-agent-system-server-741867225250.asia-northeast1.run.app` |
| `GCP_AI_AGENT_SERVER_URL` | AI Agent Server の Cloud Run URL | `https://company-ai-agent-server-741867225250.asia-northeast1.run.app` |

**設定方法**:
```bash
gcloud run services update company-ai-agent-nginx \
  --region asia-northeast1 \
  --set-env-vars "CLOUD_PROVIDER=gcp,PORT=8080,GCP_FRONTEND_URL=https://...,GCP_SYSTEM_SERVER_URL=https://...,GCP_AI_AGENT_SERVER_URL=https://..."
```

### 5.3 本番環境（Azure Container Apps）

**必須環境変数**:

| 変数名 | 説明 | 例 |
|--------|------|-----|
| `CLOUD_PROVIDER` | クラウドプロバイダー | `azure` |
| `PORT` | リスンポート | `8080` |
| `AZURE_FRONTEND_URL` | Frontend の内部 FQDN | `company-frontend.internal.japaneast.azurecontainerapps.io:3333` |
| `AZURE_SYSTEM_SERVER_URL` | System Server の内部 FQDN | `company-system-server.internal.japaneast.azurecontainerapps.io:3755` |
| `AZURE_AI_AGENT_SERVER_URL` | AI Agent Server の内部 FQDN | `company-ai-agent-server.internal.japaneast.azurecontainerapps.io:8222` |

**設定方法**:
```bash
az containerapp update \
  --resource-group company-ai-agent-rg \
  --name company-nginx \
  --set-env-vars "CLOUD_PROVIDER=azure" "PORT=8080" "AZURE_FRONTEND_URL=company-frontend.internal.japaneast.azurecontainerapps.io:3333" "AZURE_SYSTEM_SERVER_URL=..." "AZURE_AI_AGENT_SERVER_URL=..."
```

---

## 6. セキュリティ設定

### 6.1 セキュリティヘッダー

| ヘッダー | 設定値 | 目的 |
|---------|-------|------|
| `X-Content-Type-Options` | `nosniff` | MIME タイプスニッフィング防止 |
| `X-Frame-Options` | `SAMEORIGIN` | クリックジャッキング防止 |
| `X-XSS-Protection` | `1; mode=block` | XSS 攻撃検知（レガシーブラウザ用） |
| `Referrer-Policy` | `strict-origin-when-cross-origin` | リファラー情報の制御 |
| `Strict-Transport-Security` | `max-age=31536000; includeSubDomains` | HTTPS 強制（本番のみ） |
| `Content-Security-Policy` | カスタム設定 | XSS、インジェクション攻撃防止 |

### 6.2 レート制限

**API エンドポイント** (`/api/*`):
- レート: 10 req/sec per IP
- バースト: 20 requests
- 超過時: `429 Too Many Requests`

**Frontend** (`/`):
- レート: 50 req/sec per IP
- バースト: 100 requests
- 超過時: `429 Too Many Requests`

**設定例**:
```nginx
limit_req_zone $binary_remote_addr zone=api_limit:10m rate=10r/s;
limit_req zone=api_limit burst=20 nodelay;
```

### 6.3 MCP Server アクセス制御

**Nginx での制限**:
```nginx
location /api/mcp/ {
    access_log off;
    return 403 '{"error":"MCP Server is not accessible from external"}';
    add_header Content-Type application/json;
}
```

**MCP Server 側の IP 制限** (`mcp-server/.env`):
```bash
AUTH_METHOD=ip
ALLOWED_IPS_STR=ai-agent-server
TRUST_PROXY_HEADERS=true
```

---

## 7. モニタリング・ログ設定

### 7.1 アクセスログ（JSON 形式）

**ログフォーマット**:
```nginx
log_format json_combined escape=json '{'
    '"time":"$time_iso8601",'
    '"remote_addr":"$remote_addr",'
    '"request_method":"$request_method",'
    '"request_uri":"$request_uri",'
    '"status":$status,'
    '"body_bytes_sent":$body_bytes_sent,'
    '"request_time":$request_time,'
    '"upstream_response_time":"$upstream_response_time",'
    '"upstream_addr":"$upstream_addr",'
    '"http_referer":"$http_referer",'
    '"http_user_agent":"$http_user_agent",'
    '"http_x_forwarded_for":"$http_x_forwarded_for"'
'}';
```

**ログ例**:
```json
{
  "time": "2025-12-02T10:30:45+09:00",
  "remote_addr": "203.0.113.42",
  "request_method": "POST",
  "request_uri": "/api/system/threads/123/messages",
  "status": 200,
  "body_bytes_sent": 1234,
  "request_time": 0.125,
  "upstream_response_time": "0.120",
  "upstream_addr": "system-server:3755",
  "http_referer": "https://company-ai-agent.crowdchem.info/",
  "http_user_agent": "Mozilla/5.0..."
}
```

### 7.2 エラーログ

**ログレベル**:
- 開発環境: `debug`
- 本番環境: `warn`

**ログ出力先**:
- `stdout` / `stderr`（Cloud Run のログと統合）

### 7.3 Cloud Logging での確認

**Cloud Run ログビューア**:
```bash
gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=company-ai-agent-nginx" \
  --limit 50 \
  --format json
```

**ログフィルタ例**:
```
resource.type="cloud_run_revision"
resource.labels.service_name="company-ai-agent-nginx"
severity>=WARNING
```

---

## 8. 移行計画

### 8.1 段階的移行手順

#### Phase 1: 開発環境での検証（1週間）

**タスク**:
1. Nginx ディレクトリの作成とファイル配置
2. `docker-compose.yml` への Nginx サービス追加
3. ローカル環境での動作確認:
   - `http://localhost/` → Frontend
   - `http://localhost/api/system/` → System Server
   - `http://localhost/api/ai/` → AI Agent Server
   - `http://localhost/api/mcp/` → 403 エラー
4. SSE ストリーミングの動作確認（Deep Research）
5. 特許 PDF アップロードの動作確認
6. レート制限の動作確認

**成功基準**:
- すべてのサービスが Nginx 経由でアクセス可能
- パフォーマンスが直接アクセスと同等
- エラーハンドリングが正常に動作

#### Phase 2: 本番環境へのデプロイ（2週間）

**タスク**:
1. Cloud Build 設定ファイルの作成（`cloudbuild-nginx.yaml`）
2. Cloud Run サービスの作成:
   ```bash
   gcloud run deploy company-ai-agent-nginx \
     --image asia-northeast1-docker.pkg.dev/.../nginx:latest \
     --region asia-northeast1 \
     --platform managed \
     --allow-unauthenticated \
     --port 8080 \
     --cpu 1000m \
     --memory 512Mi \
     --min-instances 1 \
     --max-instances 10
   ```
3. 環境変数の設定
4. カスタムドメインのマッピング（`company-ai-agent.crowdchem.info`）
5. SSL 証明書の発行待ち

**成功基準**:
- Nginx サービスが Cloud Run で正常に起動
- ヘルスチェックが成功
- カスタムドメインからアクセス可能
- SSL 証明書が有効

#### Phase 3: DNS 切り替え（1日）

**タスク**:
1. 新しい Nginx URL へのアクセステスト
2. DNS レコードの更新:
   - `company-ai-agent.crowdchem.info` → Nginx の Cloud Run IP
3. DNS 伝播の待機（最大48時間、通常は数時間）
4. 既存サービスの CORS 設定更新:
   - System Server: Nginx のドメインを許可オリジンに追加
   - AI Agent Server: Nginx のドメインを許可オリジンに追加

**成功基準**:
- 新しいドメインからすべての機能が動作
- 既存ユーザーがアクセス可能
- エラーレートが増加しない

#### Phase 4: モニタリングと最適化（1週間）

**タスク**:
1. Cloud Logging でアクセスログを監視
2. パフォーマンスメトリクスの確認（レスポンスタイム、エラーレート）
3. レート制限のチューニング
4. キャッシュ設定の最適化
5. 既存サービスのポート公開を無効化（セキュリティ強化）

**成功基準**:
- エラーレート < 1%
- 平均レスポンスタイム < 200ms
- ユーザーからの問題報告なし

### 8.2 ロールバック手順

Nginx 導入後に問題が発生した場合のロールバック手順：

1. **DNS レコードを元に戻す**:
   ```
   company-ai-agent.crowdchem.info → Frontend の Cloud Run IP
   ```

2. **各サービスの CORS 設定を元に戻す**:
   - System Server: Nginx のドメインを削除
   - AI Agent Server: Nginx のドメインを削除

3. **既存サービスのポート公開を再有効化**:
   - `docker-compose.yml` で各サービスの `ports` 設定をアンコメント

4. **Nginx サービスを停止**:
   ```bash
   docker-compose stop nginx
   ```

---

## 9. テスト計画

### 9.1 機能テスト

| テストケース | 期待される結果 | 確認方法 |
|------------|---------------|---------|
| Frontend アクセス | `http://localhost/` で React アプリが表示される | ブラウザで確認 |
| System API アクセス | `http://localhost/api/system/users/me` で API レスポンスが返る | curl コマンド |
| AI Agent API アクセス | `http://localhost/api/ai/docs` で Swagger UI が表示される | ブラウザで確認 |
| MCP API アクセス拒否 | `http://localhost/api/mcp/health` で 403 エラー | curl コマンド |
| SSE ストリーミング | Deep Research 進行状況が正常にストリーミングされる | ブラウザの Network タブ |
| PDF アップロード | 10MB 以下のファイルがアップロードできる | Frontend からテスト |
| ヘルスチェック | `http://localhost/health` で `{"status":"healthy"}` が返る | curl コマンド |

### 9.2 パフォーマンステスト

**ツール**: Apache Bench（ab）

```bash
# Frontend への負荷テスト（100 同時接続、1000 リクエスト）
ab -n 1000 -c 100 http://localhost/

# System API への負荷テスト
ab -n 1000 -c 100 -H "Authorization: Bearer xxx" http://localhost/api/system/threads

# AI Agent API への負荷テスト
ab -n 500 -c 50 http://localhost/api/ai/docs
```

**期待値**:
- スループット: 1000 req/sec 以上
- 平均レスポンスタイム: 100ms 以下
- エラーレート: 0%

### 9.3 セキュリティテスト

| テストケース | 期待される結果 | 確認方法 |
|------------|---------------|---------|
| セキュリティヘッダー | `X-Content-Type-Options`, `X-Frame-Options` 等が設定されている | ブラウザの DevTools |
| CORS 設定 | 許可されたオリジンのみアクセス可能 | curl コマンド |
| レート制限 | 10 req/sec を超えると 429 エラー | ab コマンド |
| MCP アクセス制御 | 外部から `/api/mcp/` にアクセスできない | curl コマンド |
| ファイルサイズ制限 | 10MB を超える PDF アップロードが拒否される | Frontend からテスト |

---

## 10. トラブルシューティング

### 10.1 よくある問題と解決策

#### 問題 1: Nginx が起動しない

**症状**:
```
nginx: [emerg] bind() to 0.0.0.0:80 failed (98: Address already in use)
```

**原因**: ポート 80 が既に使用されている

**解決策**:
```bash
# ポート使用状況を確認
sudo lsof -i :80

# 既存のプロセスを停止
sudo systemctl stop apache2  # Apache の場合
```

#### 問題 2: Backend サービスに接続できない

**症状**:
```
502 Bad Gateway
```

**原因**: Backend サービスが起動していない、または DNS 解決に失敗

**解決策**:
```bash
# Backend サービスの起動状況を確認
docker-compose ps

# ログを確認
docker-compose logs system-server
docker-compose logs ai-agent-server

# ネットワーク接続を確認
docker exec -it ak-nginx ping system-server
```

#### 問題 3: CORS エラーが発生する

**症状**:
```
Access to XMLHttpRequest at 'http://localhost/api/system/...' from origin 'http://localhost:3000' has been blocked by CORS policy
```

**原因**: Nginx の CORS 設定が不適切

**解決策**:
1. `nginx.conf` の CORS ヘッダーを確認
2. `Access-Control-Allow-Origin` が正しいオリジンを指定しているか確認
3. Preflight リクエスト（OPTIONS）が正しく処理されているか確認

#### 問題 4: SSE ストリーミングが切断される

**症状**: Deep Research の進行状況が途中で停止する

**原因**: プロキシバッファリングが有効になっている

**解決策**:
```nginx
# nginx.conf に以下を追加
proxy_buffering off;
proxy_cache off;
proxy_read_timeout 3600s;
```

---

## 11. 参考資料

### 11.1 Nginx ドキュメント

- [Nginx 公式ドキュメント](https://nginx.org/en/docs/)
- [Nginx リバースプロキシガイド](https://docs.nginx.com/nginx/admin-guide/web-server/reverse-proxy/)
- [Nginx セキュリティベストプラクティス](https://www.nginx.com/blog/nginx-security-best-practices/)

### 11.2 Google Cloud ドキュメント

- [Cloud Run カスタムドメイン](https://cloud.google.com/run/docs/mapping-custom-domains)
- [Cloud Build](https://cloud.google.com/build/docs)
- [Cloud Logging](https://cloud.google.com/logging/docs)

### 11.3 関連ドキュメント

- [要件定義書](./requirements/common/nginx-routing.md)
- [CLAUDE.md](/CLAUDE.md)
- [docker-compose.yml](/docker-compose.yml)

---

## 12. 変更履歴

| 日付 | バージョン | 変更内容 | 作成者 |
|------|-----------|---------|--------|
| 2025-12-02 | 1.0 | 初版作成 | Claude Code |
| 2025-12-02 | 1.1 | マルチクラウド対応（Google Cloud + Azure）の詳細設計追加 | Claude Code |
