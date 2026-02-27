# MCP Server

## 概要

Model Context Protocol (MCP) を通じて、AI/LLM に各種ツールを提供するサーバーです。

Clean Architecture を採用し、保守性と拡張性を重視した設計になっています。

## アーキテクチャ

```bash
app/
├── api/
│   ├── presentation/          # プレゼンテーション層
│   │   ├── request/          # リクエストモデル
│   │   └── response/         # レスポンスモデル
│   ├── application/          # アプリケーション層
│   │   ├── usecases/         # ユースケース
│   │   ├── repositories/     # リポジトリプロトコル
│   │   └── presenters/       # プレゼンター
│   ├── domain/              # ドメイン層
│   │   ├── entities/        # エンティティ
│   │   └── services/        # ドメインサービス
│   ├── infra/               # インフラストラクチャ層
│   │   ├── repositories/    # リポジトリ実装
│   │   └── adapters/        # 外部サービスアダプター
│   ├── di/                  # 依存性注入
│   └── api_v1/              # APIルーター
│       └── mcp/             # MCPツール専用
├── core/                    # コア機能（設定、認証等）
├── middlewares/             # ミドルウェア（IP制限等）
└── models/                  # データベースモデル（基盤のみ）
```

### SOLID 原則の適用

- **Single Responsibility Principle**: 1 ファイル 1 クラス、1 アクション 1 ユースケース 1 リポジトリ
- **Interface Segregation Principle**: 機能別リポジトリプロトコル分割
- **Dependency Inversion Principle**: ドメイン層がプレゼンテーション層に依存しない設計

## 技術スタック

- **FastAPI**: Web フレームワーク
- **FastAPI-MCP**: MCP プロトコル対応
- **Pydantic**: データ検証・設定管理
- **Redis**: キャッシュ（特許データ、分析結果）
- **Azure AI Search**: 特許検索・ベクトル検索
- **Azure OpenAI**: AI 処理（GPT-4o、Embedding）
- **Azure Blob Storage**: 特許 XML・画像ファイル保存
- **Docker**: コンテナ化
- **Python 3.11**: プログラミング言語
- **httpx**: 非同期 HTTP クライアント
- **Uvicorn**: ASGI サーバー（グレースフルシャットダウン対応）

## 機能

### 主要機能

#### 特許分析機能

- **一致可能性分析**: 開発製品と既存特許の一致可能性を評価
- **新規性評価**: 仮請求項の新規性を定量的に評価
- **ホワイトスペース探索**: ベクトル検索で類似特許を高速探索
- **構成要件ごとの詳細評価**: 請求項を構成要件に分解して個別評価
- **2 段階 AI 呼び出し**: 請求項レベル分析 → 構成要件詳細評価
- **並列処理**: 複数請求項の構成要件評価を同時実行

#### 認証システム

- **IP 制限**: CIDR 表記対応の IP 制限ミドルウェア（プライマリ認証）
- **JWT 検証**: RS256 公開鍵検証（拡張対応、検証のみ）
- **認証方式切替**: 環境変数で `ip`/`jwt`/`api_key`/`none` を選択可能

#### 運用機能

- **グレースフルシャットダウン**: 進行中のリクエストを完了させてから停止
- **ヘルスチェック**: `/health` エンドポイントでサーバー状態を監視
- **構造化ログ**: レベル別のログ出力（ヘルスチェックは除外）
- **Redis キャッシュ**: 特許データと分析結果をキャッシュ（TTL: 24 時間）

### MCP ツール

#### 特許分析ツール

- **patent_clearance**: 特許クリアランス分析（一致可能性評価）

  - 開発製品が既存特許を侵害していないかを詳細に分析
  - 構成要件ごとの一致度評価（`claim_item_details`）
  - 一致可能性（0-100）と対比表を生成

- **whitespace_clearance**: 特許ホワイトスペース/クリアランス分析（新規性評価）

  - 仮請求項と既存特許の新規性を評価
  - 構成要件ごとの類似度評価
  - ホワイトスペース領域と競合リスクを可視化

- **whitespace_search**: 特許ホワイトスペース探索

  - 仮請求項に類似する特許をベクトル検索
  - Azure AI Search を使用した高速検索
  - 再ランキング機能（オプション）

- **patent_claim_create**: 特許請求項作成
  - 参考特許と発明説明から新しい請求項を生成
  - 差別化された請求項の自動作成

詳細は [`docs/mcp-server/tools/`](../docs/mcp-server/tools/) を参照してください。

## セットアップ

### 前提条件

- Docker & Docker Compose
- Git

### セットアップ方法

MCP Server には 2 つの起動方法があります：

#### 方法 1: 統合モード（推奨）- AI Agent アプリケーション全体と統合

```bash
# プロジェクトルートディレクトリで実行
cd /path/to/company-ai-agent

# 全サービス起動（db, ai-agent-server, system-server, frontend, mcp-server, mcp-redis）
docker-compose up --build

# ブラウザでアクセス
open http://localhost:8030/
```

この方法では、MCP Server は AI Agent Server から `http://mcp-server:8000` で呼び出されます。

#### 方法 2: スタンドアロンモード - MCP Server のみ起動

```bash
# mcp-server ディレクトリで実行
cd mcp-server

# 全サービス起動（app + redis のみ）
make env-up-all

# ブラウザでアクセス
open http://localhost:8030/
```

→ 自動的に Swagger UI（API 仕様書）にリダイレクトされます

### 詳細な起動手順

#### 1. 環境変数設定（オプション）

```bash
cp .env.example .env
# 必要に応じて .env を編集
```

#### 2. RSA 鍵ペア生成（JWT 検証用、オプション）

```bash
cd scripts/setup
make generate-keys
cd ../..
```

#### 3. サービス起動

