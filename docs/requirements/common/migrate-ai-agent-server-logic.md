# 要件定義書: AI Agent Server ロジックの MCP Server への移行

## 1. 概要

### 1.1 背景

現在、AI Agent Server は以下の責務を持っています：

1. **ワークフロー管理**: タスク状態管理、進捗通知、エラーハンドリング
2. **AI 処理**: Azure OpenAI API 呼び出し、プロンプト管理、ビジネスロジック

この構造では、AI Agent Server が Semantic Kernel に依存しており、以下の課題があります：

- Semantic Kernel は重量級ライブラリ（Chat Completion + プラグインシステム）
- MCP Server と AI Agent Server で Azure OpenAI 連携が重複
- プロンプト管理が分散（AI Agent Server と MCP Server）
- 依存関係の重複（`fastapi`、`pydantic`、`azure-identity` 等）

### 1.2 目的

AI Agent Server の**AI 処理ロジック**を MCP Server に移行し、以下を実現します：

1. **責務の明確化**:
   - **AI Agent Server**: ワークフロー管理のみに専念
   - **MCP Server**: AI 処理（Azure OpenAI 連携、プロンプト管理、ビジネスロジック）

2. **アーキテクチャの統一**:
   - MCP Server で AI 処理を統一的に管理
   - FastAPI + FastAPI-MCP による統一的なツール公開

3. **依存関係の最適化**:
   - AI Agent Server: Semantic Kernel 削除、軽量化
   - MCP Server: OpenAI Python SDK（軽量）のみ使用

4. **処理フローの維持**:
   - `Frontend → System Server → AI Agent Server → MCP Server` の順序を維持
   - AI Agent Server はワークフロー管理レイヤーとして存続

### 1.3 移行対象の AI Agent

| AI Agent Type | 優先度 | 移行難易度 | 備考 |
|--------------|--------|-----------|------|
| **CHAT_AI** | HIGH | 低 | 最もシンプル、他の Agent のベースとなる |
| **PATENT_SEARCH** | HIGH | 低〜中 | プロンプトが複雑だが、ロジックはシンプル |
| **PATENT_WORD_SEARCH** | MEDIUM | 高 | 複雑な対話処理、BigQuery/PostgreSQL 連携が必要 |

**備考:**
- Deep Research 機能は既に削除済みのため、移行対象外

---

## 2. 機能要件

### 2.1 通常チャット AI（CHAT_AI）

#### 2.1.1 現在の処理フロー

```
Frontend
  ↓ POST /threads/:threadId/messages (agentType: CHAT_AI)
System Server (AgentDispatcher)
  ↓ ChatAiLogic.generateAIResponse()
AI Agent Server
  ↓ POST /chat-ai/generate
  ├─ Semantic Kernel 初期化
  ├─ ChatHistory 作成（system prompt + user message）
  ├─ Azure OpenAI API 呼び出し（AzureChatCompletion）
  └─ AI 応答を返す
System Server
  ↓ Message を DB に保存
Frontend (AI 応答を表示)
```

#### 2.1.2 移行後の処理フロー

```
Frontend
  ↓ POST /threads/:threadId/messages (agentType: CHAT_AI)
System Server (AgentDispatcher)
  ↓ ChatAiLogic.generateAIResponse()
AI Agent Server
  ↓ POST /chat-ai/generate (ワークフロー管理)
  ├─ リクエスト検証
  ├─ MCP Server 呼び出し
  │   ↓ POST /api/v1/mcp/chat-ai/generate
  │   MCP Server
  │   ├─ Azure OpenAI Adapter 初期化
  │   ├─ Prompt Builder でプロンプト生成
  │   ├─ Azure OpenAI API 呼び出し（AsyncAzureOpenAI）
  │   └─ AI 応答を返す
  ├─ MCP Server のレスポンスを処理
  ├─ エラーハンドリング（タイムアウト、リトライ）
  └─ AI 応答を返す
System Server
  ↓ Message を DB に保存
Frontend (AI 応答を表示)
```

#### 2.1.3 機能仕様

**AI Agent Server の責務:**
- リクエスト検証とフォーマット
- MCP Server への HTTP リクエスト送信
- エラーハンドリング（タイムアウト、リトライ、フォールバック）
- レスポンスの検証とフォーマット
- ロギング

**MCP Server の責務:**
- Azure OpenAI API 呼び出し
- プロンプト管理（Prompt Builder パターン）
- AI 応答の生成
- JSON 形式レスポンス + Pydantic 検証
- エラーレスポンスの標準化

**API 仕様:**

**MCP Server エンドポイント:**
```
POST /api/v1/mcp/chat-ai/generate
```

**リクエスト:**
```json
{
  "message": "ユーザーメッセージ"
}
```

**レスポンス（成功時）:**
```json
{
  "response": "AI 応答テキスト",
  "status": "success"
}
```

