# AI Agent

[![CI](https://github.com/crowdchem/ai-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/crowdchem/ai-agent/actions/workflows/ci.yml)
[![CodeQL](https://github.com/crowdchem/ai-agent/actions/workflows/codeql.yml/badge.svg)](https://github.com/crowdchem/ai-agent/actions/workflows/codeql.yml)

## 概要

- AI Agent App

## ディレクトリ構造

```bash
ai-agent % tree -L 1
.
├── README.md
├── ai-agent-server # AI Agent Server
├── docker-compose.yml # Docker Compose File
├── docs
├── frontend # Frontend
├── mcp-server # MCP Server: AI Agentが利用する Tools (Functions) を提供する Server
└── system-server # System Server

6 directories, 2 files
```

## 技術スタック

- Frontend: React, Vite, TypeScript, TailwindCSS, ReactMarkdown
- Backend: FastAPI, Semantic Kernel
- AI: Azure OpenAI API
- データベース: PostgreSQL

## 開発環境の起動

### 初回セットアップ（推奨: Makefile を使用）

**最も簡単な方法** - `make setup` コマンド 1 つで環境構築が完了します:

```bash
# 1. 環境変数セットアップ + Docker 起動
make setup
```

上記のコマンドで以下が自動的に実行されます：

1. 環境変数の対話的セットアップ（各サービスの `.env` ファイル作成）
2. Docker Compose の起動（ビルド含む）
3. DB Migration の自動実行（system-server）

**⚠️ 注意**: 以下の設定が必要です。セットアップ後、各ファイルを編集してください：

**MCP Server** (`mcp-server/.env`):

- `AZURE_OPENAI_ENDPOINT`
- `AZURE_OPENAI_API_KEY`
- `BIGQUERY_PROJECT_ID`
- `GOOGLE_APPLICATION_CREDENTIALS`

### よく使う Makefile コマンド

```bash
# ヘルプを表示（全コマンド一覧）
make help

# Docker 起動
make up              # フォアグラウンドで起動
make up-d            # バックグラウンドで起動

# Docker 停止
make down            # 停止
make restart         # 再起動

# ログ確認
make logs            # 全サービスのログ表示
make logs-follow     # ログのリアルタイム監視
make logs-ai-agent   # AI Agent Server のログ
make logs-system-server  # System Server のログ

# ステータス確認
make status          # コンテナのステータス確認
make urls            # 各サービスの URL 一覧

# データベース操作
make db-psql         # PostgreSQL にアクセス
make db-migrate-status  # Migration ステータス確認

# テスト実行
make test-all        # 全テスト実行
make test-system-server  # System Server のテスト

# クリーンアップ
make clean           # コンテナ削除
make clean-volumes   # コンテナ + ボリューム完全削除
make clean-reset     # 完全削除 → 再起動
```

詳細は `make help` で確認できます。

### 従来の手動セットアップ方法

Makefile を使わない場合は、以下の手順でセットアップできます：

```bash
# 1. ルートディレクトリで依存関係をインストール（Husky のセットアップを含む）
pnpm install

# 2. System Server の依存関係をインストール
cd system-server && pnpm install && cd ..

# 3. Frontend の依存関係をインストール
cd frontend && pnpm install && cd ..

# 4. 環境変数ファイルを作成
# 各サービスの .env.example をコピーして .env を作成
cp frontend/.env.example frontend/.env
cp system-server/.env.example system-server/.env
cp ai-agent-server/.env.example ai-agent-server/.env
cp mcp-server/.env.example mcp-server/.env

# 5. 必要な環境変数を編集（特に Azure OpenAI の設定）

# 6. Docker Compose で起動
docker-compose up --build
```

### Docker Compose による起動（直接実行）

```bash
# 開発環境の起動
docker-compose up --build

# 開発環境のリセット (ボリュームも削除) & 再起動
docker-compose down -v && docker-compose up --build

# Frontendだけリセット & 再起動
docker-compose down frontend -v && docker-compose up --build frontend
```

## Git フック（Husky）

このプロジェクトでは Husky を使用して、以下の Git フックを設定しています：

### commit-msg

コミットメッセージが Conventional Commits（日本語形式）に従っているかチェックします。

**使用可能なプレフィックス**:

- `add:` - 新機能追加
- `fix:` - バグ修正
- `update:` - 既存機能の更新
- `docs:` - ドキュメント更新
- `style:` - コードスタイル変更
- `refactor:` - リファクタリング
- `test:` - テスト追加/修正
- `chore:` - ビルド/ツール関連
- `perf:` - パフォーマンス改善
- `ci:` - CI/CD 関連
- `revert:` - コミットの取り消し

**例**:

```bash
git commit -m "add: ユーザー認証機能を追加"
git commit -m "fix: ログイン時のバリデーションエラーを修正"
```

### pre-commit

変更されたファイルのみを対象に Lint チェックを実行します（lint-staged）。

- **Frontend**: ESLint でチェック
- **System Server**: ESLint でチェック
- **AI Agent Server**: ruff + black でチェック
- **MCP Server**: ruff + black でチェック

### pre-push

プッシュ前に Frontend と System Server のビルドが成功することを確認します。

**注意**: ビルドに時間がかかる場合があります。

## 特許データベースのセットアップ

特許 Seed データ（`/mcp-server/seeds/patents/patent_seed_data.json`）を`patent-db`に投入する方法

### 前提条件

- 全サービスが起動していること（`docker-compose up --build`）
- `patent-db`サービスが稼働していること

### 手順

#### 1. マイグレーション実行（初回のみ）

```bash
cd mcp-server/scripts/seed
make migrate DB_URL='postgresql://postgres:postgres@patent-db:5432/patent-db'
```

#### 2. シードデータのインポート

```bash
make import DB_URL='postgresql://postgres:postgres@patent-db:5432/patent-db' INPUT='seeds/patents/patent_seed_data.json'
```

#### 3. データの確認（オプション）

```bash
# patent-dbコンテナに接続
docker-compose exec patent-db psql -U postgres -d patent-db

# 特許データ件数を確認
patent-db=# SELECT COUNT(*) FROM patents;

# 終了
patent-db=# \q
```

### オプション

- **上書きインポート**: 既存データを削除してインポート

```bash
make import DB_URL='postgresql://postgres:postgres@patent-db:5432/patent-db' INPUT='seeds/patents/patent_seed_data.json' OVERWRITE=true
```

- **ドライラン**: 実際にインポートせずに確認のみ

```bash
make import DB_URL='postgresql://postgres:postgres@patent-db:5432/patent-db' INPUT='seeds/patents/patent_seed_data.json' DRY_RUN=true
```

### 補足

- 詳細なコマンドオプションは `/mcp-server/scripts/seed/README.md` を参照
- シードデータには 273 件の特許データが含まれています
- インポート時はトランザクションで実行され、エラー時は自動的にロールバックされます

## 参考・引用

1. [AI エージェントフレームワーク Semantic Kernel 超入門!!](https://zenn.dev/microsoft/articles/5da423a6846fe5)

2. [DeepResearch の実装](https://github.com/microsoft/DeepResearch)
