# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## General Rules

1. ユーザーとの対話では、日本語で回答してください。
2. 変更に合わせて、Document を更新してください。
   - Documentation は、日本語で作成してください。文字化けしないように文字コードには気をつけてください。
3. server 側の変更に合わせて、Test Code を更新してください。

## Dev Rules

- 基本的に、関数型で実装してください。

### Validation Schema Rules (必須)

**Frontend と System Server 間の通信では、必ずバリデーションスキーマを定義すること**

新しい AI Agent や機能を追加する際は、以下のファイルを**必ず**更新してください：

1. **System Server - Zod スキーマ定義** (`system-server/src/validations/message.ts`)

   - `sendMessageWithAgentSchema` の `agentOptions` に新しいフィールドを追加
   - 例: `inventionClaims: z.string().optional()`

2. **System Server - TypeScript 型定義** (`system-server/src/types/req/message/SendMessageWithAgentReq.ts`)

   - `AgentOptions` インターフェースに新しいフィールドを追加

3. **System Server - AIAgentType enum** (`system-server/src/types/enum/AIAgentType.ts`)

   - 新しい Agent タイプを enum に追加

4. **Frontend - AIAgentType enum** (`frontend/src/types/enum/AIAgentType.ts`)
   - System Server と同じ Agent タイプを enum に追加

**チェックリスト**:

- [ ] Zod スキーマに新しいフィールドを追加したか？
- [ ] TypeScript 型定義に新しいフィールドを追加したか？
- [ ] Frontend と System Server の enum が一致しているか？
- [ ] `npm run build` でビルドエラーが出ないか？

**間違った例（バリデーションスキーマ漏れ）**:

```typescript
// ❌ Zod スキーマに定義されていない
// → "Invalid enum value" エラーが発生
```

**正しい例（完全な定義）**:

```typescript
// ✅ Zod スキーマに定義されている
agentOptions: z.object({
  inventionClaims: z.string().optional(),
  targetPatentNumbers: z.array(z.string()).optional(),
});
```

## Project Overview

This is the Acompany ODC AI Agent Application, a full-stack application featuring AI-powered market research and analysis capabilities. The system consists of four main services running in Docker containers:

1. **AI Agent Server** (Port 8222): FastAPI-based backend using Semantic Kernel and Azure OpenAI for AI agents
2. **System Server** (Port 3755): Node.js/Hono backend managing system operations and authentication
3. **Frontend** (Port 3333): React/Vite application with TypeScript and TailwindCSS
4. **MCP Server** (Port 8030): FastAPI-based Model Context Protocol server providing 13+ tools for AI agents organized in 5 categories (system tools, external API tools, text processing, data processing, patent analysis)

## Architecture

### Service Communication

- Frontend → System Server → AI Agent Server → MCP Server
- All services communicate via REST APIs
- Real-time progress updates use Server-Sent Events (SSE)
- PostgreSQL database (Port 8755) for data persistence
- Redis (Port 6380) for MCP Server caching

### Key Technologies

- **AI Integration**: Semantic Kernel, Azure OpenAI API, Azure AI Projects, Model Context Protocol (MCP)
- **Backend**: FastAPI (Python), Hono (Node.js), Prisma ORM
- **Frontend**: React 19, Vite, TypeScript, TailwindCSS, React Markdown
- **Infrastructure**: Docker Compose, PostgreSQL, Redis

## Common Development Commands

### Full Stack Development

```bash
# Start all services (development mode)
docker-compose up --build

# Reset environment and restart (clears database)
docker-compose down -v && docker-compose up --build

# View logs for specific service
docker-compose logs -f ai-agent-server
docker-compose logs -f system-server
docker-compose logs -f frontend
docker-compose logs -f mcp-server
```

### AI Agent Server (Python/FastAPI)

```bash
# Inside container or local with uv
uv sync --dev                              # Install dependencies
uv run uvicorn main:app --host 0.0.0.0 --port 8222 --reload  # Run server
uv run pytest                               # Run all tests
uv run pytest tests/test_specific.py       # Run specific test file
uv run pytest -k "test_name"               # Run tests matching pattern
uv run black .                              # Format code
uv run isort .                              # Sort imports
uv run mypy .                               # Type check
```

### System Server (Node.js/Hono)

```bash
# Development
npm run dev                                 # Start development server with hot reload
npm run build                              # Build TypeScript and generate Prisma client
npm test                                   # Run all tests
npm run test:unit                          # Run unit tests only
npm run test:integration                   # Run integration tests only
npm run test:watch                         # Run tests in watch mode
npm run test:coverage                      # Generate coverage report (80% threshold required)

# Prisma operations
npx prisma generate                        # Generate Prisma client
npx prisma migrate dev                     # Run migrations in development
npx prisma studio                          # Open Prisma Studio GUI

# Running specific tests
npm test -- src/tests/unit/specific.test.ts      # Run specific test file
npm test -- --grep "test pattern"                # Run tests matching pattern

# API Documentation
open http://localhost:3755/ui                    # Open Swagger UI
curl http://localhost:3755/doc                   # Get OpenAPI spec (JSON)
```