**レスポンス（エラー時）:**
```json
{
  "message": "エラーメッセージ",
  "detail": {
    "error_type": "timeout" | "api_error" | "validation_error",
    "error_code": "MCP_CHAT_AI_001"
  }
}
```

**AI Agent Server エンドポイント（既存）:**
```
POST /chat-ai/generate
```

**リクエスト:**
```json
{
  "message": "ユーザーメッセージ"
}
```

**レスポンス:**
```json
{
  "response": "AI 応答テキスト",
  "status": "success"
}
```

#### 2.1.4 スレッドタイトル自動生成機能

**現在の処理フロー:**

```
System Server (createMessageWithAgent)
  ↓ メッセージ数が 2, 10, 20 件のいずれかに達した場合
  ↓ 直近 6 件の会話履歴を取得
  ↓ ChatAiLogic.generateThreadTitle(messages, agentType)
AI Agent Server
  ↓ POST /chat-ai/generate-title
  ├─ Agent Type 別プロンプト選択（7 種類）
  ├─ Semantic Kernel で Azure OpenAI API 呼び出し
  └─ タイトルを返す
System Server
  ↓ updateThreadTitle() で DB 更新
```

**移行後の処理フロー:**

```
System Server (createMessageWithAgent)
  ↓ メッセージ数が 2, 10, 20 件のいずれかに達した場合
  ↓ 直近 6 件の会話履歴を取得
  ↓ ChatAiLogic.generateThreadTitle(messages, agentType)
AI Agent Server
  ↓ POST /chat-ai/generate-title (ワークフロー管理)
  ├─ リクエスト検証
  ├─ MCP Server 呼び出し
  │   ↓ POST /api/v1/mcp/chat-ai/generate-title
  │   MCP Server
  │   ├─ Agent Type 別プロンプト選択（7 種類）
  │   ├─ Prompt Builder でプロンプト生成
  │   ├─ Azure OpenAI API 呼び出し
  │   └─ タイトルを返す
  ├─ エラーハンドリング（ベストエフォート方式）
  └─ タイトルを返す
System Server
  ↓ updateThreadTitle() で DB 更新
```

**API 仕様:**

**MCP Server エンドポイント:**
```
POST /api/v1/mcp/chat-ai/generate-title
```

**リクエスト:**
```json
{
  "messages": [
    {"sender": "user", "content": "ユーザーメッセージ1"},
    {"sender": "ai", "content": "AI応答1"},
    {"sender": "user", "content": "ユーザーメッセージ2"},
    {"sender": "ai", "content": "AI応答2"},
    {"sender": "user", "content": "ユーザーメッセージ3"}
  ],
  "agent_type": "CHAT_AI"
}
```

**レスポンス（成功時）:**
```json
{
  "title": "生成されたタイトル（30文字以内）",
  "status": "success"
}
```

**レスポンス（エラー時）:**
```json
{
  "message": "エラーメッセージ",
  "detail": {
    "error_type": "timeout" | "api_error" | "validation_error",
    "error_code": "MCP_CHAT_AI_TITLE_001"
  }
}
```

**Agent Type 別タイトル生成ルール:**

| Agent Type | タイトル生成ルール |
|-----------|-----------------|
| `CHAT_AI` | 会話の要約（例: 「バイオマスプラスチックについて」） |
| `PATENT_SEARCH` | 検索対象（例: 「バイオマスプラスチックの特許検索」） |
| `PATENT_WORD_SEARCH` | 検索キーワード（例: 「アルコール樹脂のキーワード検索」） |
| `PATENT_STRUCTURE_TABLE` | 対象特許（例: 「特許12345678の構成表」） |
| `PATENT_CLEARANCE` | クリアランス対象（例: 「新規発明のクリアランス」） |
| `PATENT_WHITESPACE` | ホワイトスペース探索対象（例: 「新規樹脂の特許ホワイトスペース探索」） |

---

### 2.2 特許検索式作成 AI（PATENT_SEARCH）

#### 2.2.1 現在の処理フロー

```
Frontend
  ↓ POST /threads/:threadId/messages (agentType: PATENT_SEARCH)
  ↓ agentOptions: { searchType: "J_PLATPAT" }
System Server (AgentDispatcher)
  ↓ processPatentSearch()
AI Agent Server
  ↓ POST /patent-search/generate
  ├─ 検索タイプ別プロンプト選択（J_PLATPAT / GOOGLE_PATENTS）
  ├─ Semantic Kernel で Azure OpenAI API 呼び出し
  └─ 検索式を返す
System Server
  ↓ PatentSearchTask を DB に保存
  ↓ Message を DB に保存
Frontend (検索式を表示)
```

#### 2.2.2 移行後の処理フロー

