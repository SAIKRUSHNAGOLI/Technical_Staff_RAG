# Nginx リバースプロキシ

マルチクラウド対応の Nginx リバースプロキシサーバー。Google Cloud Run、Azure Container Apps、Docker Compose 開発環境の 3 つの環境に対応しています。

## 概要

このディレクトリには、アプリケーション全体のエントリーポイントとして機能する Nginx リバースプロキシの設定が含まれています。
フロントエンド、System Server、AI Agent Server へのリクエストを適切にルーティングし、セキュリティ、パフォーマンス、可用性を確保します。

## ディレクトリ構成

```bash
nginx/
├── Dockerfile              # Nginxコンテナイメージのビルド定義
├── nginx.dev.conf          # 開発環境用設定（Docker Compose）
├── nginx.gcp.conf          # GCP本番環境用設定（Cloud Run）
├── nginx.azure.conf        # Azure本番環境用設定（Container Apps）
├── scripts/
│   └── entrypoint.sh       # 環境に応じた設定ファイル選択スクリプト
└── error-pages/            # カスタムエラーページ
    ├── 502.html            # Bad Gateway
    ├── 503.html            # Service Unavailable
    └── 504.html            # Gateway Timeout
```

## 主要機能

### 1. マルチクラウド対応

環境変数 `CLOUD_PROVIDER` に基づいて、適切な設定ファイルを自動選択します：

- `local`（デフォルト）: `nginx.dev.conf` を使用（Docker Compose 開発環境）
- `gcp`: `nginx.gcp.conf` を使用（Google Cloud Run 本番環境）
- `azure`: `nginx.azure.conf` を使用（Azure Container Apps 本番環境）

### 2. ルーティング

以下のパスに基づいてバックエンドサービスへプロキシします：

| パス           | 転送先          | 説明                                                     |
| -------------- | --------------- | -------------------------------------------------------- |
| `/`            | Frontend        | React アプリケーション                                   |
| `/api/system/` | System Server   | システム管理 API（パス書き換え: `/api/system/*` → `/*`） |
| `/api/ai/`     | AI Agent Server | AI エージェント API（パス書き換え: `/api/ai/*` → `/*`）  |
| `/api/mcp/`    | アクセス拒否    | MCP Server は外部からアクセス不可（403 を返す）          |
| `/health`      | Nginx 自体      | ヘルスチェックエンドポイント                             |

### 3. セキュリティ機能

- **セキュリティヘッダー**: XSS 保護、Content-Type-Options、Frame-Options 等
- **CORS 設定**: 本番環境は固定 Origin、開発環境は動的 Origin 許可
- **レート制限**: API エンドポイントは 10req/s、フロントエンドは 50req/s（開発環境は緩和）
- **MCP Server 保護**: 外部からの直接アクセスを拒否（AI Agent Server からのみアクセス可能）

### 4. パフォーマンス最適化

- **gzip 圧縮**: テキスト、JSON、JavaScript 等を自動圧縮
- **Keep-Alive**: バックエンド接続の再利用（keepalive 32）
- **バッファリング制御**: SSE（Server-Sent Events）対応のため、特定エンドポイントでバッファリング無効化

### 5. タイムアウト設定

長時間実行される処理に対応するため、以下のタイムアウト設定を適用：

- **System Server / AI Agent Server**: 30 分（1800 秒）
  - 特許クリアランス処理
  - 特許ホワイトスペース探索処理
- **Frontend**: 60 秒

### 6. ログ設定

- **アクセスログ**: JSON 形式で標準出力に出力（Cloud Logging/Azure Monitor で収集）
- **エラーログ**: 標準出力に出力（本番環境は `warn`、開発環境は `debug`）

### 7. カスタムエラーページ

502、503、504 エラーに対して、日本語のカスタムエラーページを表示します。

## 環境変数

### 共通環境変数

| 変数名           | デフォルト値 | 説明                                                  |
| ---------------- | ------------ | ----------------------------------------------------- |
| `CLOUD_PROVIDER` | `local`      | クラウドプロバイダー（`local`/`gcp`/`azure`）         |
| `PORT`           | `80`         | Nginx のリスニングポート（GCP/Azure では通常 `8080`） |

### GCP 環境変数（`CLOUD_PROVIDER=gcp` の場合）

| 変数名                    | 必須 | 説明                             |
| ------------------------- | ---- | -------------------------------- |
| `GCP_FRONTEND_URL`        | ✅   | Frontend の Cloud Run URL        |
| `GCP_SYSTEM_SERVER_URL`   | ✅   | System Server の Cloud Run URL   |
| `GCP_AI_AGENT_SERVER_URL` | ✅   | AI Agent Server の Cloud Run URL |

