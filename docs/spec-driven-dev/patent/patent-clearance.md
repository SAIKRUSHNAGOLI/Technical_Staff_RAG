# 特許クリアランス（対比表チェック CSV 作成）AI Agent 機能 設計書

## 1. 概要

### 1.1 目的

発明製品の説明と対象特許を比較し、特許一致可能性を分析する AI Agent 機能を提供します。
AI Agent は MCP Server の `clearance()` 機能を利用して、対比表を CSV 形式で生成し、テーブル表示します。

### 1.2 主な機能

- **特許クリアランス分析**: 発明製品の説明テキストと対象特許番号リストを比較
- **一致可能性評価**: 各特許の一致可能性（0-100）を算出
- **対比表 CSV 生成**: 分析結果を CSV 形式で出力
- **テーブル表示**: 結果を見やすいテーブル形式でフロントエンドに表示
- **非同期処理**: SSE（Server-Sent Events）+ バックグラウンドジョブによる長時間処理対応
- **リアルタイム進捗更新**: バッチ処理の進行状況をリアルタイムで表示

### 1.3 処理フロー概要

**非同期処理パターン（2025-12-18 実装）**:

```
1. ユーザーが発明製品の説明テキストを入力し、対象特許番号リストのCSVファイルをアップロード
2. System Server が CSV をパースして特許番号リストを抽出
3. System Server が即座に "処理を開始しました" メッセージを返却（ノンブロッキング）
4. バックグラウンドジョブが AI Agent Server に SSE ストリーミングリクエスト
5. AI Agent Server が MCP Server の clearance() を並列バッチ処理で呼び出し
   - バッチサイズ: 20件
   - 最大並列数: 3バッチ
   - タイムアウト: なし（SSE対応）
6. 進行状況をリアルタイムで SSE イベントとして配信
   - connected: 接続確立
   - batch_start: バッチ処理開始
   - batch_progress: 進捗更新（バッチ完了ごと）
   - complete: 全処理完了
   - error: エラー発生
7. System Server が SSE イベントを受信し、DB に保存
8. 完了時に AI メッセージを自動生成
9. Frontend が対比表をテーブル形式で表示
```

**タイムアウト設定**:

- System Server → AI Agent Server（SSE）: headersTimeout=10分、bodyTimeout=無制限
- AI Agent Server → MCP Server: 30分（バッチ処理全体）
- 30分以上の処理にも対応可能（SSEストリーミング継続）
```

---

## 2. アーキテクチャ設計

### 2.1 システム構成

```
┌─────────────┐
│   Frontend  │ (React/Vite)
│             │ - AI Agent選択UI
│             │ - 入力フォーム（構成表、特許番号CSVアップロード）
│             │ - 対比表テーブル表示
│             │ - リアルタイム進捗表示（SSE）
└──────┬──────┘
       │ REST API（即座に応答）
       ↓
┌─────────────┐
│   System    │ (Node.js/Hono)
│   Server    │ - API Gateway
│             │ - Thread/Message管理
│             │ - タスク管理（PatentClearanceTask）
│             │ - バックグラウンドジョブ実行
│             │ - SSE イベントハンドリング
└──────┬──────┘
       │ SSE Streaming (非同期)
       ↓
┌─────────────┐
│ AI Agent    │ (Python/FastAPI)
│   Server    │ - Patent Clearance AI Agent
│             │ - MCP Server呼び出し（並列バッチ処理）
│             │ - SSE 進捗配信
└──────┬──────┘
       │ REST API（並列実行）
       ↓
┌─────────────┐
│ MCP Server  │ (Python/FastAPI)
│             │ - clearance() ツール
│             │ - 特許一致可能性分析
│             │ - CSV生成（Base64エンコード）
└─────────────┘
```

### 2.2 設計原則

- **統合 API 方式の採用**: Thread 内マルチ AI Agent 対応の統合メッセージ API を使用
- **AgentDispatcher パターン**: `agentType` に基づいて適切な AI Agent に処理を振り分け
- **非同期処理パターン**: SSE + バックグラウンドジョブによる長時間処理対応（2025-12-18 変更）
  - ~~同期処理パターン~~（旧実装）→ 非同期処理に移行
  - Patent Whitespace と同様の SSE ストリーミングパターンを採用
  - タイムアウト制限なし（30分以上の処理にも対応）
- **関数型プログラミング**: サービス層は関数型で実装
- **MCP Server 活用**: 既存の `clearance()` ツールをそのまま利用
- **並列バッチ処理**: 大量特許を効率的に処理（バッチサイズ20件、最大並列3バッチ）

---

## 3. システムフロー

### 3.1 全体フロー

```
[User] → [Frontend] → [System Server] → [AI Agent Server] → [MCP Server]
                            ↓
                    [PostgreSQL]
                    (タスク状態管理)