```
Frontend
  ↓ POST /threads/:threadId/messages (agentType: PATENT_SEARCH)
  ↓ agentOptions: { searchType: "J_PLATPAT" }
System Server (AgentDispatcher)
  ↓ processPatentSearch()
AI Agent Server
  ↓ POST /patent-search/generate (ワークフロー管理)
  ├─ リクエスト検証
  ├─ タスク状態管理（PROCESSING）
  ├─ MCP Server 呼び出し
  │   ↓ POST /api/v1/mcp/patent-search/generate
  │   MCP Server
  │   ├─ 検索タイプ別プロンプト選択（J_PLATPAT / GOOGLE_PATENTS）
  │   ├─ Prompt Builder で複雑なプロンプト生成
  │   ├─ Azure OpenAI API 呼び出し
  │   └─ 検索式を返す
  ├─ タスク状態更新（COMPLETED / ERROR）
  ├─ エラーハンドリング
  └─ 検索式を返す
System Server
  ↓ PatentSearchTask を DB に保存
  ↓ Message を DB に保存
Frontend (検索式を表示)
```

#### 2.2.3 機能仕様

**AI Agent Server の責務:**
- リクエスト検証（searchType の検証）
- タスク状態管理（PROCESSING → COMPLETED / ERROR）
- MCP Server への HTTP リクエスト送信
- エラーハンドリング（タイムアウト、リトライ）
- レスポンスの検証とフォーマット

**MCP Server の責務:**
- 検索タイプ別プロンプト管理（J-PlatPat / Google Patents）
- Prompt Builder による複雑なプロンプト生成
- Azure OpenAI API 呼び出し
- 検索式の生成（500 文字以内の制約対応）
- JSON 形式レスポンス + Pydantic 検証

**API 仕様:**

**MCP Server エンドポイント:**
```
POST /api/v1/mcp/patent-search/generate
```

**リクエスト:**
```json
{
  "invention_description": "発明内容の説明テキスト",
  "search_type": "J_PLATPAT"
}
```

**検索タイプ:**
- `J_PLATPAT`: J-PlatPat（日本特許検索）
- `GOOGLE_PATENTS`: Google Patents（グローバル特許検索）
- `PATENT_SQUARE`: PatentSQUARE（企業向け特許検索）

**レスポンス（成功時）:**
```json
{
  "status": "success",
  "message": "検索式を生成しました",
  "search_query": "[バイオマス+生分解性+生物由来]/TX*[プラスチック+樹脂+ポリマー]/TX*[包装+容器+フィルム]/TX",
  "search_type": "J_PLATPAT"
}
```

**レスポンス（エラー時）:**
```json
{
  "message": "検索式の生成に失敗しました",
  "detail": {
    "error_type": "timeout" | "api_error" | "validation_error",
    "error_code": "MCP_PATENT_SEARCH_001"
  }
}
```

**AI Agent Server エンドポイント（既存）:**
```
POST /patent-search/generate
```

**リクエスト:**
```json
{
  "invention_description": "発明内容",
  "search_type": "J_PLATPAT",
  "thread_id": "thread_123",
  "task_id": "task_456"
}
```

**レスポンス:**
```json
{
  "status": "success",
  "message": "検索式を生成しました",
  "search_query": "生成された検索式",
  "search_type": "J_PLATPAT",
  "task_id": "task_456",
  "thread_id": "thread_123"
}
```

#### 2.2.4 プロンプト仕様

**J-PlatPat 検索式生成プロンプトの要件:**
- 500 文字以内の制約
- 主要概念の抽出（素材/機構・作用/用途・対象物/課題など）
- 日本語/英語/略語/表記ゆれ/化学名の適切な整理
- フィールドタグ（/TX, /AB, /CL, /TI, /IP, /FI, /FT）の適切な使用
- 論理演算子（`*` = AND, `+` = OR, `-` = NOT）の使用
- 1大括弧「[ ]」= 1概念の原則

**Google Patents 検索式生成プロンプトの要件:**
- 英語ベースの検索式
- キーワードの適切な選択
- 論理演算子（AND, OR, NOT）の使用
- フィールド指定（title:, abstract:, claims:）の使用

---

### 2.3 特許ワード検索 AI（PATENT_WORD_SEARCH）

#### 2.3.1 現在の処理フロー

**ヒアリング対話方式:**

```
Frontend
  ↓ POST /threads/:threadId/messages (agentType: PATENT_WORD_SEARCH)
System Server (AgentDispatcher)
  ↓ processPatentWordSearch()
AI Agent Server
  ↓ POST /patent-word-search/dialogue (ヒアリング対話)
  ├─ Semantic Kernel で Azure OpenAI API 呼び出し（AI 応答生成）
  ├─ キーワード・カラムマッピング抽出
  ├─ ヒアリング完了判定（AI 判定 + フォールバック）
  ├─ 完了の場合:
  │   ↓ execute_search_in_background()
  │   ├─ BigQuery / PostgreSQL 検索実行
  │   ├─ SSE 進捗通知 → System Server
  │   └─ 検索結果を System Server に送信
  └─ AI 応答を返す
System Server
  ↓ Message を DB に保存
Frontend (AI 応答を表示)
```