```bash
# 初回起動（全サービス: app + redis）
make env-up-all

# アプリのみ起動（redis等が既に起動している場合）
make env-up-app-d

# フォアグラウンドで起動（ログ表示）
make env-up-app
```

#### 4. 動作確認

```bash
# ログ確認
make app-logs

# ヘルスチェック
curl -s http://localhost:8030/health | jq

# サーバー情報
curl -s http://localhost:8030/info | jq
```

## 開発

### Docker イメージの直接ビルド

スタンドアロンで Docker イメージをビルドする場合は、以下の手順で実行してください：

```bash
# mcp-server ディレクトリに移動
cd mcp-server

# 本番用 Docker イメージをビルド（ビルドコンテキストは mcp-server ルート）
docker build -t company-ai-agent-mcp-server:1.0 .

# 開発用 Docker イメージをビルド（オプション）
docker build -f docker/app/Dockerfile.dev -t company-ai-agent-mcp-server:1.0-dev .
```

**重要**: `mcp-server` ルートディレクトリから実行してください。`mcp-server/docker/app` ディレクトリから実行するとビルドエラーが発生します。

### よく使うコマンド

```bash
# 全サービス起動（初回）
make env-up-all

# アプリのみ起動（redis等が既に起動している場合）
make env-up-app-d

# 全サービス停止
make env-down

# 全サービス再起動
make env-reload-all

# アプリのみ再起動
make env-reload-app-d

# ログ確認
make app-logs

# コンテナシェル
make exec-bash

# テストクライアント起動
make env-up-test-client

# テストクライアントシェル
make exec-bash-test-client

# テストクライアント停止
make env-down-test-client

# 全ターゲット表示
make help
```

### コード品質

```bash
# リンターチェック
make check-format

# コードフォーマット
make run-format

# コードフォーマット（unsafe fix）
make run-format-unsafe-fix
```

### テスト

#### ユニットテスト

```bash
# 全テスト実行（コンテナ内）
docker compose exec app bash -c "source activate fastapi-mcp && source .venv/bin/activate && pytest -s --cov=app --cov-report=term-missing"

# ローカルでテスト実行
make pkg-install-local  # 初回のみ
pytest -s --cov=app --cov-report=term-missing
```

#### MCP クライアントテスト

```bash
# テストクライアントコンテナを起動
make env-up-test-client

# HTTPクライアントでテスト
cd scripts/mcp_client/http
make help           # 利用可能なコマンド一覧
make test           # 全テスト実行
make tools-list     # ツール一覧取得
make tool-calculate # calculateツール実行

# SSEクライアントでテスト
cd scripts/mcp_client/sse
make help           # 利用可能なコマンド一覧
make test           # 全テスト実行
make tools-list     # ツール一覧取得

# テストクライアントシェルに接続
make exec-bash-test-client

# テストクライアント停止
make env-down-test-client
```

### その他

```bash
# ローカルに依存パッケージをインストール（IDE用）
make pkg-install-local

# サービス停止 + ボリューム削除
make env-down-v
```

### エンドポイント一覧

| エンドポイント                   | 説明                                |
| -------------------------------- | ----------------------------------- |
| `http://localhost:8030/`         | ルート（Swagger UI にリダイレクト） |
| `http://localhost:8030/docs`     | Swagger UI（API 仕様書）            |
| `http://localhost:8030/health`   | ヘルスチェック                      |
| `http://localhost:8030/info`     | サーバー情報                        |
| `http://localhost:8030/mcp`      | MCP SSE エンドポイント              |
| `http://localhost:8030/mcp-http` | MCP HTTP エンドポイント             |

## 環境変数

### 必須設定

```env
# サーバー設定
MCP_SERVER_NAME=MCP-Server
MCP_HOST=0.0.0.0
MCP_PORT=8000
APP_ENV=development

# 認証設定（IP制限）
AUTH_METHOD=ip  # ip/jwt/api_key/none
ALLOWED_IPS=127.0.0.1,192.168.0.0/16,10.0.0.0/8
TRUST_PROXY_HEADERS=false

# データベース（特許データ管理）
DATABASE_URL=postgresql://postgres:postgres@patent-db:5432/patent-db

# Redis（キャッシュ）
REDIS_URL=redis://mcp-redis:6379/0

# Azure OpenAI
AZURE_OPENAI_API_KEY=your-api-key
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_DEPLOYMENT_NAME=gpt-4o
AZURE_OPENAI_EMBEDDING_DEPLOYMENT_NAME=text-embedding-3-large
AZURE_OPENAI_API_VERSION=2024-05-01-preview

# Azure AI Search
AZURE_SEARCH_ENDPOINT=https://your-search-service.search.windows.net
AZURE_SEARCH_API_KEY=your-search-api-key
AZURE_SEARCH_INDEX_NAME=patent-search-index

# Azure Blob Storage
AZURE_STORAGE_CONNECTION_STRING=your-connection-string
AZURE_STORAGE_CONTAINER_NAME=dataset
```

### オプション設定

```env
# JWT検証（拡張対応）
JWT_ALGORITHM=RS256
JWT_PUBLIC_KEY_PATH=keys/jwt_public.pem

# CORS（通常は不要）
ENABLE_CORS=false
CORS_ORIGINS=

# ログレベル
LOG_LEVEL=INFO
```

### 認証方式

- **`AUTH_METHOD=ip`**: IP 制限（推奨、内部利用）
- **`AUTH_METHOD=jwt`**: JWT 検証（拡張対応、現在は未使用）
- **`AUTH_METHOD=none`**: 認証なし（開発環境のみ）

詳細は [`docs/ip_restriction.md`](docs/ip_restriction.md) および [`docs/jwt_rs256_migration.md`](docs/jwt_rs256_migration.md) を参照してください。
