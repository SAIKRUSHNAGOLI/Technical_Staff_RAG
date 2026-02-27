# System Server

## 概要

Acompany ODC AI Agent Application のシステム管理サーバーです。Hono フレームワークを使用した高速な Node.js バックエンドで、認証、データベース管理、AI Agent との連携を担当します。

## 技術スタック

- **Framework**: Hono 4.7（高速 Web フレームワーク）
- **Database**: PostgreSQL + Prisma ORM 6.5
- **Validation**: Zod + OpenAPI 統合
- **Authentication**: JWT (Jose), Google OAuth, Basic Auth
- **Testing**: Vitest 3.1（カバレッジ閾値: 80%）
- **Runtime**: Node.js 20 以上
- **Language**: TypeScript 5.8
- **API Documentation**: Swagger UI (@hono/swagger-ui)

## プロジェクト構造

```bash
system-server/src/
├── apis/              # API ルート・エンドポイントの定義
│   ├── auth.ts        # 認証 API（Google OAuth）
│   ├── basicAuth.ts   # Basic 認証 API
│   ├── deepResearch.ts# Deep Research API
│   ├── message.ts     # メッセージ送信 API（統合 API）
│   ├── patentClearance.ts   # 特許クリアランス API
│   ├── patentSearch.ts      # 特許検索 API
│   ├── patentStructureTable.ts # 特許構成表 API
│   ├── patentWordSearch.ts  # 特許ワード検索 API
│   ├── thread.ts      # Thread 管理 API
│   └── user.ts        # ユーザー管理 API
├── index.ts           # エントリーポイント
├── libs/              # 共通ライブラリやユーティリティ関数
├── logics/            # ビジネスロジックの実装
├── middlewares/       # Hono ミドルウェア（認証など）
├── open-api/          # OpenAPI 仕様で API の Req/Res スキーマを定義
├── services/          # データアクセスや外部サービスとの連携
│   ├── agentDispatcher.ts # AI Agent ディスパッチャー（統合 API）
│   ├── chatAi.ts      # Chat AI サービス
│   ├── deepResearch.ts# Deep Research サービス
│   ├── patentClearance.ts   # 特許クリアランスサービス
│   ├── patentSearch.ts      # 特許検索サービス
│   ├── patentStructureTable.ts # 特許構成表サービス
│   └── patentWordSearch.ts  # 特許ワード検索サービス
├── tests/             # テストファイル
│   ├── unit/          # 単体テスト
│   └── integration/   # 統合テスト
├── types/             # TypeScript 型定義
│   ├── entity/        # エンティティ型（DB モデル）
│   ├── enum/          # 列挙型
│   ├── req/           # リクエスト型
│   ├── res/           # レスポンス型
│   └── service/       # サービス層の型
├── utils/             # ユーティリティ関数
├── validations/       # リクエストのバリデーション（Zod スキーマ）
└── vendors/           # 外部ライブラリの拡張や統合
    └── prisma/        # Prisma スキーマと設定
```

## 主要機能

### 1. 統合 API Pattern (AgentDispatcher)

すべての AI Agent 処理を統一するため、AgentDispatcher パターンを採用しています。

**エンドポイント**: `POST /threads/:threadId/messages`

**パラメータ**:

- `content`: ユーザーメッセージ
- `agentType`: AI Agent タイプ（6 種類）
- `agentOptions`: Agent 固有のオプション

**メリット**:

- Thread 内で複数の AI Agent を切り替え可能
- 一貫したインターフェース
- 旧エンドポイントの重複を排除

**実装**: `src/services/agentDispatcher.ts`

### 2. AI Agent Types（6 種類）

- **CHAT_AI**: 通常のチャット AI
- **DEEP_RESEARCH**: 化学市場の Deep Research 調査
- **PATENT_SEARCH**: 特許検索式作成（J-PlatPat、Google Patents 等）
- **PATENT_WORD_SEARCH**: 特許ワード検索（BigQuery から検索）
- **PATENT_STRUCTURE_TABLE**: 特許の構成表作成（PDF から請求項抽出）
- **PATENT_CLEARANCE**: 特許クリアランス（発明製品と既存特許の一致可能性分析）

### 3. バリデーションスキーマ（Zod）

**重要**: Frontend と System Server 間の通信では、必ずバリデーションスキーマを定義してください。

新しい AI Agent や機能を追加する際は、以下のファイルを**必ず**更新してください:

1. **Zod スキーマ定義**: `src/validations/message.ts`
   - `sendMessageWithAgentSchema` の `agentOptions` に新しいフィールドを追加
2. **TypeScript 型定義**: `src/types/req/message/SendMessageWithAgentReq.ts`
   - `AgentOptions` インターフェースに新しいフィールドを追加
3. **AIAgentType enum**: `src/types/enum/AIAgentType.ts`
   - 新しい Agent タイプを enum に追加

### 4. リアルタイム進行状況（SSE）

Deep Research などの長時間処理では、Server-Sent Events (SSE) を使用してリアルタイムで進行状況を配信します。

- **エンドポイント**: `GET /deep-research/:threadId/progress/stream`
- **受信先**: `POST /deep-research/:threadId/progress`（AI Agent Server からのコールバック）

## 環境構築 (Dev 環境)

### 前提条件

- Node.js 20 以上
- pnpm（パッケージマネージャー）
- PostgreSQL（Docker Compose で起動）

### セットアップ手順

