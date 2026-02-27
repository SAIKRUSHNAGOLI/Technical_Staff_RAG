# AI Agent Server

## 概要

AI Agent Application の AI エージェント実行環境を提供するサーバーです。Semantic Kernel と Azure OpenAI を使用した AI Agent の実行、MCP Server との連携、BigQuery データ検索などを担当します。

**アーキテクチャの役割**:

- AI Agent の実行とオーケストレーション
- Azure OpenAI / Azure AI Agent Service との通信
- MCP Server（Model Context Protocol）を使った外部ツール連携
- BigQuery からの特許データ検索
- System Server への処理結果コールバック

**データアクセス**: データベースアクセスは System Server が担当し、AI Agent Server は AI 処理に専念します。

## 技術スタック

- **Framework**: FastAPI 0.104+（Python Web フレームワーク）
- **AI Framework**: Semantic Kernel 1.34.0
- **AI Service**:
  - Azure OpenAI API（ChatCompletion）
  - Azure AI Agent Service（Research Agent）
- **Model Context Protocol**: MCP Server 連携（13+ ツール）
- **Data**: Google BigQuery 3.38+（特許データ検索）
- **Validation**: Pydantic 2.5+（スキーマ定義）
- **Server**: Uvicorn（ASGI サーバー）
- **Testing**: pytest 7.4+, pytest-asyncio
- **Code Quality**: black, isort, flake8, mypy
- **Language**: Python 3.11+
- **Package Manager**: uv（高速 Python パッケージマネージャー）

## プロジェクト構造

```bash
ai-agent-server/
├── ai_agents/         # AI Agent 実装
│   ├── basic_agent.py # 基本チャット Agent
│   └── deep_research/ # Deep Research Agent（hearing, research, quality）
├── api/               # FastAPI エンドポイント
│   └── routes/        # API ルート定義
│       ├── chat_ai.py           # チャット AI API
│       ├── deep_research.py     # Deep Research API
│       ├── patent_search.py     # 特許検索 API
│       ├── patent_word_search.py # 特許ワード検索 API
│       ├── patent_structure_table.py # 特許構成表 API
│       └── patent_clearance.py  # 特許クリアランス API
├── app_types/         # アプリケーション型定義
├── core/              # コア機能
│   ├── config.py      # 設定管理（環境変数）
│   └── kernel.py      # Semantic Kernel 初期化
├── main.py            # FastAPI エントリーポイント
├── plugins/           # Semantic Kernel プラグイン
├── prompts/           # System Prompt 定義
│   ├── chat_ai/       # チャット AI プロンプト
│   ├── deep_research/ # Deep Research プロンプト
│   ├── patent_search/ # 特許検索プロンプト
│   └── patent_word_search/ # 特許ワード検索プロンプト
├── scheme/            # Pydantic スキーマ定義
│   ├── req/           # リクエストスキーマ
│   └── res/           # レスポンススキーマ
├── scripts/           # ユーティリティスクリプト
│   ├── big_query_search.py # BigQuery 検索スクリプト
│   └── README.md
├── services/          # ビジネスロジック
│   ├── chat_ai_service.py       # チャット AI サービス
│   ├── deep_research_service.py # Deep Research サービス
│   ├── patent_search_service.py # 特許検索サービス
│   ├── patent_word_search_service.py # 特許ワード検索サービス
│   ├── patent_structure_table_service.py # 特許構成表サービス
│   └── patent_clearance_service.py # 特許クリアランスサービス
├── tests/             # テストファイル
│   ├── deep_research/ # Deep Research テスト
│   ├── prompts/       # プロンプトテスト
│   └── services/      # サービステスト
├── pyproject.toml     # Python プロジェクト設定（uv）
├── pytest.ini         # pytest 設定
└── uv.lock            # uv ロックファイル
```

## 主要機能

### 1. Deep Research Agent

化学市場の Deep Research 調査を行う AI Agent:

- **Hearing Agent**: ユーザーの要件をヒアリング
- **Research Agent**: Azure AI Agent Service を使用した Web 検索・分析（3 ラウンド）
- **Quality Agent**: 品質評価と改善提案
- **Instruction Agent**: 最終レポート生成