```

### 3.2 詳細シーケンス

#### 特許クリアランス実行フロー（非同期処理パターン）

```md
1. User: UI 上で「特許クリアランス」AI Agent を選択
2. User: 発明製品の説明テキストを入力
3. User: 対象特許番号リストの CSV ファイルをアップロード（必須）
4. Frontend: CSV ファイルを読み込み、特許番号リストをパース
5. Frontend → System Server: POST /api/threads/:threadId/messages
   {
     content: "特許クリアランス分析をお願いします",
     agentType: "PATENT_CLEARANCE",
     agentOptions: {
       inventionClaims: "発明製品の説明テキスト...",
       targetPatentNumbers: ["JP2021-123456", "JP2020-987654"], // CSV からパースした特許番号リスト
       csvFileName: "patent_list.csv" // アップロードされた CSV ファイル名
     }
   }

6. System Server (AgentDispatcher):
   - ユーザーメッセージを DB に保存
   - PatentClearanceTask を作成（status: PROCESSING）
   - executePatentClearanceBackground() をバックグラウンドで起動（fire-and-forget）
   - 即座に "処理を開始しました" メッセージを返却（ノンブロッキング）

7. Frontend:
   - "処理を開始しました" メッセージを表示
   - （バックグラウンド処理が継続中）

8. System Server (Background Job):
   - AI Agent Server に SSE ストリーミングリクエスト: POST /patent-clearance/execute-stream
   - Undici Agent 使用（headersTimeout: 10分、bodyTimeout: 無制限）

9. AI Agent Server:
   - SSE 接続確立、"connected" イベント送信
   - バッチ処理開始（バッチサイズ20件、最大並列3バッチ）
   - "batch_start" イベント送信
   - 各バッチを並列実行:
     - MCP Server の /api/v1/mcp/patent/clearance を呼び出し
     - バッチ完了ごとに "batch_progress" イベント送信（進捗率付き）

10. MCP Server（各バッチで並列実行）:
    - 各対象特許を分析（Azure OpenAI 利用）
    - 一致可能性を算出
    - 対比表 CSV を生成（Base64 エンコード）
    - レスポンス返却

11. AI Agent Server:
    - 全バッチ完了後、"complete" イベント送信
    - 結果データ（csvContent, totalPatents, highRiskCount, analysisResults）を含む

12. System Server (SSE Event Handler):
    - "connected": ログ出力
    - "batch_start": ログ出力
    - "batch_progress": ログ出力（進捗率表示）
    - "complete":
      - PatentClearanceTask を更新（status: COMPLETED、結果データ保存）
      - saveClearanceTaskDetails() で詳細データを PatentClearanceTaskDetail に保存
      - createClearanceAIMessage() で AI 完了メッセージを自動生成
    - "error": エラーハンドリング

13. Frontend:
    - AI 完了メッセージを表示
    - 対比表 CSV をデコードしてテーブル形式で表示
    - 統計情報を表示（総特許数、高一致性特許数）