### Frontend (React/Vite)

```bash
# Development
npm run dev                                # Start Vite dev server on port 3333
npm run build                              # Build for production
npm run lint                               # Run ESLint
npm run preview                            # Preview production build
```

### MCP Server (Python/FastAPI)

```bash
# Inside container or local with uv
uv sync --all-extras --dev                 # Install dependencies
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload  # Run server
pytest -s --cov=app --cov-report=term-missing  # Run all tests with coverage
make check-format                          # Check code formatting
make run-format                            # Format code with ruff

# Using Makefile (recommended)
make env-up-all                            # Start all services (app + redis)
make env-up-app-d                          # Start app only in detached mode
make env-down                              # Stop all services
make app-logs                              # Show app logs
make exec-bash                             # Open bash shell in container
make test                                  # Run tests

# Access endpoints
open http://localhost:8030                 # Open Swagger UI (API docs)
curl http://localhost:8030/health          # Health check
curl http://localhost:8030/info            # Server info
```

## Environment Configuration

Each service requires environment variables:

- **AI Agent Server**: `.env` file with:

  - Azure AI Agent Service settings (project endpoint, API key, Web Search Agent ID) - Deep Research 専用
  - **System Server URL** (`SYSTEM_SERVER_URL`): System Server の公開 URL（AI Agent Server からのコールバック用）
    - Local: `http://localhost:3755`
    - Cloud Run: `https://your-system-server-service-url.a.run.app`
  - MCP Server URL

- **System Server**: `.env.dev` / `.env.prod` with:

  - **Database Authentication** (`DB_AUTH_METHOD`):
    - `password`: パスワード認証（Cloud Run + Cloud SQL、ローカル開発）
    - `entra_id`: Azure Managed Identity / Entra ID 認証（Azure PostgreSQL）
  - Database URL (PostgreSQL connection string)
    - Cloud SQL: `postgresql://user:password@localhost/db?host=/cloudsql/instance&schema=public`
    - Azure PostgreSQL (Entra ID): `postgresql://user@host:5432/db?schema=public&sslmode=require` （パスワード不要、トークンは自動注入）
  - JWT secrets for authentication
  - OAuth credentials (Google OAuth client ID/secret)
  - AI Agent Server URL
  - Frontend URL for CORS configuration

  詳細は `/docs/infra/deploy/azure-postgresql.md` を参照してください。

- **Frontend**: `.env` with:

  - API endpoint configuration (VITE_SERVER_URL pointing to System Server)

- **MCP Server**: `.env` file with:
  - Server configuration (host, port, server name)
  - Authentication method (AUTH_METHOD: ip/jwt/api_key/none)
  - IP restriction settings (ALLOWED_IPS_STR, TRUST_PROXY_HEADERS)
  - Redis URL for caching
  - Azure OpenAI credentials (endpoint, API key, deployment name) - AI-powered tools 用
  - BigQuery configuration (project ID, dataset, table, credentials path) - 特許ワード検索用
  - PostgreSQL configuration (host, port, database, user, password) - 特許ワード検索用（ローカル開発）
  - Data source selection (PATENT_WORD_SEARCH_DATA_SOURCE: bigquery/db)

## Key Features

### Patent Search Module

特許検索式を生成する機能:

**主な機能**:

1. **ヒアリング対話**: AI Agent がユーザーの発明内容からヒアリング
2. **検索式生成**: J-PlatPat、Google Patents、PatentSQUARE の検索式を生成
3. **統合 API 対応**: Thread 内で他の AI Agent と切り替え可能

**検索式タイプ**:

- J-PlatPat
- Google Patents
- PatentSQUARE

**Implementation spans**:

- **AI Agent Server**:

  - `/ai-agent-server/services/patent_search_service.py` - サービス層
  - `/ai-agent-server/prompts/patent_search/` - プロンプト定義
  - `/ai-agent-server/api/routes/patent_search.py` - API endpoints

- **System Server**:

  - `/system-server/src/services/patentSearch.ts` - サービス層
  - `/system-server/src/services/agentDispatcher.ts` - AgentDispatcher 統合

- **Frontend**:

  - `/frontend/src/types/enum/AIAgentType.ts` - AI Agent 選択 UI 対応
  - `/frontend/src/types/enum/PatentSearchType.ts` - 検索式タイプ定義

- **Database**:

  - `PatentSearchTask` モデル - タスク状態管理
  - `PatentSearchType` enum - 検索式タイプ管理