**特徴**: Azure AI Agent Service 利用不可時は自動的に ChatCompletion にフォールバック

### 2. Patent Search Agent

J-PlatPat、Google Patents、PatentSQUARE の検索式を生成:

- ヒアリング対話で発明内容を収集
- 各プラットフォーム向けの最適化された検索式を生成

### 3. Patent Word Search

BigQuery から特許データをワード検索:

- カラム別キーワード直接入力（1 キーワード 1 Input 方式）
- AND/OR マッチモード対応
- 検索対象: material_text, example_name, title, claim_text, usage_text

### 4. Patent Structure Table

特許 PDF から構成表（請求項リスト）を作成:

- MCP Server の `claim_extract()` ツールを使用
- 特許番号、タイトル、請求項を構造化データとして抽出

### 5. Patent Clearance

特許クリアランス（対比表チェック）:

- MCP Server の `clearance()` ツールを使用
- 発明製品と既存特許の一致可能性分析
- 一致可能性（0-100）算出

### 6. MCP Server 連携

Model Context Protocol（MCP）を使った外部ツール連携:

- **システムツール**: 計算、サーバー情報取得
- **外部 API ツール**: HTTP リクエスト、REST API 呼び出し、Webhook
- **テキスト処理ツール**: 検索、置換、分析
- **データ処理ツール**: JSON/CSV/XML/YAML 変換、検証、集計
- **特許関連ツール**: クレーム抽出、クレーム作成、クリアランス分析

## 環境構築

### 前提条件

- Python 3.11 以上
- uv（Python パッケージマネージャー）
- Azure OpenAI アカウント
- Azure AI Agent Service アカウント（オプション、Deep Research 用）
- Google Cloud アカウント（BigQuery 使用時）

### セットアップ手順

1. **uv のインストール**（未インストールの場合）

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

2. **依存関係のインストール**

```bash
cd ai-agent-server
uv sync --dev
```

3. **環境変数の設定**

プロジェクトルートに `.env` ファイルを作成し、以下の環境変数を設定してください:

```bash
# Azure OpenAI Configuration（必須）
AZURE_OPENAI_DEPLOYMENT_NAME=company-test-key
AZURE_OPENAI_MODEL_DEPLOYMENT_NAME=gpt-4
AZURE_OPENAI_API_KEY=your-azure-openai-api-key-here
AZURE_OPENAI_ENDPOINT=https://company-test-key.openai.azure.com/

# Azure 認証設定（Deep Research 用、以下のいずれかを設定）

# 方法1: API Key 認証（推奨） - Azure AI Foundry Portal から取得
AZURE_AI_AGENT_KEY=your-azure-ai-agent-key-here

# 方法2: Service Principal 認証（Azure Portal で App Registration を作成）
# AZURE_TENANT_ID=your-tenant-id-here
# AZURE_CLIENT_ID=your-client-id-here
# AZURE_CLIENT_SECRET=your-client-secret-here

# System Server URL（重要: コールバック用）
# Local: http://localhost:3755
# Cloud Run: https://your-system-server-service-url.a.run.app
SYSTEM_SERVER_URL=http://localhost:3755

# MCP Server URL（必須）
MCP_SERVER_URL=http://localhost:8030

# BigQuery Configuration（Patent Word Search 用、オプション）
BIGQUERY_PROJECT_ID=main-design-387806
BIGQUERY_DATASET=usage_analysis
BIGQUERY_TABLE=bi_data_ver3
BIGQUERY_CREDENTIALS_PATH=./credentials/bigquery-credentials.json

# FastAPI Configuration（オプション）
API_HOST=0.0.0.0
API_PORT=8222
DEBUG=true
LOG_LEVEL=INFO
```

**重要な設定項目**:

- **SYSTEM_SERVER_URL**: AI Agent Server から System Server へのコールバック用 URL。本番環境では Cloud Run の URL を設定してください。
- **MCP_SERVER_URL**: MCP Server の URL。Patent Structure Table と Patent Clearance で必要です。
- **BIGQUERY_CREDENTIALS_PATH**: BigQuery 認証情報の JSON ファイルパス。Patent Word Search で必要です。