```

**処理時間の目安**:
- 20件: 約5分
- 50件: 約10-15分
- 100件: 約20-30分
- 200件以上: 30分以上（SSE により制限なし）

### 3.3 シーケンス図（非同期処理パターン）

```mermaid
sequenceDiagram
    actor User
    participant Frontend
    participant SystemServer as System Server<br/>(AgentDispatcher)
    participant BgJob as Background Job
    participant AIServer as AI Agent Server
    participant MCPServer as MCP Server

    Note over User,MCPServer: 特許クリアランス実行フロー（非同期処理）

    User->>Frontend: 1. AI Agent選択「特許クリアランス」
    User->>Frontend: 2. 構成表テキスト入力<br/>3. 特許番号CSVファイルアップロード（必須）
    Frontend->>Frontend: 4. CSVファイルをパース<br/>特許番号リスト抽出
    Frontend->>SystemServer: 5. POST /api/threads/:threadId/messages<br/>{content, agentType: PATENT_CLEARANCE,<br/>agentOptions: {inventionClaims, targetPatentNumbers}}

    SystemServer->>SystemServer: 6. ユーザーメッセージをDB保存<br/>PatentClearanceTask作成（PROCESSING）
    SystemServer->>BgJob: 7. executePatentClearanceBackground()<br/>起動（fire-and-forget）

    SystemServer-->>Frontend: 8. 即座に応答<br/>"処理を開始しました"（ノンブロッキング）

    Frontend-->>User: 9. 開始メッセージ表示

    Note over BgJob,MCPServer: バックグラウンド処理（SSE ストリーミング）

    BgJob->>AIServer: 10. POST /patent-clearance/execute-stream<br/>（SSE接続、Undici Agent使用）

    AIServer-->>BgJob: 11. SSE: "connected" イベント

    AIServer->>AIServer: 12. バッチ処理開始<br/>（バッチサイズ20件、最大並列3）

    AIServer-->>BgJob: 13. SSE: "batch_start" イベント

    loop 各バッチ（並列実行）
        AIServer->>MCPServer: 14. POST /api/v1/mcp/patent/clearance<br/>（バッチごと）
        MCPServer->>MCPServer: 15. 各特許を分析<br/>（Azure OpenAI利用）
        MCPServer-->>AIServer: 16. バッチ結果返却
        AIServer-->>BgJob: 17. SSE: "batch_progress" イベント<br/>（進捗率付き）
        BgJob->>SystemServer: 18. ログ出力（進捗率）
    end

    AIServer-->>BgJob: 19. SSE: "complete" イベント<br/>{csvContent, totalPatents, highRiskCount, analysisResults}

    BgJob->>SystemServer: 20. PatentClearanceTask更新<br/>（status: COMPLETED、結果保存）
    BgJob->>SystemServer: 21. saveClearanceTaskDetails()<br/>（詳細データ保存）
    BgJob->>SystemServer: 22. createClearanceAIMessage()<br/>（AI完了メッセージ自動生成）

    Note over Frontend,User: Frontend ポーリングまたは WebSocket で結果取得

    Frontend->>SystemServer: 23. GET /api/threads/:threadId/messages
    SystemServer-->>Frontend: 24. AI完了メッセージ返却
    Frontend->>Frontend: 25. CSV Base64デコード<br/>テーブル表示
    Frontend-->>User: 26. 対比表テーブル表示<br/>統計情報表示
```

---

## 4. データモデル設計

### 4.1 PatentClearanceTask (PostgreSQL)

```prisma
/* 特許クリアランスのステータス */
enum PatentClearanceStatus {
  PROCESSING  // 処理中
  COMPLETED   // 完了
  ERROR       // エラー
}

/* 特許クリアランスタスク */
model PatentClearanceTask {
  patentClearanceTaskId String @id @default(uuid(7)) // UUID v7を指定する。
  threadId String // スレッドを特定するための外部キー
  userId String // ユーザーを特定するための外部キー
  taskId String @unique // AI Agent Serverから送信されるタスクID

  // 入力データ
  inventionClaims String // 発明製品の説明テキスト
  targetPatentNumbers String[] // クリアランス対象特許番号リスト
  csvFileName String? // アップロードされたCSVファイル名（オプション）

  // ステータス
  status PatentClearanceStatus @default(PROCESSING) // タスクのステータス

  // 分析結果
  csvContent String? // Base64エンコードされたCSVファイル
  totalPatents Int? // 分析した特許の総数
  highRiskCount Int? // 高一致性特許の数（スコア70以上）
  analysisResults Json? // 詳細な分析結果データ (JSON形式)

  // エラー情報
  errorMessage String? // エラーメッセージ
  errorDetails String? // エラー詳細

  // 処理時間
  processingTimeMs Int? // 処理時間（ミリ秒）

  // タイムスタンプ
  createdAt DateTime @default(now())
  updatedAt DateTime @updatedAt @default(now())

  @@map("patent_clearance_task") // テーブル名を指定する。

  // Relation関係
  thread Thread @relation(fields: [threadId], references: [threadId], onDelete: Cascade) // Thread:PatentClearanceTask = 1:N の関係を持つ。
  user User @relation(fields: [userId], references: [userId], onDelete: Cascade) // User:PatentClearanceTask = 1:N の関係を持つ。

  @@index([threadId])
  @@index([userId])
  @@index([status])
}
```

### 4.2 対比表 CSV 構造

**CSV 形式**:

```csv
特許番号,特許名,一致可能性,要約,Google Patents URL
JP2021-123456,高強度樹脂組成物,85,本発明と類似の構成要素を含む,https://patents.google.com/patent/JP2021123456
JP2020-987654,耐熱性ポリマー,45,一部構成要素が重複,https://patents.google.com/patent/JP2020987654
```

**フィールド説明**:

- **特許番号**: 特許番号（例: JP2021-123456）
- **特許名**: 発明の名称
- **一致可能性**: 0-100 のスコア（70 以上が高リスク）
- **要約**: 一致可能性の要約説明
- **Google Patents URL**: Google Patents へのリンク

### 4.3 分析結果データ構造

```typescript
interface PatentClearanceResult {
  // 基本情報
  taskId: string;
  status: "completed" | "error";

  // CSV データ
  csvContent: string; // Base64エンコード