- **Documentation**:
  - `/docs/requirements/patent/patent-gen-search-query.md` - 要件定義
  - `/docs/domains/patent/search-query.md` - ドメインドキュメント

### Patent Word Search Module

特許データベースからワード検索を行う機能:

**主な機能**:

1. **カラム別キーワード直接入力**: UI 上で Input フィールドを使ってキーワードとカラムを直接指定
2. **1 キーワード 1Input 方式**: キーワードごとに個別の Input フィールドを用意（動的追加/削除可能）
3. **BigQuery 検索**: 指定したキーワードで特許データベースを検索
4. **結果表示**: テーブル形式での検索結果表示
5. **統合 API 対応**: Thread 内で他の AI Agent と切り替え可能

**検索対象**:

- BigQuery テーブル: `main-design-387806.usage_analysis.bi_data_ver3`
- 検索対象カラム: material_text, example_name, title, claim_text, usage_text
- キーワードマッチモード: AND / OR

**カラム別キーワード指定（1 キーワード 1Input 方式）**:

ユーザーが特定のカラムに対して特定のキーワードを検索したい場合に対応:

- **使用例**: 「アルコール」を「請求項 (claim_text)」で検索、「樹脂」を「構成要素 (material_text)」で検索
- **UI 設計**: キーワードごとに個別の Input フィールド + カラム選択 Checkbox（動的追加/削除可能）
- **対応カラム**:
  - 構成要素 (material_text): 素材、材料
  - 実施例 (example_name): 実施例
  - タイトル (title): タイトル、題名、名称
  - 請求項 (claim_text): 請求項、クレーム
  - 使用用途 (usage_text): 使用用途、用途

**データ構造**:

```typescript
interface KeywordColumnMapping {
  keyword: string; // "アルコール"
  targetColumns?: string[]; // ["claim_text"]
}

interface SearchParameters {
  keywordColumnMappings?: KeywordColumnMapping[];
  keywordMatchMode: "AND" | "OR";
}
```

**Implementation spans**:

- **AI Agent Server**:

  - `/ai-agent-server/services/patent_word_search_service.py` - サービス層（execute_direct_search 関数）
  - `/ai-agent-server/scheme/req/patent_word_search_request.py` - リクエストスキーマ
  - `/ai-agent-server/scheme/res/patent_word_search_response.py` - レスポンススキーマ
  - `/ai-agent-server/api/routes/patent_word_search.py` - API endpoints（/search エンドポイント）
  - `/ai-agent-server/scripts/big_query_search.py` - BigQuery 検索ロジック

- **System Server**:

  - `/system-server/src/services/patentWordSearch.ts` - サービス層（executePatentWordSearchDirect 関数）
  - `/system-server/src/services/agentDispatcher.ts` - AgentDispatcher 統合
  - `/system-server/src/validations/message.ts` - バリデーションスキーマ（keywordMatchMode 追加）
  - `/system-server/src/types/req/message/SendMessageWithAgentReq.ts` - 型定義

- **Frontend**:

  - `/frontend/src/types/enum/AIAgentType.ts` - AI Agent 選択 UI 対応

- **Database**:

  - `PatentWordSearchTask` モデル - タスク状態管理
  - `PatentWordSearchStatus` enum - ステータス管理（SEARCHING / COMPLETED / ERROR）
  - デフォルトステータス: `SEARCHING`（HEARING ステータスは廃止）

- **Documentation**:
  - `/docs/spec-driven-dev/patent/patent-word-search.md` - 詳細設計書
  - `/docs/requirements/patent/patent-word-search.md` - 要件定義

### Patent Structure Table Module

特許 PDF から構成表（請求項リスト）を作成する機能:

**主な機能**:

1. **PDF アップロード**: 特許 PDF ファイルをアップロード（Base64 エンコード）
2. **クレーム抽出**: MCP Server を利用して PDF から請求項を抽出
3. **構造化データ生成**: 特許番号、タイトル、請求項を構造化
4. **結果表示**: 請求項をテーブル形式で表示

**処理フロー**:

- Frontend → System Server → AI Agent Server → MCP Server
- 同期処理パターン
- MCP Server の `claim_extract()` ツールを活用

**Implementation spans**:

- **AI Agent Server**:

  - `/ai-agent-server/services/patent_structure_table_service.py` - サービス層
  - `/ai-agent-server/scheme/req/patent_structure_table_request.py` - リクエストスキーマ
  - `/ai-agent-server/scheme/res/patent_structure_table_response.py` - レスポンススキーマ
  - `/ai-agent-server/api/routes/patent_structure_table.py` - API endpoints

- **System Server**:

  - `/system-server/src/services/patentStructureTable.ts` - サービス層
  - `/system-server/src/services/agentDispatcher.ts` - AgentDispatcher 統合
  - `/system-server/src/types/entity/PatentStructureTableTask.ts` - エンティティ型定義
  - `/system-server/src/types/enum/PatentStructureTableStatus.ts` - ステータス型定義