**直接検索方式:**

```
Frontend
  ↓ POST /threads/:threadId/messages (agentType: PATENT_WORD_SEARCH)
  ↓ agentOptions: { keywordColumnMappings, keywordMatchMode }
System Server (AgentDispatcher)
  ↓ executePatentWordSearchDirect()
AI Agent Server
  ↓ POST /patent-word-search/search (直接検索)
  ├─ BigQuery / PostgreSQL 検索実行
  ├─ SSE 進捗通知 → System Server
  └─ 検索結果を返す
System Server
  ↓ PatentWordSearchTask を DB に保存
  ↓ Message を DB に保存
Frontend (検索結果を表示)
```

#### 2.3.2 移行後の処理フロー

**ヒアリング対話方式:**

```
Frontend
  ↓ POST /threads/:threadId/messages (agentType: PATENT_WORD_SEARCH)
System Server (AgentDispatcher)
  ↓ processPatentWordSearch()
AI Agent Server
  ↓ POST /patent-word-search/dialogue (ワークフロー管理)
  ├─ タスク状態管理（メモリ内ストア）
  ├─ MCP Server 呼び出し（AI 応答生成）
  │   ↓ POST /api/v1/mcp/patent-word-search/generate-response
  │   MCP Server
  │   ├─ Prompt Builder でヒアリングプロンプト生成
  │   ├─ Azure OpenAI API 呼び出し（AI 応答生成）
  │   ├─ キーワード・カラムマッピング抽出
  │   └─ AI 応答 + キーワード・カラムマッピングを返す
  ├─ MCP Server 呼び出し（ヒアリング完了判定）
  │   ↓ POST /api/v1/mcp/patent-word-search/check-completion
  │   MCP Server
  │   ├─ Azure OpenAI API 呼び出し（AI 判定、JSON レスポンス）
  │   └─ 完了判定結果（is_approved, confidence, reason, method）を返す
  ├─ 完了の場合:
  │   ↓ MCP Server 呼び出し（検索実行）
  │   ↓ POST /api/v1/mcp/patent-word-search/search
  │   MCP Server
  │   ├─ BigQuery / PostgreSQL Adapter 初期化
  │   ├─ データソース切り替え（PATENT_WORD_SEARCH_DATA_SOURCE）
  │   ├─ 検索実行（キーワード・カラムマッピング、フィルタリング）
  │   └─ 検索結果を返す
  │   ↓ AI Agent Server
  │   ├─ SSE 進捗通知 → System Server
  │   └─ 検索結果を System Server に送信
  └─ AI 応答を返す
System Server
  ↓ Message を DB に保存
Frontend (AI 応答を表示)
```

**直接検索方式:**

```
Frontend
  ↓ POST /threads/:threadId/messages (agentType: PATENT_WORD_SEARCH)
  ↓ agentOptions: { keywordColumnMappings, keywordMatchMode, claimDateFrom, claimDateTo, stage }
System Server (AgentDispatcher)
  ↓ executePatentWordSearchDirect()
AI Agent Server
  ↓ POST /patent-word-search/search (ワークフロー管理)
  ├─ タスク状態管理（SEARCHING）
  ├─ MCP Server 呼び出し（検索実行）
  │   ↓ POST /api/v1/mcp/patent-word-search/search
  │   MCP Server
  │   ├─ BigQuery / PostgreSQL Adapter 初期化
  │   ├─ データソース切り替え（PATENT_WORD_SEARCH_DATA_SOURCE）
  │   ├─ 検索実行（キーワード・カラムマッピング、フィルタリング）
  │   └─ 検索結果を返す
  ├─ タスク状態更新（COMPLETED / ERROR）
  ├─ SSE 進捗通知 → System Server
  └─ 検索結果を返す
System Server
  ↓ PatentWordSearchTask を DB に保存
  ↓ Message を DB に保存
Frontend (検索結果を表示)
```

#### 2.3.3 機能仕様

**AI Agent Server の責務:**
- ヒアリング対話処理のワークフロー管理
- タスク状態管理（メモリ内ストア）
- MCP Server への複数回呼び出し（AI 応答生成 → ヒアリング完了判定 → 検索実行）
- SSE 進捗通知（System Server へのコールバック）
- エラーハンドリング（タイムアウト、リトライ）

**MCP Server の責務:**
- Azure OpenAI API 呼び出し（AI 応答生成、ヒアリング完了判定）
- BigQuery / PostgreSQL 検索実行
- キーワード・カラムマッピング抽出
- プロンプト管理（ヒアリング Agent プロンプト）
- データソース切り替えロジック（環境変数 `PATENT_WORD_SEARCH_DATA_SOURCE`）