  // 統計情報
  totalPatents: number; // 分析した特許の総数
  highRiskCount: number; // 高一致性特許の数

  // 詳細な分析結果（オプション）
  analysisResults?: {
    patentNumber: string;
    patentTitle: string;
    infringementScore: number;
    summary: string;
    googlePatentsUrl: string;
  }[];
}
```

---

## 5. API 設計

### 5.1 System Server API（統合 API 方式）

#### 5.1.1 統合メッセージ API（メイン）

**Endpoint**: `POST /api/threads/:threadId/messages`

**Request Body**:

```typescript
interface SendMessageRequest {
  content: string; // ユーザーメッセージ
  agentType: AIAgentType; // "PATENT_CLEARANCE"
  agentOptions?: {
    inventionClaims?: string; // 発明製品の説明テキスト
    targetPatentNumbers?: string[]; // 対象特許番号リスト（CSVからパースして抽出、必須）
    csvFileName?: string; // アップロードされたCSVファイル名（オプション）
  };
}

enum AIAgentType {
  CHAT_AI = "CHAT_AI",
  DEEP_RESEARCH = "DEEP_RESEARCH",
  PATENT_SEARCH = "PATENT_SEARCH",
  PATENT_WORD_SEARCH = "PATENT_WORD_SEARCH",
  PATENT_STRUCTURE_TABLE = "PATENT_STRUCTURE_TABLE",
  PATENT_CLEARANCE = "PATENT_CLEARANCE", // 追加
}
```

**Response**:

```typescript
interface SendMessageResponse {
  userMessage: MessageRes; // 保存されたユーザーメッセージ
  aiMessage?: MessageRes; // AI の即座の応答
  taskId?: string; // タスク ID
  status: "completed" | "processing" | "error";
}
```

#### 5.1.2 AgentDispatcher の Patent Clearance 処理

**実装**: `system-server/src/services/agentDispatcher.ts`

```typescript
case AIAgentType.PATENT_CLEARANCE:
  return await this.processPatentClearance(
    threadId,
    userId,
    content,
    options?.inventionClaims,
    options?.targetPatentNumbers
  );

private async processPatentClearance(
  threadId: string,
  userId: string,
  content: string,
  inventionClaims?: string,
  targetPatentNumbers?: string[]
): Promise<AgentProcessResult> {
  try {
    if (!inventionClaims || !targetPatentNumbers || targetPatentNumbers.length === 0) {
      throw new Error("発明製品の説明または対象特許番号リストが指定されていません");
    }

    // 特許クリアランス処理を実行（同期処理）
    const result = await executePatentClearance(
      threadId,
      userId,
      inventionClaims,
      targetPatentNumbers
    );

    return {
      aiResponse: result.message,
      taskId: result.taskId,
      status: result.status,
    };
  } catch (error) {
    console.error("Patent Clearance処理エラー:", error);
    throw new Error(
      `特許クリアランス処理に失敗しました: ${
        error instanceof Error ? error.message : "Unknown error"
      }`
    );
  }
}
```

### 5.2 AI Agent Server API

#### 5.2.1 特許クリアランス実行（SSE ストリーミング）【推奨】

**Endpoint**: `POST /patent-clearance/execute-stream`

**Request Body**:

```python
class PatentClearanceRequest(BaseModel):
    task_id: str
    thread_id: str
    user_id: str
    invention_claims: str  # 発明製品の説明テキスト
    target_patent_numbers: list[str]  # 対象特許番号リスト
    use_target_patents: bool = True  # 対象特許を使用するかどうか
    temperature: float = 0.1  # 温度パラメータ
```

**Response**: SSE（Server-Sent Events）ストリーミング

```
Content-Type: text/event-stream

data: {"type": "connected", "message": "特許クリアランス分析を開始します", "task_id": "..."}

data: {"type": "batch_start", "message": "バッチ処理を開始します", "batch_count": 5}

data: {"type": "batch_progress", "batch_index": 0, "completed_count": 1, "total_count": 5, "progress_percentage": 20}

data: {"type": "batch_progress", "batch_index": 1, "completed_count": 2, "total_count": 5, "progress_percentage": 40}

...

data: {"type": "complete", "result": {"csvContent": "...", "totalPatents": 100, "highRiskCount": 15, "analysisResults": {...}}}
```

**SSE イベントタイプ**:

- `connected`: 接続確立
- `batch_start`: バッチ処理開始
- `batch_progress`: バッチ進捗更新
- `complete`: 全処理完了（結果データ含む）
- `error`: エラー発生

**タイムアウト設定**: なし（SSE により制限なく処理継続）

#### 5.2.2 特許クリアランス実行（同期処理）【非推奨・互換性維持用】

**Endpoint**: `POST /patent-clearance/execute`

**注意**: この同期処理エンドポイントは互換性維持のため残されていますが、タイムアウトリスクがあるため非推奨です。新規実装では `/execute-stream` を使用してください。

**Request Body**:

```python
class PatentClearanceRequest(BaseModel):
    task_id: str
    thread_id: str
    user_id: str
    invention_claims: str  # 発明製品の説明テキスト
    target_patent_numbers: list[str]  # 対象特許番号リスト
    temperature: float = 0.1  # 温度パラメータ