- **Frontend**:

  - `/frontend/src/types/enum/AIAgentType.ts` - AI Agent 選択 UI 対応

- **Database**:

  - `PatentStructureTableTask` モデル - タスク状態管理
  - `PatentStructureTableStatus` enum - ステータス管理（PROCESSING / COMPLETED / ERROR）

- **Documentation**:
  - `/docs/spec-driven-dev/patent/patent-structure-table.md` - 詳細設計書
  - `/docs/requirements/patent/patent-structure-table.md` - 要件定義

### Patent Clearance Module

特許クリアランス（対比表チェック）を行う機能:

**主な機能**:

1. **構成表入力**: 発明製品の説明テキストを入力
2. **特許番号 CSV アップロード**: クリアランス対象特許番号リストを CSV でアップロード（必須）
3. **一致可能性分析**: MCP Server を利用して各特許の一致可能性（0-100）を算出
4. **対比表 JSON データ生成**: 分析結果を JSON 形式で出力（items → comparison_tables → claim_details の階層構造）
5. **結果表示**: 対比表をテーブル形式で表示（特許番号、特許名、一致可能性、要約、詳細ボタン、リンク）
6. **詳細ページ**: 請求項ごとの詳細分析を表示（comparison_id をパラメータとして詳細ページに遷移）
7. **非同期処理**: SSE（Server-Sent Events）+ バックグラウンドジョブによる長時間処理対応（2025-12-18 実装）
8. **リアルタイム進捗更新**: バッチ処理の進行状況をリアルタイムで表示

**データ構造**:

- `PatentClearanceTask`: タスク情報、analysisResults（JSON）を保存
- `PatentClearanceTaskDetail`: 対比表の詳細情報（comparison_id をキーに各 comparison_table を保存）
- JSON データ構造:
  - `items[]`: 特許ごとの分析結果
    - `comparison_tables[]`: 対比表（通常 1 要素）
      - `claim_details[]`: 請求項ごとの詳細（claim_number, product_match, rationale）

**処理フロー（非同期処理パターン）**:

- Frontend → System Server（即座に応答） → Background Job → AI Agent Server（SSE） → MCP Server
- **非同期処理パターン**: SSE + バックグラウンドジョブによる長時間処理対応（2025-12-18 変更）
  - ~~同期処理パターン~~（旧実装）→ 非同期処理に移行
  - Patent Whitespace と同様の SSE ストリーミングパターンを採用
  - タイムアウト制限なし（30分以上の処理にも対応）
- **並列バッチ処理**: バッチサイズ20件、最大並列3バッチ
- MCP Server の `clearance()` ツールを活用（JSON レスポンス）
- System Server で `PatentClearanceTaskDetail` に各 comparison_table を保存
- **Undici Agent**: headersTimeout=10分、bodyTimeout=無制限（SSE対応）

**Implementation spans**:

- **AI Agent Server**:

  - `/ai-agent-server/services/patent_clearance_service.py` - サービス層（JSON 対応）
  - `/ai-agent-server/scheme/req/patent_clearance_request.py` - リクエストスキーマ
  - `/ai-agent-server/scheme/res/patent_clearance_response.py` - レスポンススキーマ（analysisResults フィールド追加）
  - `/ai-agent-server/api/routes/patent_clearance.py` - API endpoints

- **System Server**:

  - `/system-server/src/services/patentClearance.ts` - サービス層（PatentClearanceTaskDetail 保存処理追加）
  - `/system-server/src/apis/patentClearance.ts` - API ルート（詳細取得エンドポイント追加）
  - `/system-server/src/services/agentDispatcher.ts` - AgentDispatcher 統合
  - `/system-server/src/types/entity/PatentClearanceTask.ts` - エンティティ型定義（analysisResults フィールド追加）
  - `/system-server/src/types/enum/PatentClearanceStatus.ts` - ステータス型定義

- **Frontend**:

  - `/frontend/src/components/pages/patent-clearance-detail/` - 詳細ページコンポーネント（新規作成）
  - `/frontend/src/components/pages/talk-room/parts/patent-clearance-result-table/` - 結果テーブル（JSON 対応、詳細ボタン追加）
  - `/frontend/src/components/pages/talk-room/parts/patent-clearance-message/` - メッセージコンポーネント（JSON 対応）
  - `/frontend/src/types/entity/PatentClearanceTask.ts` - 型定義（PatentClearanceTaskDetail 追加）
  - `/frontend/src/types/enum/AIAgentType.ts` - AI Agent 選択 UI 対応
  - `/frontend/src/router/AppRouter.tsx` - ルーティング（詳細ページルート追加）