**API 仕様:**

**MCP Server エンドポイント（AI 応答生成）:**
```
POST /api/v1/mcp/patent-word-search/generate-response
```

**リクエスト:**
```json
{
  "user_message": "アルコールと樹脂を含む特許を検索してください",
  "chat_history": [
    {"role": "user", "content": "過去のユーザーメッセージ"},
    {"role": "assistant", "content": "過去のAI応答"}
  ],
  "current_mappings": [
    {"keyword": "アルコール", "target_columns": null}
  ]
}
```

**レスポンス（成功時）:**
```json
{
  "agent_message": "承知しました。以下のキーワードで検索します：\n- アルコール（請求項）\n- 樹脂（構成要素）\n\n検索を実行してよろしいですか？",
  "keyword_column_mappings": [
    {"keyword": "アルコール", "target_columns": ["claim_text"]},
    {"keyword": "樹脂", "target_columns": ["material_text"]}
  ],
  "status": "success"
}
```

**MCP Server エンドポイント（ヒアリング完了判定）:**
```
POST /api/v1/mcp/patent-word-search/check-completion
```

**リクエスト:**
```json
{
  "user_message": "はい、検索してください"
}
```

**レスポンス（成功時）:**
```json
{
  "is_approved": true,
  "confidence": 0.95,
  "reason": "ユーザーが「検索してください」と明示的に承認",
  "method": "ai"
}
```

**判定方法:**
- `method: "ai"`: Azure OpenAI API による AI 判定（confidence >= 0.7）
- `method: "keyword"`: キーワードマッチによるフォールバック判定

**MCP Server エンドポイント（検索実行）:**
```
POST /api/v1/mcp/patent-word-search/search
```

**リクエスト:**
```json
{
  "keyword_column_mappings": [
    {"keyword": "アルコール", "target_columns": ["claim_text"]},
    {"keyword": "樹脂", "target_columns": ["material_text"]}
  ],
  "keyword_match_mode": "AND",
  "claim_date_from": "2020-01-01",
  "claim_date_to": "2023-12-31",
  "stage": "有効"
}
```

**レスポンス（成功時）:**
```json
{
  "status": "completed",
  "result_count": 150,
  "results": [
    {
      "patent_number": "特許12345678",
      "title": "アルコール含有樹脂組成物",
      "claim_text": "請求項本文...",
      "material_text": "アルコール、樹脂...",
      "claim_date": "2021-05-15",
      "stage": "有効"
    }
  ]
}
```

**検索対象カラム:**
- `material_text`: 構成要素（素材、材料）
- `example_name`: 実施例
- `title`: タイトル（題名、名称）
- `claim_text`: 請求項（クレーム）
- `usage_text`: 使用用途（用途）

**フィルタリング条件:**
- `claim_date_from` / `claim_date_to`: 出願年範囲（YYYY-MM-DD 形式）
- `stage`: 特許ステータス（無効 / 審査中 / 審査請求前 / 有効）

**キーワードマッチモード:**
- `AND`: すべてのキーワードを含む
- `OR`: いずれかのキーワードを含む

**データソース:**
- `bigquery`: BigQuery（`main-design-387806.usage_analysis.bi_data_ver3`）
- `db`: PostgreSQL（`bi_data_ver3` テーブル）

---

## 3. 非機能要件

### 3.1 パフォーマンス要件

| 項目 | 要件 |
|------|------|
| AI Agent Server → MCP Server 呼び出し | タイムアウト: 60 秒 |
| MCP Server → Azure OpenAI API 呼び出し | タイムアウト: 30 秒 |
| BigQuery / PostgreSQL 検索 | タイムアウト: 120 秒 |
| SSE 進捗通知 | リアルタイム（1 秒以内） |
| AI 応答生成 | 95 パーセンタイルで 3 秒以内 |
| 特許検索式生成 | 95 パーセンタイルで 5 秒以内 |
| 特許ワード検索（直接検索） | 95 パーセンタイルで 10 秒以内 |

### 3.2 可用性要件

| 項目 | 要件 |
|------|------|
| AI Agent Server | 99.9% 可用性 |
| MCP Server | 99.9% 可用性 |
| エラー発生時 | リトライ機能（最大 3 回、指数バックオフ） |
| タイムアウト発生時 | ユーザーにエラーメッセージを表示 |
| MCP Server 障害時 | AI Agent Server でエラーハンドリング、ユーザーに通知 |

### 3.3 セキュリティ要件