```

**Response**:

```python
class PatentClearanceResponse(BaseModel):
    status: str  # "completed" | "error"
    message: str
    task_id: str
    thread_id: str
    csv_content: str | None = None  # Base64エンコードされたCSV
    total_patents: int | None = None
    high_risk_count: int | None = None
    error_message: str | None = None
```

**タイムアウト**: 30分（Undici Agent 設定、AI Agent Server 側も 30分）

### 5.3 MCP Server API（既存）

#### 5.3.1 特許クリアランス分析

**Endpoint**: `POST /api/v1/mcp/patent/clearance`

**Request Body**:

```python
class ClearanceRequest(BaseModel):
    invention_claims: str  # 発明製品の請求項（構成表）
    target_patent_numbers: list[str]  # 対象特許番号リスト
    temperature: float = 0.1  # 温度パラメータ
```

**Response**:

```python
class ClearanceResponse(BaseModel):
    csv_content: str  # Base64エンコードされたCSV
    total_patents: int  # 分析した特許の総数
    high_risk_count: int  # 高一致性特許の数
```

**Note**: この API は既に MCP Server に実装済みです。

**実装の詳細** (2025-10-27 更新):

MCP Server の `clearance()` ツールは、**patent-db（PostgreSQL）** を参照して特許データを取得します。

**データ取得の優先順位**:

1. **Redis キャッシュ**: 過去に取得した特許データをキャッシュから取得（高速）
2. **patent-db（PostgreSQL）**: キャッシュミス時に特許データベースから取得
   - テーブル: `patents`, `patent_claims`, `patent_claim_items`
   - データ: 273 件の特許シードデータが利用可能
   - 検索: `patent_number` または `patent_code` で検索（ハイフン有無両対応）
3. **フォールバックデータ**: データベースに該当特許がない場合、最小限のプレースホルダーデータを返す

**実装箇所**:

- `mcp-server/app/api/infra/repositories/mcp/patent/clearance_repository.py`
  - `_fetch_target_patents()`: 特許データ取得メソッド
  - `_fetch_from_database()`: patent-db からのデータ取得ロジック

**特許データ構造**:

- `patent_number`: 特許番号
- `title`: 発明の名称
- `summary`: 全体の概要（`abstract` フィールドとして使用）
- `claims`: 特許請求項の全文（複数請求項を結合）

---

## 6. UI 設計

### 6.1 AI Agent 選択 UI

**場所**: `frontend/src/components/pages/talk-room/parts/agent-selector/`

**追加項目**:

```typescript
<SelectItem value="PATENT_CLEARANCE">⚖️ 特許クリアランス</SelectItem>
```

**Enum 更新**: `frontend/src/types/enum/AIAgentType.ts`

```typescript
export enum AIAgentType {
  CHAT_AI = "CHAT_AI",
  DEEP_RESEARCH = "DEEP_RESEARCH",
  PATENT_SEARCH = "PATENT_SEARCH",
  PATENT_WORD_SEARCH = "PATENT_WORD_SEARCH",
  PATENT_STRUCTURE_TABLE = "PATENT_STRUCTURE_TABLE",
  PATENT_CLEARANCE = "PATENT_CLEARANCE", // 追加
}