- **Database**:

  - `PatentClearanceTask` モデル - タスク状態管理（analysisResults フィールド追加）
  - `PatentClearanceTaskDetail` モデル - 対比表詳細情報（新規作成、comparisonId ユニーク制約）
  - `PatentClearanceStatus` enum - ステータス管理（PROCESSING / COMPLETED / ERROR）

- **Documentation**:
  - `/docs/spec-driven-dev/patent/patent-clearance.md` - 詳細設計書
  - `/docs/spec-driven-dev/patent/patent-clearance-detail.md` - 詳細ページ設計書（新規作成）
  - `/docs/mcp-server/tools/patent_clearance.md` - MCP ツール仕様（JSON スキーマ更新）

### Keyword Clearance Module

キーワード特許クリアランス（キーワードを軸にした対比表チェック）を行う機能:

**主な機能**:

1. **発明製品説明入力**: 発明製品の説明テキストを入力
2. **キーワード指定**: クリアランス対象キーワードを指定（複数可能）
3. **特許番号 CSV アップロード**: クリアランス対象特許番号リストを CSV でアップロード（必須）
4. **キーワード一致可能性分析**: MCP Server を利用して各特許に対するキーワードの一致可能性を分析
5. **対比表 JSON データ生成**: 分析結果を JSON 形式で出力（summaryTable, claimEvaluations）
6. **結果表示**: 対比表をテーブル形式で表示（特許番号、特許名、総合判定、重要度スコア、マッチキーワード、詳細ボタン）
7. **詳細ページ**: 請求項ごとの詳細分析を表示（comparison_id をパラメータとして詳細ページに遷移）
8. **非同期処理**: SSE（Server-Sent Events）+ バックグラウンドジョブによる長時間処理対応（2025-12-24 実装）
9. **リアルタイム進捗更新**: バッチ処理の進行状況をリアルタイムで表示

**データ構造**:

- `KeywordClearanceTask`: タスク情報、summaryTable（JSON）、claimEvaluations（JSON）を保存
- `KeywordClearanceTaskDetail`: 対比表の詳細情報（comparison_id をキーに各特許の詳細を保存）
- JSON データ構造:
  - `summaryTable[]`: 特許ごとの分析結果（patent_number, patent_title, overall_judgment, importance_score, matched_keywords, matched_locations, google_patents_url）
  - `claimEvaluations[]`: 請求項・構成要件ごとの評価（patent_number, claim_number, element_number, evaluation, reason）

**処理フロー（非同期処理パターン）**:

- Frontend → System Server（即座に応答） → Background Job → AI Agent Server（SSE） → MCP Server
- **非同期処理パターン**: SSE + バックグラウンドジョブによる長時間処理対応（2025-12-24 変更）
  - ~~同期処理パターン~~（旧実装）→ 非同期処理に移行
  - Patent Clearance と同様の SSE ストリーミングパターンを採用
  - タイムアウト制限なし（30分以上の処理にも対応）
- **並列バッチ処理**: バッチサイズ20件、最大並列3バッチ
- MCP Server の `keyword_clearance()` ツールを活用（JSON レスポンス）
- System Server で `KeywordClearanceTaskDetail` に各特許の詳細を保存
- **Undici Agent**: headersTimeout=10分、bodyTimeout=無制限（SSE対応）

**Implementation spans**:

- **AI Agent Server**:

  - `/ai-agent-server/services/keyword_clearance_service.py` - サービス層（SSE ストリーミング実装）
  - `/ai-agent-server/scheme/req/keyword_clearance_request.py` - リクエストスキーマ
  - `/ai-agent-server/scheme/res/keyword_clearance_response.py` - レスポンススキーマ
  - `/ai-agent-server/api/routes/keyword_clearance.py` - API endpoints（/execute-stream エンドポイント追加）

- **System Server**:

  - `/system-server/src/services/keywordClearance.ts` - サービス層（executeKeywordClearanceBackground, handleKeywordClearanceProgressEvent 追加）
  - `/system-server/src/apis/keywordClearance.ts` - API ルート（詳細取得エンドポイント）
  - `/system-server/src/services/agentDispatcher.ts` - AgentDispatcher 統合（非同期処理パターン）
  - `/system-server/src/types/entity/KeywordClearanceTask.ts` - エンティティ型定義
  - `/system-server/src/types/enum/KeywordClearanceStatus.ts` - ステータス型定義

- **Frontend**:

  - `/frontend/src/types/enum/AIAgentType.ts` - AI Agent 選択 UI 対応

- **Database**:

  - `KeywordClearanceTask` モデル - タスク状態管理（summaryTable, claimEvaluations フィールド）
  - `KeywordClearanceTaskDetail` モデル - 対比表詳細情報（comparisonId ユニーク制約）
  - `KeywordClearanceStatus` enum - ステータス管理（PROCESSING / COMPLETED / ERROR）