| 項目 | 要件 |
|------|------|
| AI Agent Server → MCP Server 通信 | HTTP（内部通信）、本番環境では HTTPS 推奨 |
| MCP Server 認証 | IP 制限（`ALLOWED_IPS_STR`）、または JWT 認証 |
| Azure OpenAI API 認証 | API Key または Entra ID 認証 |
| BigQuery 認証 | Service Account Key（JSON ファイル） |
| PostgreSQL 認証 | パスワード認証、または Entra ID 認証 |
| 環境変数管理 | `.env` ファイル（`.gitignore` に追加）、本番環境では Secret Manager 使用 |

### 3.4 テスト要件

| 項目 | 要件 |
|------|------|
| MCP Server テストカバレッジ | 80% 以上（Pytest） |
| AI Agent Server テストカバレッジ | 80% 以上（Pytest） |
| System Server テストカバレッジ | 80% 以上（Vitest） |
| ユニットテスト | 各レイヤー（Usecase / Service / Adapter）ごとにテスト |
| 統合テスト | AI Agent Server → MCP Server の通信テスト |
| E2E テスト | Frontend → System Server → AI Agent Server → MCP Server の全体フロー |

---

## 4. 環境変数

### 4.1 AI Agent Server

**削除する環境変数:**
```bash
# Azure OpenAI 設定（MCP Server に移行）
AZURE_OPENAI_MODEL_DEPLOYMENT_NAME=gpt-5-mini
AZURE_OPENAI_ENDPOINT=https://company-test-key.openai.azure.com/
AZURE_OPENAI_API_KEY=...

# Azure 認証設定（MCP Server に移行）
AZURE_TENANT_ID=...
AZURE_CLIENT_ID=...
AZURE_CLIENT_SECRET=...

# BigQuery 設定（MCP Server に移行）
BIGQUERY_PROJECT_ID=main-design-387806
BIGQUERY_DATASET=usage_analysis
BIGQUERY_TABLE=bi_data_ver3
GOOGLE_APPLICATION_CREDENTIALS=/app/ai-agent-server/credentials/main-design-387806-3c74c0c2745e.json

# PostgreSQL 設定（MCP Server に移行）
DB_HOST=localhost
DB_PORT=8757
DB_NAME=patent-word-search-db
DB_USER=postgres
DB_PASSWORD=postgres
DB_TABLE=bi_data_ver3
AZURE_PG_HOST=patent-word-search-db.postgres.database.azure.com
AZURE_PG_PORT=5432
AZURE_PG_DATABASE=postgres
AZURE_PG_USER=company-ai-agent

# 特許ワード検索データソース（MCP Server に移行）
PATENT_WORD_SEARCH_DATA_SOURCE=db
```

**追加する環境変数:**
```bash
# MCP Server URL（新規）
MCP_SERVER_URL=http://localhost:8030  # 開発環境
# MCP_SERVER_URL=https://mcp-server.a.run.app  # 本番環境
```

**保持する環境変数:**
```bash
# System Server URL（進捗通知用）
SYSTEM_SERVER_URL=http://localhost:3755  # 開発環境
# SYSTEM_SERVER_URL=https://system-server.a.run.app  # 本番環境
```

### 4.2 MCP Server

**追加する環境変数:**
```bash
# BigQuery 設定（AI Agent Server から移行）
BIGQUERY_PROJECT_ID=main-design-387806
BIGQUERY_DATASET=usage_analysis
BIGQUERY_TABLE=bi_data_ver3
GOOGLE_APPLICATION_CREDENTIALS=/app/mcp-server/credentials/main-design-387806-3c74c0c2745e.json

# PostgreSQL 設定（AI Agent Server から移行）
DB_HOST=localhost
DB_PORT=8757
DB_NAME=patent-word-search-db
DB_USER=postgres
DB_PASSWORD=postgres
DB_TABLE=bi_data_ver3

# Azure PostgreSQL（本番環境）
AZURE_PG_HOST=patent-word-search-db.postgres.database.azure.com
AZURE_PG_PORT=5432
AZURE_PG_DATABASE=postgres
AZURE_PG_USER=company-ai-agent

# 特許ワード検索データソース（AI Agent Server から移行）
PATENT_WORD_SEARCH_DATA_SOURCE=db  # "bigquery" または "db"
```

**保持する環境変数:**
```bash
# Azure OpenAI 設定
AZURE_OPENAI_DEPLOYMENT_NAME=gpt-5-mini
AZURE_OPENAI_ENDPOINT=https://company-test-key.openai.azure.com/
AZURE_OPENAI_API_KEY=...
AZURE_OPENAI_EMBEDDING_DEPLOYMENT_NAME=text-embedding-ada-002

# 認証設定
AUTH_METHOD=none  # ip / jwt / api_key / none
ALLOWED_IPS_STR=127.0.0.1,192.168.0.0/16,10.0.0.0/8
TRUST_PROXY_HEADERS=false

# Redis 設定
REDIS_URL=redis://mcp-redis:6379/0

# Azure AI Search / Blob Storage
AZURE_SEARCH_ENDPOINT=https://company-ai-search.search.windows.net
AZURE_SEARCH_API_KEY=...
AZURE_SEARCH_INDEX_NAME=patents-dev
AZURE_STORAGE_CONNECTION_STRING="DefaultEndpointsProtocol=https;..."
AZURE_STORAGE_CONTAINER_NAME=dataset

# Mock 設定（開発環境のみ）
USE_MOCK_DATA=false  # true の場合、Azure OpenAI を呼び出さずに Mock データを返す
```