**Docker 開発環境用**: Docker Compose 使用時は `.env.dev` ファイルを作成し、上記の環境変数を設定してください。

### Azure 認証設定について

Azure AI Agent Service の認証方法は以下の 2 つから選択できます：

#### 方法 1: API Key 認証（推奨）

1. [Azure AI Foundry Portal](https://ai.azure.com/) にアクセス
2. プロジェクトを選択
3. Settings → Connections → API Keys から API Key を取得
4. `.env`ファイルに`AZURE_AI_AGENT_KEY`を設定

#### 方法 2: Service Principal 認証

1. [Azure Portal](https://portal.azure.com/) にアクセス
2. Azure Active Directory → App registrations → New registration
3. アプリを登録し、Client ID、Tenant ID を取得
4. Certificates & secrets → New client secret で Client Secret を作成
5. Azure AI Foundry リソースに Service Principal のアクセス権限を付与
6. `.env`ファイルに`AZURE_TENANT_ID`、`AZURE_CLIENT_ID`、`AZURE_CLIENT_SECRET`を設定

**ローカル環境での起動:**

```bash
uv run dev
```

または

```bash
uv run uvicorn main:app --host 0.0.0.0 --port 8222 --reload
```

**Docker Compose での起動:**

```bash
# プロジェクトルートで実行
docker-compose up ai-agent-server
```

または全サービスを起動：

```bash
docker-compose up
```

### API エンドポイント

サーバー起動後、以下のエンドポイントが利用可能です：

- **API ドキュメント**: http://localhost:8222/docs
- **ReDoc**: http://localhost:8222/redoc
- **ヘルスチェック**: http://localhost:8222/health
- **チャットエージェント**: http://localhost:8222/api/chat
- **チャット履歴**: http://localhost:8222/api/chat/history
- **チャット履歴リセット**: http://localhost:8222/api/chat/reset
- **リサーチ API**: http://localhost:8222/api/research

#### チャットエージェント API の使用例

```bash
# チャットメッセージを送信
curl -X POST "http://localhost:8222/api/chat" \
  -H "Content-Type: application/json" \
  -d '{"message": "こんにちは"}'

# チャット履歴を取得
curl -X GET "http://localhost:8222/api/chat/history"

# チャット履歴をリセット
curl -X POST "http://localhost:8222/api/chat/reset"
```

### プロジェクト構造

```bash
backend/
├── __init__.py
├── main.py              # FastAPIメインアプリケーション
├── ai-agents/           # AIエージェント
│   ├── basic_agent.py   # Semantic Kernelベースのチャットエージェント
│   └── README.md
├── plugins/             # Semantic Kernelプラグイン
│   ├── lights_plugin.py # サンプル照明制御プラグイン
│   └── README.md
├── api/
│   └── routes/         # APIルート
├── core/
│   ├── __init__.py
│   └── config.py       # アプリケーション設定
├── models/             # データモデル
└── services/           # ビジネスロジック
```

## 開発コマンド

### サーバー起動

```bash
# 開発サーバー起動（ホットリロード有効）
uv run uvicorn main:app --host 0.0.0.0 --port 8222 --reload

# 本番サーバー起動
uv run uvicorn main:app --host 0.0.0.0 --port 8222
```

### 依存関係管理

```bash
# 全依存関係のインストール
uv sync --dev

# 依存関係の追加
uv add <package-name>

# 開発用依存関係の追加
uv add --dev <package-name>

# 依存関係の更新
uv sync --upgrade
```

### テスト

```bash
# 全テスト実行
uv run pytest

# カバレッジ付きテスト実行
uv run pytest -s --cov=. --cov-report=term-missing

# 特定のテストファイルを実行
uv run pytest tests/test_specific.py

# パターンマッチでテスト実行
uv run pytest -k "test_name"

# 並列テスト実行
uv run pytest -n auto
```

### コード品質

```bash
# コードフォーマット（black）
uv run black .

# インポート整理（isort）
uv run isort .

# 型チェック（mypy）
uv run mypy .

# リンター（flake8）
uv run flake8 .

# 全チェックを一括実行
uv run black . && uv run isort . && uv run mypy . && uv run flake8 .
```

## Docker での起動

プロジェクトルートで Docker Compose を使用:

```bash
# 全サービスを起動
docker-compose up --build

# AI Agent Server のみ起動
docker-compose up ai-agent-server

# ログを確認
docker-compose logs -f ai-agent-server
```

## API エンドポイント

サーバー起動後、以下のエンドポイントが利用可能です:

- **API ドキュメント（Swagger UI）**: http://localhost:8222/docs
- **ReDoc**: http://localhost:8222/redoc
- **ヘルスチェック**: http://localhost:8222/health

### 主要エンドポイント

- **Chat AI**: `POST /api/chat-ai`
- **Deep Research**:
  - `POST /api/deep-research/execute` - Deep Research 実行
  - `POST /api/deep-research/hearing-dialogue` - ヒアリング対話
  - `GET /api/deep-research/research-agent-status` - Research Agent 状態確認
  - `POST /api/deep-research/research-agent-connection-test` - Research Agent 接続テスト
- **Patent Search**: `POST /api/patent-search`
- **Patent Word Search**: `POST /api/patent-word-search/search`
- **Patent Structure Table**: `POST /api/patent-structure-table/extract`
- **Patent Clearance**: `POST /api/patent-clearance/analyze`
- **Test**: `GET /api/test/*` - 各種テストエンドポイント

## トラブルシューティング

### Azure OpenAI 接続エラー

環境変数が正しく設定されているか確認:

```bash
# .env ファイルの確認
cat .env | grep AZURE_OPENAI
```

### MCP Server 接続エラー

MCP Server が起動しているか確認:

```bash
curl http://localhost:8030/health
```

### BigQuery 接続エラー

認証情報ファイルが存在するか確認:

```bash
ls -la credentials/bigquery-credentials.json
```

### ポート競合

ポート 8222 が使用されている場合は、`.env` で `API_PORT` を変更:

```bash
API_PORT=8223
```

### Python バージョンエラー

Python 3.11 以上がインストールされているか確認:

```bash
python --version
# または
python3 --version
```

### uv コマンドが見つからない

uv を再インストール:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
source ~/.bashrc  # または ~/.zshrc
```

## BigQuery 設定（Patent Word Search 用）

1. Google Cloud Console で BigQuery API を有効化
2. サービスアカウントを作成し、BigQuery データ閲覧者権限を付与
3. サービスアカウントキー（JSON）をダウンロード
4. `credentials/bigquery-credentials.json` として保存
5. `.env` で `BIGQUERY_CREDENTIALS_PATH` を設定

## Azure AI Agent Service 設定（Deep Research 用）

### 方法 1: API Key 認証（推奨）

1. [Azure AI Foundry Portal](https://ai.azure.com/) にアクセス
2. プロジェクトを選択
3. Settings → Connections → API Keys から API Key を取得
4. `.env` ファイルに `AZURE_AI_AGENT_KEY` を設定

### 方法 2: Service Principal 認証

1. [Azure Portal](https://portal.azure.com/) にアクセス
2. Azure Active Directory → App registrations → New registration
3. アプリを登録し、Client ID、Tenant ID を取得
4. Certificates & secrets → New client secret で Client Secret を作成
5. Azure AI Foundry リソースに Service Principal のアクセス権限を付与
6. `.env` ファイルに `AZURE_TENANT_ID`、`AZURE_CLIENT_ID`、`AZURE_CLIENT_SECRET` を設定

## 関連ドキュメント

- [プロジェクト全体の README](../README.md)
- [Frontend README](../frontend/README.md)
- [System Server README](../system-server/README.md)
- [MCP Server README](../mcp-server/README.md)
- [CLAUDE.md](../CLAUDE.md) - 開発ガイドライン
- [Deep Research 実装詳細](../docs/dev/ai-agent-server/deep-research-implementation.md)
- [特許ワード検索仕様](../docs/spec-driven-dev/patent/patent-word-search.md)
- [特許構成表仕様](../docs/spec-driven-dev/patent/patent-structure-table.md)
- [特許クリアランス仕様](../docs/spec-driven-dev/patent/patent-clearance.md)