- **Documentation**:
  - `/docs/spec-driven-dev/patent/keyword-clearance-sse.md` - SSE 化詳細設計書（新規作成）
  - `/docs/requirements/patent/keyword-clearance-sse.md` - SSE 化要件定義（新規作成）

### Patent Whitespace Module

特許ホワイトスペース探索（新規性評価）を行う機能:

**主な機能**:

1. **Phase 1: 類似特許探索**: 仮請求項から類似度の高い特許を最大 1000 件抽出
2. **ユーザー承認待ち**: Phase 1 の結果を表示し、Phase 2 実行の承認を得る
3. **Phase 2: 新規性評価**: 類似特許に対して新規性スコア（0-100）を算出
4. **対比表 JSON データ生成**: 分析結果を JSON 形式で出力（items → comparison_tables → claim_details の階層構造）
5. **結果表示**: 対比表をテーブル形式で表示（特許番号、特許名、新規性スコア、詳細ボタン）
6. **詳細ページ**: 請求項ごとの詳細分析を表示（comparison_id をパラメータとして詳細ページに遷移）

**データ構造**:

- `PatentWhitespaceTask`: タスク情報、Phase 1 結果（similarPatents）と Phase 2 結果（noveltyAnalysis）を保存
- `PatentWhitespaceTaskDetail`: 対比表の詳細情報（comparison_id をキーに各 comparison_table を保存）
- JSON データ構造:
  - Phase 1: `similarPatents` - 類似特許リスト（patents[], total_count）
  - Phase 2: `noveltyAnalysis` - 新規性評価結果
    - `items[]`: 特許ごとの分析結果
      - `comparison_tables[]`: 対比表（通常 1 要素）
        - `claim_details[]`: 請求項ごとの詳細（claim_number, novelty_assessment, rationale）

**処理フロー**:

- Frontend → System Server → AI Agent Server → MCP Server
- 同期処理パターン（2 段階）
- Phase 1: MCP Server の `whitespace_search()` ツールを活用
- Phase 2: MCP Server の `whitespace_clearance()` ツールを活用
- System Server で `PatentWhitespaceTaskDetail` に各 comparison_table を保存

**Implementation spans**:

- **AI Agent Server**:

  - `/ai-agent-server/services/patent_whitespace_service.py` - サービス層（Phase 1 と Phase 2 の処理）
  - `/ai-agent-server/scheme/req/patent_whitespace_request.py` - リクエストスキーマ
  - `/ai-agent-server/scheme/res/patent_whitespace_response.py` - レスポンススキーマ
  - `/ai-agent-server/api/routes/patent_whitespace.py` - API endpoints

- **System Server**:

  - `/system-server/src/services/patentWhitespace.ts` - サービス層（executeWhitespaceSearch, executeWhitespaceClearance）
  - `/system-server/src/apis/patentWhitespace.ts` - API ルート
  - `/system-server/src/services/agentDispatcher.ts` - AgentDispatcher 統合
  - `/system-server/src/types/entity/PatentWhitespaceTask.ts` - エンティティ型定義
  - `/system-server/src/types/enum/PatentWhitespaceStatus.ts` - ステータス型定義

- **Frontend**:

  - `/frontend/src/types/enum/AIAgentType.ts` - AI Agent 選択 UI 対応

- **Database**:

  - `PatentWhitespaceTask` モデル - タスク状態管理
  - `PatentWhitespaceTaskDetail` モデル - 対比表詳細情報（comparisonId ユニーク制約）
  - `PatentWhitespaceStatus` enum - ステータス管理（PHASE1_SEARCHING / PHASE1_COMPLETED / PHASE2_PROCESSING / COMPLETED / ERROR）

- **Documentation**:
  - `/docs/spec-driven-dev/patent/patent-white-space-search.md` - 詳細設計書
  - `/docs/requirements/patent/patent-white-space-search.md` - 要件定義

### Thread Title Auto-Update Module

Thread のタイトルを会話内容から自動的に更新する機能:

**主な機能**:

1. **定期的な自動更新**: 会話の進展に応じてタイトルを自動更新

   - 初回の会話（2 件目）: タイトルが "New Thread" の場合のみ
   - 5 往復目（10 件目）: 会話が進展したタイミングで再更新
   - 10 往復目（20 件目）: さらに会話が進展したタイミングで再更新

2. **AI Agent 別の最適化**: AI Agent の種類に応じた最適なタイトル生成

   - CHAT_AI: 会話の要約（例: 「バイオマスプラスチックについて」）
   - PATENT_SEARCH: 検索対象（例: 「バイオマスプラスチックの特許検索」）
   - PATENT_WORD_SEARCH: 検索キーワード（例: 「アルコール樹脂のキーワード検索」）
   - PATENT_STRUCTURE_TABLE: 対象特許（例: 「特許 12345678 の構成表」）
   - PATENT_CLEARANCE: クリアランス対象（例: 「新規発明のクリアランス」）
   - KEYWORD_CLEARANCE: キーワードクリアランス対象（例: 「アルコール含有樹脂のキーワードクリアランス」）
   - PATENT_WHITESPACE: ホワイトスペース探索対象（例: 「新規樹脂の特許ホワイトスペース探索」）