export const AI_AGENT_TYPE_LABELS: Record<AIAgentType, string> = {
  // ... 既存のラベル ...
  [AIAgentType.PATENT_CLEARANCE]: "⚖️ 特許クリアランス",
};
```

### 6.2 入力フォーム UI

**場所**: `frontend/src/components/pages/talk-room/parts/patent-clearance-input/`

**主要機能**:

- 発明製品の説明テキスト入力（Textarea、必須）
- **対象特許番号リストの CSV ファイルアップロード（必須）**
  - CSV フォーマット: 1 列目に特許番号を記載（ヘッダー行あり/なし両対応）
  - サンプル CSV 形式: `特許番号` または `patent_number` をヘッダーとして使用
  - パース処理: Frontend で CSV を読み込み、特許番号リストを抽出
  - バリデーション: 特許番号形式チェック（JP/US/EP/WO など）
- クリアランス分析実行ボタン

**CSV ファイル例**:

```csv
特許番号
JP2021-123456
JP2020-987654
US2019-234567
```

または

```csv
patent_number
JP2021-123456
JP2020-987654
US2019-234567
```

### 6.3 対比表テーブル表示コンポーネント

**場所**: `frontend/src/components/pages/talk-room/parts/patent-clearance-result-table/`

**主要機能**:

- 対比表テーブル表示（特許番号、特許名、一致可能性、要約、リンク）
- 一致可能性バッジ（色分け: 70 以上=赤、40-69=黄、39 以下=緑）
- 統計情報バッジ（総特許数、高一致性特許数）
- CSV ダウンロードボタン

---

## 7. エラーハンドリング

### 7.1 エラー種別と対応

#### 7.1.1 MCP Server 接続エラー

**エラーコード**: `MCP_SERVER_CONNECTION_ERROR`

**原因**: MCP Server への接続失敗、ネットワークエラー、タイムアウト

**対応**:

- リトライ処理（最大 3 回）
- タイムアウト設定（5 分）
- ユーザーへの通知: "特許クリアランス分析中にエラーが発生しました。時間をおいて再度お試しください。"

#### 7.1.2 特許番号不正エラー

**エラーコード**: `INVALID_PATENT_NUMBER`

**原因**: 特許番号の形式が不正、存在しない特許番号

**対応**:

- 特許番号のバリデーション（正規表現チェック）
- ユーザーへの通知: "不正な特許番号形式が含まれています: JP2021-XXXXX。正しい形式（例: JP2021-123456）で入力してください。"

#### 7.1.3 タイムアウトエラー【非同期処理で解消】

**エラーコード**: `CLEARANCE_TIMEOUT`

**原因**: ~~対象特許数が多すぎる、分析処理に時間がかかりすぎる~~

**対応**（2025-12-18 改善）:

- **非同期処理パターン導入により実質的にタイムアウトなし**
  - SSE ストリーミングにより 30 分以上の処理にも対応
  - バックグラウンドジョブによりユーザーは即座に応答を受け取る
  - ~~タイムアウト設定（5 分）~~ → 廃止
- **段階的タイムアウト設定**:
  - System Server → AI Agent Server（SSE）: headersTimeout=10 分、bodyTimeout=無制限
  - AI Agent Server → MCP Server: 30 分（バッチ処理全体）
- **エラー時の対応**:
  - SSE "error" イベントで通知
  - PatentClearanceTask の status を ERROR に更新
  - エラーメッセージを DB に保存
- ~~ユーザーへの通知: "分析がタイムアウトしました。対象特許数を減らしてお試しください（推奨: 20 件以下）"~~
- **新しいユーザーへの通知**: "特許クリアランス分析を開始しました。処理の進行状況はリアルタイムで更新されます。"

#### 7.1.4 構成表テキスト不足エラー

**エラーコード**: `INSUFFICIENT_CLAIMS_TEXT`

**原因**: 発明製品の説明テキストが短すぎる、必要な情報が不足

**対応**:

- テキスト長のバリデーション（最低 50 文字）
- ユーザーへの通知: "発明製品の説明が短すぎます。構成要素や請求項を詳しく記載してください。"

#### 7.1.5 CSV ファイル未アップロードエラー

**エラーコード**: `CSV_FILE_REQUIRED`

**原因**: 対象特許番号リストの CSV ファイルがアップロードされていない

**対応**:

- Frontend でのバリデーション: CSV ファイルが選択されていない場合、実行ボタンを無効化
- ユーザーへの通知: "対象特許番号リストの CSV ファイルをアップロードしてください。"

#### 7.1.6 CSV パースエラー

**エラーコード**: `CSV_PARSE_ERROR`

**原因**: CSV ファイルの形式が不正、パースに失敗

**対応**:

```typescript
try {
  const parsedData = parseCSV(csvContent);
  const patentNumbers = extractPatentNumbers(parsedData);
} catch (error) {
  logger.error(`CSV parse error: ${error}`);
  showError(
    "CSV ファイルのパースに失敗しました。" +
      "正しい形式（1 列目に特許番号）で作成されているか確認してください。"
  );
}
```

**ユーザーへの通知**:

```
「CSV ファイルのパースに失敗しました。
正しい形式（1 列目に特許番号）で作成されているか確認してください。

正しいフォーマット例:
特許番号
JP2021-123456
JP2020-987654」
```

#### 7.1.7 CSV 内特許番号不正エラー

**エラーコード**: `INVALID_PATENT_NUMBER_IN_CSV`

**原因**: CSV ファイル内に不正な形式の特許番号が含まれる

**対応**:

```typescript
const invalidNumbers: string[] = [];
const validNumbers: string[] = [];