```bash
cd system-server

# 依存関係のインストール
pnpm install

# 開発サーバーの起動
pnpm dev
```

サーバーが起動したら、以下にアクセス:

```bash
# ヘルスチェック
open http://localhost:3755

# Swagger UI（API ドキュメント）
open http://localhost:3755/ui

# OpenAPI 仕様（JSON）
curl http://localhost:3755/doc
```

### 環境変数

```bash
# .env.dev ファイルを作成
cp .env.example .env.dev

# .env ファイルを作成（Prisma 用）
cp .env.example .env
```

`.env.dev` ファイルに以下を設定:

```bash
# Database
DATABASE_URL="postgresql://postgres:postgres@localhost:8755/testdb"

# JWT Secrets
JWT_SECRET="your-jwt-secret-here"
REFRESH_TOKEN_SECRET="your-refresh-token-secret-here"

# Google OAuth
GOOGLE_CLIENT_ID="your-google-client-id"
GOOGLE_CLIENT_SECRET="your-google-client-secret"

# AI Agent Server
AI_AGENT_SERVER_URL="http://localhost:8222"

# Frontend（CORS 設定用）
FRONTEND_URL="http://localhost:3333"
```

## 開発コマンド

```bash
# 開発サーバー起動（ホットリロード有効）
pnpm dev

# プロダクションビルド
pnpm build

# 本番サーバー起動
pnpm start

# ライブラリの追加
pnpm add <package-name>

# 開発用ライブラリの追加
pnpm add -D <package-name>
```

## テスト

Vitest を使用したテストスイート（カバレッジ閾値: 80%）

```bash
# 全テスト実行
pnpm test

# 単体テストのみ実行
pnpm test:unit

# 統合テストのみ実行
pnpm test:integration

# ウォッチモード（開発中）
pnpm test:watch

# カバレッジレポート生成
pnpm test:coverage

# 特定のテストファイルを実行
pnpm test -- src/tests/unit/specific.test.ts

# パターンマッチでテスト実行
pnpm test -- --grep "test pattern"
```

**テストファイル配置**:

- 単体テスト: `src/tests/unit/`
- 統合テスト: `src/tests/integration/`
- セットアップ: `src/tests/setup.ts`

## データベースの起動 (Dev 環境)

```bash
docker compose up --build

# DBは、8788ポートで起動される。
```

## Prisma Migration (Dev 環境)

```bash
cd system-server

# マイグレーションの実行
npx prisma migrate dev --name init
```

Server 側の Prisma Client を生成する。

```bash
npx prisma generate
```

```bash
# データベースマイグレーションの作成
npx prisma migrate dev --name <migration-name>

# データベースリセット（開発環境のみ）
npx prisma migrate reset

# Prisma Studioの起動（データベースのGUI管理ツール）
npx prisma studio

# マイグレーションの状態確認
npx prisma migrate status

# DBスキーマの変更差分を確認する
npx prisma migrate diff
```

## ターミナルから DB に接続する方法

```bash
# PostgreSQL に入る
docker exec -it patent_clearance-db-1 psql -U postgres -d testdb

# データベース一覧の表示・確認
\l

# データベースの選択・切り替え
\c DB_NAME

#  テーブル一覧表示
\dt
# テーブル構造確認
\d TABLE_NAME
# 終了
\q
```

## Docker での起動

プロジェクトルートで Docker Compose を使用:

```bash
# 全サービスを起動
docker-compose up --build

# System Server のみ起動
docker-compose up system-server

# ログを確認
docker-compose logs -f system-server
```

## [Deploy] Cloud Run で本番環境デプロイ

### ローカルで本番 Docker Container を事前確認

Cloud Run にデプロイする前に、ローカルで本番 Docker Container が正常に起動するか確認してください:

```bash
cd system-server

# 本番用 Docker Image を作成
docker build -t patent-clearance-server:1.0 .

# 本番 Docker Container を起動
docker run -p 3755:3755 --env-file .env.prod patent-clearance-server:1.0
```

### Cloud Run デプロイ手順

1. Google Cloud プロジェクトを設定
2. Cloud SQL（PostgreSQL）インスタンスを作成
3. `.env.prod` を設定
4. Cloud Build で Docker Image をビルド
5. Cloud Run にデプロイ

詳細は `/docs/infra/deploy/google-cloud/` を参照してください。

## API ドキュメント

System Server は Swagger UI で API ドキュメントを提供しています:

- **Swagger UI**: http://localhost:3755/ui（インタラクティブな API ドキュメント）
- **OpenAPI 仕様（JSON）**: http://localhost:3755/doc

## トラブルシューティング

### データベース接続エラー

PostgreSQL が起動しているか確認:

```bash
docker-compose ps
docker-compose logs db
```

### Prisma Client エラー

Prisma Client を再生成:

```bash
npx prisma generate
```

### ポート競合

ポート 3755 が使用されている場合は、`src/index.ts` でポートを変更してください。

### マイグレーションエラー

データベースをリセット（開発環境のみ）:

```bash
npx prisma migrate reset
```

## 関連ドキュメント

- [プロジェクト全体の README](../README.md)
- [Frontend README](../frontend/README.md)
- [AI Agent Server README](../ai-agent-server/README.md)
- [CLAUDE.md](../CLAUDE.md) - 開発ガイドライン
- [統合 API 設計書](../docs/spec-driven-dev/common/multi-ai-agent.md)
- [バリデーションスキーマルール](../CLAUDE.md#validation-schema-rules-必須)