### 4.3 System Server

**変更なし:**
- 既存の環境変数をそのまま使用

---

## 5. 段階的移行計画

### 5.1 Phase 1: 通常チャット AI（CHAT_AI）

**実装範囲:**
- MCP Server に Chat AI 機能を実装
- AI Agent Server で MCP Server 呼び出しに切り替え
- スレッドタイトル自動生成機能の移行
- テスト実装（ユニットテスト、統合テスト）

**実装期間:** 2 週間

**成果物:**
- MCP Server: `/api/v1/mcp/chat-ai/generate`、`/api/v1/mcp/chat-ai/generate-title` エンドポイント
- AI Agent Server: MCP Server 呼び出しロジック
- テストコード（カバレッジ 80% 以上）
- ドキュメント更新

**リリース方法:**
- Docker Compose で動作確認
- ローカル環境でテスト
- 問題なければ本番環境にデプロイ

### 5.2 Phase 2: 特許検索式作成（PATENT_SEARCH）

**実装範囲:**
- MCP Server に Patent Search 機能を実装
- AI Agent Server で MCP Server 呼び出しに切り替え
- J-PlatPat / Google Patents プロンプトの移行
- テスト実装（ユニットテスト、統合テスト）

**実装期間:** 2 週間

**成果物:**
- MCP Server: `/api/v1/mcp/patent-search/generate` エンドポイント
- AI Agent Server: MCP Server 呼び出しロジック
- テストコード（カバレッジ 80% 以上）
- ドキュメント更新

**リリース方法:**
- Docker Compose で動作確認
- ローカル環境でテスト
- 問題なければ本番環境にデプロイ

### 5.3 Phase 3: 特許ワード検索（PATENT_WORD_SEARCH）

**実装範囲:**
- MCP Server に BigQuery / PostgreSQL 連携機能を追加
- MCP Server に Patent Word Search 機能を実装
- AI Agent Server で MCP Server 呼び出しに切り替え
- ヒアリング対話処理の移行
- テスト実装（ユニットテスト、統合テスト、E2E テスト）

**実装期間:** 3〜4 週間

**成果物:**
- MCP Server: `/api/v1/mcp/patent-word-search/generate-response`、`/api/v1/mcp/patent-word-search/check-completion`、`/api/v1/mcp/patent-word-search/search` エンドポイント
- MCP Server: BigQuery Adapter、PostgreSQL Adapter
- AI Agent Server: MCP Server 呼び出しロジック
- テストコード（カバレッジ 80% 以上）
- ドキュメント更新

**リリース方法:**
- Docker Compose で動作確認
- ローカル環境でテスト
- BigQuery / PostgreSQL 検索の性能テスト
- 問題なければ本番環境にデプロイ

### 5.4 Phase 4: クリーンアップ

**実装範囲:**
- AI Agent Server から Semantic Kernel 依存を削除
- 不要な環境変数を削除
- 不要なコードを削除
- ドキュメント最終更新

**実装期間:** 1 週間

**成果物:**
- AI Agent Server の軽量化
- `pyproject.toml` の更新（Semantic Kernel 削除）
- 環境変数の整理
- ドキュメント最終版

---

## 6. 成功基準

### 6.1 機能的成功基準

- [ ] 3 つの AI Agent が MCP Server で正常に動作
- [ ] 既存機能との互換性を維持（Frontend、System Server に変更なし）
- [ ] SSE 進捗通知が正常に動作（特許ワード検索）
- [ ] BigQuery / PostgreSQL 検索が正常に動作（特許ワード検索）
- [ ] スレッドタイトル自動生成が正常に動作（7 種類の Agent Type 対応）
- [ ] エラーハンドリングが正常に動作（タイムアウト、リトライ、フォールバック）

### 6.2 非機能的成功基準

- [ ] テストカバレッジ 80% 以上（MCP Server、AI Agent Server、System Server）
- [ ] AI Agent Server のレスポンスタイム: 95 パーセンタイルで 3 秒以内（Chat AI）
- [ ] MCP Server のレスポンスタイム: 95 パーセンタイルで 2 秒以内（Chat AI）
- [ ] 特許検索式生成: 95 パーセンタイルで 5 秒以内
- [ ] 特許ワード検索（直接検索）: 95 パーセンタイルで 10 秒以内
- [ ] エラーレート: 1% 以下