for (const number of patentNumbers) {
  if (validatePatentNumber(number)) {
    validNumbers.push(number);
  } else {
    invalidNumbers.push(number);
  }
}

if (invalidNumbers.length > 0) {
  showWarning(
    `以下の特許番号は不正な形式のためスキップされました:\n${invalidNumbers.join(
      ", "
    )}\n\n` + `有効な特許番号: ${validNumbers.length}件`
  );
}
```

**ユーザーへの通知**:

```
「以下の特許番号は不正な形式のためスキップされました:
ABC-123, XYZ-456

有効な特許番号: 5件

このまま分析を続行しますか？」
```

---

## 8. 実装タスク

### Phase 1: データベース設計・マイグレーション

**優先度**: 最高

- [ ] Prisma スキーマに `PatentClearanceTask` モデル追加
- [ ] `PatentClearanceStatus` enum 追加
- [ ] マイグレーションファイル作成・実行
- [ ] User/Thread とのリレーション設定

**成果物**: `system-server/src/vendors/prisma/schema.prisma` (更新)、マイグレーションファイル

---

### Phase 2: AI Agent Server 実装

**優先度**: 最高

#### 2.1 サービス層実装

- [ ] `services/patent_clearance_service.py` 作成
  - タスク管理関数（`create_task`, `get_task`, `update_task_status`）
  - MCP Server 呼び出し関数（`call_mcp_clearance`）
  - クリアランス実行関数（`execute_clearance_analysis`）

#### 2.2 API 実装

- [ ] `api/routes/patent_clearance.py` 作成
  - `POST /patent-clearance/execute` エンドポイント
  - `GET /patent-clearance/tasks/{task_id}` エンドポイント

#### 2.3 スキーマ定義

- [ ] `scheme/req/patent_clearance_request.py` 作成
- [ ] `scheme/res/patent_clearance_response.py` 作成

**成果物**: AI Agent Server 実装一式、ユニットテスト

---

### Phase 3: System Server 実装（統合 API 対応）

**優先度**: 高

#### 3.1 AgentDispatcher 拡張

- [ ] `src/services/agentDispatcher.ts` 更新
  - `processPatentClearance()` メソッド追加
  - `AIAgentType.PATENT_CLEARANCE` case 追加

#### 3.2 サービス層実装

- [ ] `src/services/patentClearance.ts` 作成
  - `executePatentClearance()` 関数（同期処理）
  - AI Agent Server 呼び出し関数
  - タスク結果取得関数

#### 3.3 型定義

- [ ] `src/types/enum/AIAgentType.ts` 更新
- [ ] `src/types/entity/PatentClearanceTask.ts` 作成
- [ ] `src/types/enum/PatentClearanceStatus.ts` 作成

**成果物**: AgentDispatcher 拡張、Patent Clearance サービス層実装、統合テスト

---

### Phase 4: Frontend 実装

**優先度**: 高

#### 4.1 型定義

- [ ] `src/types/enum/AIAgentType.ts` 更新
- [ ] `src/types/entity/PatentClearanceTask.ts` 作成

#### 4.2 コンポーネント実装

- [ ] `src/components/pages/talk-room/parts/agent-selector/index.tsx` 更新
- [ ] `src/components/pages/talk-room/parts/patent-clearance-input/index.tsx` 作成
  - CSV ファイルアップロード機能
  - CSV パース処理（特許番号リスト抽出）
  - バリデーション（特許番号形式チェック）
  - エラーハンドリング（CSV パースエラー、不正な特許番号）
- [ ] `src/components/pages/talk-room/parts/patent-clearance-result-table/index.tsx` 作成

#### 4.3 CSV パース処理実装

- [ ] `src/utils/csvParser.ts` 作成
  - `parseCSV(content: string)` 関数
  - `extractPatentNumbers(data: any[][])` 関数
  - `validatePatentNumber(number: string)` 関数

**成果物**: Frontend 統合 API 対応、コンポーネントテスト

---

### Phase 5: テスト・ドキュメント

**優先度**: 中

- [ ] AI Agent Server ユニットテスト
- [ ] System Server 統合テスト
- [ ] E2E テスト
- [ ] `CLAUDE.md` 更新

**成果物**: テストコード一式、ドキュメント

---

## 9. まとめ

本設計書では、特許クリアランス（対比表チェック CSV 作成）AI Agent 機能の詳細設計を定義しました。

### 9.1 主要な設計ポイント

1. **統合 API 方式の採用**: Thread 内マルチ AI Agent 対応
2. **AgentDispatcher パターン**: `agentType` ベースの処理振り分け
3. **同期処理パターン**: 特許構成表作成と同様の同期処理
4. **MCP Server 活用**: 既存の `clearance()` ツールをそのまま利用
5. **堅牢性**: エラーハンドリングとリトライ機構
6. **拡張性**: 将来の機能拡張を考慮した設計

### 9.2 実装の優先順位

1. **Phase 1-2**: データベース・AI Agent Server (最高優先度)
2. **Phase 3-4**: System Server・Frontend (高優先度)
3. **Phase 5**: テスト・ドキュメント (中優先度)

### 9.3 成功基準

- ✅ 統合 API（`POST /api/threads/:threadId/messages`）で特許クリアランスを実行できる
- ✅ 1 つの Thread 内で Deep Research と特許クリアランスを切り替えて使用できる
- ✅ ユーザーが発明製品の説明を入力できる
- ✅ **ユーザーが対象特許番号リストの CSV ファイルをアップロードできる（必須）**
- ✅ **Frontend で CSV ファイルをパースし、特許番号リストを抽出できる**
- ✅ **CSV 内の不正な特許番号を検出し、ユーザーに通知できる**
- ✅ MCP Server から対比表 CSV を取得できる
- ✅ 対比表がテーブル形式で見やすく表示される
- ✅ 一致可能性が適切に算出・表示される
- ✅ エラーが適切にハンドリングされ、ユーザーに通知される（CSV 関連エラーを含む）
- ✅ AgentDispatcher による処理振り分けが正しく動作する
- ✅ 既存の AI Agent 機能と共存できる

この設計に基づいて段階的に実装を進めることで、統合 API 方式に準拠した高品質な特許クリアランス AI Agent 機能を実現します。

---

## 10. 付録

### 10.1 参考資料

- **要件書**: `docs/requirements/patent/patent-clearance.md`
- **特許ワード検索設計書**: `docs/spec-driven-dev/patent/patent-word-search.md`
- **特許構成表作成実装**: `system-server/src/services/patentStructureTable.ts`
- **MCP Server 実装**: `mcp-server/app/api/api_v1/mcp/routers/patent.py`

### 10.2 用語集

- **特許クリアランス**: 発明製品が既存特許を侵害していないかを調査・確認する作業
- **対比表**: 発明製品の構成要素と既存特許の請求項を比較した表
- **一致可能性**: 特許侵害のリスクを示すスコア（0-100、70 以上が高リスク）
- **構成表**: 発明製品の構成要素や請求項を記載したテキスト
- **AgentDispatcher**: AI Agent のタイプに基づいて適切なサービスに処理を振り分けるパターン

### 10.3 改訂履歴

| バージョン | 日付       | 変更内容                                                      | 担当者      |
| ---------- | ---------- | ------------------------------------------------------------- | ----------- |
| 1.0        | 2025-10-17 | 初版作成                                                      | Claude Code |
| 1.1        | 2025-10-17 | 特許番号リスト入力を CSV ファイルアップロード必須に変更       | Claude Code |
|            |            | - CSV パース処理追加                                          |             |
|            |            | - CSV 関連のエラーハンドリング追加（3 種類）                  |             |
|            |            | - データモデルに csvFileName フィールド追加                   |             |
|            |            | - シーケンス図・フロー図を CSV 必須に更新                     |             |
|            |            | - Frontend 実装タスクに CSV パース処理を追加                  |             |
| 1.2        | 2025-10-27 | MCP Server の patent-db 統合を追加                            | Claude Code |
|            |            | - clearance_repository.py を patent-db 参照に変更             |             |
|            |            | - データ取得優先順位: キャッシュ → patent-db → フォールバック |             |
|            |            | - 273 件の特許シードデータが利用可能                          |             |
|            |            | - clearance_di.py にデータベースセッション依存性注入追加      |             |
| 2.0        | 2025-12-18 | **非同期処理パターンへの移行（メジャーアップデート）**        | Claude Code |
|            |            | - ~~同期処理パターン~~ → SSE + バックグラウンドジョブに移行   |             |
|            |            | - タイムアウト問題を解決（30 分以上の処理にも対応）           |             |
|            |            | - Undici Agent 導入（headersTimeout/bodyTimeout 設定）        |             |
|            |            | - AI Agent Server に `/execute-stream` エンドポイント追加     |             |
|            |            | - System Server に `executePatentClearanceBackground()` 追加  |             |
|            |            | - SSE イベントハンドラー実装（5 種類のイベント）              |             |
|            |            | - 並列バッチ処理（バッチサイズ 20 件、最大並列 3 バッチ）     |             |
|            |            | - リアルタイム進捗更新機能追加                                |             |
|            |            | - Patent Whitespace と同様のアーキテクチャに統一              |             |
|            |            | - シーケンス図・フロー図を非同期処理に全面更新                |             |
|            |            | - エラーハンドリング改善（SSE "error" イベント対応）          |             |