### Azure 環境変数（`CLOUD_PROVIDER=azure` の場合）

| 変数名                      | 必須 | 説明                                        |
| --------------------------- | ---- | ------------------------------------------- |
| `AZURE_FRONTEND_URL`        | ✅   | Frontend の Container Apps 内部 FQDN        |
| `AZURE_SYSTEM_SERVER_URL`   | ✅   | System Server の Container Apps 内部 FQDN   |
| `AZURE_AI_AGENT_SERVER_URL` | ✅   | AI Agent Server の Container Apps 内部 FQDN |

## 使用方法

### 開発環境（Docker Compose）

```yaml
# docker-compose.yml
services:
  nginx:
    build:
      context: ./nginx
      dockerfile: Dockerfile
    environment:
      - CLOUD_PROVIDER=local
      - PORT=80
    ports:
      - "80:80"
```

### GCP Cloud Run

環境変数を設定してデプロイ：

```bash
gcloud run deploy nginx \
  --set-env-vars CLOUD_PROVIDER=gcp \
  --set-env-vars PORT=8080 \
  --set-env-vars GCP_FRONTEND_URL=https://... \
  --set-env-vars GCP_SYSTEM_SERVER_URL=https://... \
  --set-env-vars GCP_AI_AGENT_SERVER_URL=https://...
```

### Azure Container Apps

環境変数を設定してデプロイ：

```bash
az containerapp update \
  --set-env-vars CLOUD_PROVIDER=azure \
  --set-env-vars PORT=8080 \
  --set-env-vars AZURE_FRONTEND_URL=... \
  --set-env-vars AZURE_SYSTEM_SERVER_URL=... \
  --set-env-vars AZURE_AI_AGENT_SERVER_URL=...
```

## ビルドとデプロイ

### ローカルビルド

```bash
cd nginx
docker build -t nginx-proxy .
```

### 動作確認

```bash
# 設定ファイルのシンタックスチェック
docker run --rm nginx-proxy nginx -t

# ヘルスチェック
curl http://localhost/health
```

## 設定ファイルの詳細

### nginx.dev.conf（開発環境）

- Docker Compose のサービス名を使用（`frontend:3333`、`system-server:3755`等）
- 動的 CORS Origin 許可（`$http_origin`）
- レート制限を緩和（Vite の大量モジュールリクエストに対応）
- デバッグログ有効

### nginx.gcp.conf（GCP 本番環境）

- Cloud Run URL を使用（環境変数で置換）
- HTTPS 接続（`proxy_ssl_server_name on`）
- 固定 CORS Origin（`https://company-ai-agent.crowdchem.info`）
- HSTS ヘッダー設定
- Google DNS（8.8.8.8）を使用

### nginx.azure.conf（Azure 本番環境）

- Azure Container Apps 内部 FQDN を使用（環境変数で置換）
- HTTP 接続（内部ネットワーク）
- 固定 CORS Origin（`https://company-ai-agent.crowdchem.info`）
- HSTS ヘッダー設定
- Azure DNS（168.63.129.16）を使用

## トラブルシューティング

### 設定ファイルの検証

```bash
# コンテナ内で設定を確認
docker exec <container-name> nginx -t

# 設定ファイルの内容を確認
docker exec <container-name> cat /etc/nginx/nginx.conf
```

### ログの確認

```bash
# アクセスログ
docker logs <container-name> 2>&1 | grep "access_log"

# エラーログ
docker logs <container-name> 2>&1 | grep "error"
```

### よくある問題

1. **502 Bad Gateway**: バックエンドサービスが起動していない、または接続できない
2. **504 Gateway Timeout**: タイムアウト設定が短すぎる（長時間処理の場合）
3. **CORS エラー**: CORS 設定が正しくない、または Origin が許可されていない

## 注意事項

- MCP Server は外部から直接アクセスできません（セキュリティ上の理由）
- 本番環境では、環境変数が正しく設定されていることを確認してください
- タイムアウト設定は、特許処理の長時間実行に対応するため 30 分に設定されています
- レート制限は、DDoS 攻撃や過剰なリクエストから保護するために設定されています

## 関連ドキュメント

- [プロジェクト全体の README](../../README.md)
- [Docker Compose 設定](../../docker-compose.yml)
- [GCP デプロイ設定](../../infra/cloud-build/)
- [Azure デプロイ設定](../../infra/azure-pipelines/)