3. **直近の会話履歴を使用**: 直近 6 件（3 往復分）の会話履歴からタイトルを生成

4. **ベストエフォート方式**: タイトル生成に失敗してもメッセージ送信は成功として扱う

**処理フロー**:

```
[System Server] createMessageWithAgent()
    ↓
メッセージ数が 2, 10, 20 件のいずれかに達した場合
    ↓
直近 6 件の会話履歴を取得
    ↓
[ChatAiLogic] generateThreadTitle(messages, agentType)
    ↓
[AI Agent Server] POST /chat-ai/generate-title
    ↓
Agent Type に応じたプロンプトを選択
    ↓
[Azure OpenAI API] タイトル生成
    ↓
[System Server] updateThreadTitle() でDB更新
```

**Implementation spans**:

- **AI Agent Server**:

  - `/ai-agent-server/prompts/thread_title/` - Agent 別プロンプト定義
  - `/ai-agent-server/services/chat_ai.py` - タイトル生成ロジック
  - `/ai-agent-server/api/routes/chat_ai.py` - API エンドポイント

- **System Server**:

  - `/system-server/src/services/message.ts` - タイトル自動更新ロジック
  - `/system-server/src/logics/chatAI.ts` - AI Agent Server API 呼び出し

- **Documentation**:
  - `/docs/spec-driven-dev/common/thread-title-auto-update.md` - 詳細仕様書

### API Structure

**AI Agent Server (Port 8222)**:

- `/` - Root endpoint
- `/docs` - FastAPI automatic documentation (Swagger UI)
- `/chat-ai/*` - Chat AI endpoints
- `/patent-search/*` - Patent search query generation endpoints
- `/patent-word-search/*` - Patent word search endpoints
- `/patent-structure-table/*` - Patent structure table extraction endpoints
- `/patent-clearance/*` - Patent clearance analysis endpoints
- `/test/*` - Test endpoints

**System Server (Port 3755)**:

- `/` - Health check endpoint
- `/ui` - Swagger UI (interactive API documentation)
- `/doc` - OpenAPI specification (JSON format)
- `/basic-auth/*` - Basic authentication endpoints
- `/auth/*` - OAuth authentication endpoints
- `/users/*` - User management
- `/threads/*` - Thread management
  - `POST /threads` - Create new thread with AI Agent mode
  - `GET /threads` - Get user's threads
  - `POST /threads/:threadId/messages` - **統合 API**: Send message with agent type (すべての AI Agent 処理を統一)
  - `GET /threads/:threadId/messages` - Get thread messages
- `/patent-search/*` - Patent search endpoints
- `/patent-word-search/*` - Patent word search endpoints
- `/patent-structure-table/*` - Patent structure table endpoints
- `/patent-clearance/*` - Patent clearance endpoints
- ~~`/messages/*` (削除済み)~~ → 統合 API (`POST /threads/:threadId/messages`) に統合

**統合 API Pattern (AgentDispatcher)**:

System Server では、すべての AI Agent 処理を統一するため、AgentDispatcher パターンを採用しています:

- エンドポイント: `POST /threads/:threadId/messages`
- パラメータ:
  - `content`: ユーザーメッセージ
  - `agentType`: AI Agent タイプ (6 種類: `CHAT_AI`, `PATENT_SEARCH`, `PATENT_WORD_SEARCH`, `PATENT_STRUCTURE_TABLE`, `PATENT_CLEARANCE`, `PATENT_WHITESPACE`)
  - `agentOptions`: Agent 固有のオプション (例: `searchType`, `relatedTaskId`, `pdfContent`, `filename`, `inventionClaims`, `targetPatentNumbers`, `provisionalClaims`)
- メリット:
  - Thread 内で複数の AI Agent を切り替え可能
  - 一貫したインターフェース
  - 旧エンドポイントの重複を排除
- 実装: `system-server/src/services/agentDispatcher.ts`

**AI Agent Types**:

- `CHAT_AI`: 通常のチャット AI
- `PATENT_SEARCH`: 特許検索式作成（J-PlatPat、Google Patents 等）
- `PATENT_WORD_SEARCH`: 特許ワード検索（BigQuery から検索）
- `PATENT_STRUCTURE_TABLE`: 特許の構成表作成（PDF から請求項抽出）
- `PATENT_CLEARANCE`: 特許クリアランス（発明製品と既存特許の一致可能性分析）
- `KEYWORD_CLEARANCE`: キーワード特許クリアランス（キーワードを軸にした対比表チェック）
- `PATENT_WHITESPACE`: 特許ホワイトスペース探索（仮請求項から新規性を評価）