### 6.3 運用的成功基準

- [ ] AI Agent Server の依存関係削減（Semantic Kernel 削除）
- [ ] Docker イメージサイズの削減（AI Agent Server: 30% 以上削減目標）
- [ ] ログとモニタリングの統一
- [ ] ドキュメントの完全性（要件定義書、設計書、API 仕様書）
- [ ] 環境変数の整理と文書化

---

## 7. リスクと対策

### 7.1 技術的リスク

| リスク | 影響度 | 発生確率 | 対策 |
|--------|--------|---------|------|
| Semantic Kernel → OpenAI SDK 移行時の互換性問題 | 中 | 中 | 段階的移行、テストの充実、フォールバック機能 |
| BigQuery / PostgreSQL 連携の性能劣化 | 中 | 低 | 性能テスト、インデックス最適化、クエリチューニング |
| MCP Server の障害が全 AI Agent に影響 | 高 | 低 | 監視強化、ヘルスチェック、エラーハンドリング |
| Azure OpenAI API のレート制限 | 中 | 中 | リトライロジック、指数バックオフ、ユーザーへの通知 |
| タイムアウト発生時のユーザー体験悪化 | 中 | 中 | タイムアウト時間の最適化、進捗表示、エラーメッセージの改善 |

### 7.2 運用的リスク

| リスク | 影響度 | 発生確率 | 対策 |
|--------|--------|---------|------|
| 環境変数の設定ミス | 中 | 中 | チェックリスト作成、自動検証スクリプト、デプロイ前確認 |
| ドキュメントの不足 | 低 | 低 | 要件定義書、設計書を事前に作成、レビュー実施 |
| BigQuery 認証情報の漏洩 | 高 | 低 | `.gitignore` に追加、Secret Manager 使用、アクセス権限の最小化 |
| 本番環境での動作確認不足 | 高 | 中 | ステージング環境でのテスト、段階的リリース |

### 7.3 スケジュール的リスク

| リスク | 影響度 | 発生確率 | 対策 |
|--------|--------|---------|------|
| Phase 3 の実装が予定より長引く | 中 | 中 | バッファ期間の確保、優先度の見直し |
| テストカバレッジ達成に時間がかかる | 低 | 低 | テスト駆動開発（TDD）の採用、並行作業 |
| レビューとフィードバックに時間がかかる | 低 | 低 | レビュアーの事前アサイン、レビュー期間の確保 |

---

## 8. 付録

### 8.1 用語集

| 用語 | 説明 |
|------|------|
| **AI Agent Server** | AI エージェントのワークフロー管理を行う API サーバー |
| **MCP Server** | AI エージェントが使用する AI 処理ロジックを提供する API/MCP サーバー |
| **System Server** | システム全体のビジネスロジックを管理する API サーバー |
| **Semantic Kernel** | Microsoft 提供の AI オーケストレーションフレームワーク（重量級） |
| **OpenAI Python SDK** | OpenAI/Azure OpenAI API を呼び出すための軽量 SDK |
| **Clean Architecture** | レイヤー分離によるアーキテクチャパターン（Usecase / Service / Adapter） |
| **Prompt Builder** | プロンプトを動的に生成するためのデザインパターン |
| **SSE（Server-Sent Events）** | サーバーからクライアントへの一方向リアルタイム通信プロトコル |
| **FastAPI-MCP** | FastAPI と Model Context Protocol を統合するライブラリ |

### 8.2 参考資料

- [AI Agent Server コード調査レポート](調査結果)
- [MCP Server アーキテクチャドキュメント](/docs/mcp-server/)
- [FastAPI-MCP 公式ドキュメント](https://github.com/wong2/fastapi-mcp)
- [Azure OpenAI Service ドキュメント](https://learn.microsoft.com/ja-jp/azure/ai-services/openai/)
- [BigQuery Python Client ドキュメント](https://cloud.google.com/python/docs/reference/bigquery/latest)
- [Psycopg3 ドキュメント](https://www.psycopg.org/psycopg3/docs/)
- [Clean Architecture（Robert C. Martin）](https://blog.cleancoder.com/uncle-bob/2012/08/13/the-clean-architecture.html)

### 8.3 関連ドキュメント

- [設計書: AI Agent Server ロジックの MCP Server への移行](/docs/spec-driven-dev/common/migrate-ai-agent-server-logic.md)
- [System Server AgentDispatcher 実装](/system-server/src/services/agentDispatcher.ts)
- [MCP Server 既存ツール実装](/mcp-server/app/api/api_v1/mcp/routers/patent.py)
- [AI Agent Server Chat AI サービス](/ai-agent-server/services/chat_ai.py)
- [AI Agent Server Patent Search サービス](/ai-agent-server/services/patent_search.py)
- [AI Agent Server Patent Word Search サービス](/ai-agent-server/services/patent_word_search_service.py)