**MCP Server (Port 8030)**:

- `/` - Swagger UI へのリダイレクト
- `/docs` - Swagger UI（API 仕様書）
- `/health` - ヘルスチェック
- `/info` - サーバー情報
- `/mcp` - MCP SSE エンドポイント
- `/mcp-http` - MCP HTTP エンドポイント
- `/api/api_v1/mcp/*` - MCP ツールエンドポイント（5 カテゴリ）

  **システムツール** (`/system/*`):

  - `calculate` - 数値計算
  - `get_server_info` - サーバー情報取得
  - `get_system_status` - システムステータス取得

  **外部 API ツール** (`/external-api/*`):

  - `http_request` - HTTP リクエスト送信
  - `rest_api_call` - REST API 呼び出し
  - `webhook_send` - Webhook 送信

  **テキスト処理ツール** (`/text/*`):

  - `text_search` - テキスト検索
  - `text_replace` - テキスト置換
  - `text_analyze` - テキスト分析

  **データ処理ツール** (`/data/*`):

  - `data_transform` - データ変換（JSON/CSV/XML/YAML）
  - `data_validate` - データ検証
  - `data_aggregate` - データ集計

  **特許関連ツール** (`/patent/*`):

  - `claim_extract` - 特許クレーム抽出（PDF から請求項抽出）
  - `claim_create` - 特許クレーム作成（新規発明の請求項生成）
  - `clearance` - 特許クリアランス分析（対比表 CSV 生成、一致可能性スコア算出）

## Testing

- **Python**: Uses pytest for AI Agent Server tests
- **Node.js**: Uses Vitest for System Server with unit/integration separation
  - Test coverage threshold: 80% (branches, functions, lines, statements)
  - Test files located in `src/tests/unit/` and `src/tests/integration/`
  - Setup file: `src/tests/setup.ts`
- **Frontend**: ESLint for code quality (no test suite configured yet)

Run tests within respective service directories or containers.

## Database

PostgreSQL with Prisma ORM:

- Schema: `/system-server/src/vendors/prisma/schema.prisma`
- Migrations managed via Prisma CLI
- Development database accessible on localhost:8755

## Documentation Structure

The `/docs` directory contains project documentation:

- `/docs/spec-driven-dev/` - 仕様駆動開発のドキュメント（要件定義から設計書を生成）
  - `/docs/spec-driven-dev/common/` - 共通機能の設計書（Thread/マルチ AI Agent、タスク管理など）
  - `/docs/spec-driven-dev/patent/` - 特許関連機能の設計書（特許ワード検索、特許構成表作成、特許クリアランスなど）
- `/docs/requirements/` - 要件定義ドキュメント
  - `/docs/requirements/patent/` - 特許関連機能の要件定義
- `/docs/domains/` - ドメイン固有のドキュメント
  - `/docs/domains/patent/` - 特許ドメインのドキュメント（検索クエリ、サンプルデータなど）
- `/docs/dev/` - 開発関連ドキュメント
  - `/docs/dev/ai-agent-server/` - AI Agent Server の開発ドキュメント（Deep Research 実装詳細など）
- `/docs/mcp-server/` - MCP Server 関連ドキュメント
  - `/docs/mcp-server/tools/` - MCP ツールの詳細仕様（特許クレーム抽出、特許クリアランスなど）
  - `/docs/mcp-server/adapters/` - 外部サービスアダプターのドキュメント（SerpAPI など）
- `/docs/infra/` - インフラ・デプロイに関するドキュメント
  - `/docs/infra/deploy/google-cloud/` - Google Cloud 設定ドキュメント（Cloud Run、Cloud SQL、BigQuery など）

## Important Notes

1. Always use Docker Compose for consistent development environment
2. Services depend on each other - ensure all are running for full functionality
3. Azure OpenAI API keys required for AI features to work
4. BigQuery credentials required for patent search functionality
5. Frontend uses Vite proxy configuration for API requests in development
6. Use uv package manager for Python dependencies (not pip)
7. System uses SSE for real-time progress updates - check network tab for streaming responses
8. Test code must be updated when making server-side changes
9. Documentation must be updated to reflect code changes
10. MCP Server provides tools for AI agents via Model Context Protocol (SSE/HTTP)
11. MCP Server uses IP restriction for authentication by default (configurable via AUTH_METHOD in .env)
12. **[CRITICAL] Validation schemas are MANDATORY** - When adding new AI Agent types or features, you MUST update Zod schemas in `system-server/src/validations/message.ts` to prevent runtime validation errors. See "Validation Schema Rules" in Dev Rules section for details.
