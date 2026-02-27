# キーワード特許クリアランス SSE 化 設計書

- 作成日: 2025-12-24
- 対応要件書: `docs/requirements/patent/keyword-clearance-sse.md`
- 対応チケット: AAA-287

## 1. 概要

### 1.1 目的

キーワード特許クリアランス機能を**同期処理パターン**から**非同期処理パターン（SSE + バックグラウンドジョブ）**に移行し、タイムアウト問題を解消してリアルタイム進捗表示を実現します。

### 1.2 主な機能

- **SSEストリーミング**: Server-Sent Events による進捗配信
- **非同期処理**: fire-and-forget方式による即座の応答
- **2つの動作モード**:
  - **CSVアップロードON（バッチ処理モード）**: ユーザー指定の特許番号リストを並列バッチ処理（バッチサイズ20件、最大並列3～5バッチ）
  - **CSVアップロードOFF（ベクトル検索モード）**: MCP Serverが類似特許を自動検索して一括分析（最大1000件）
- **リアルタイム進捗更新**: バッチ完了ごとの進捗率表示（バッチ処理モード）
- **タイムアウト無制限**: 30分以上の処理にも対応

### 1.3 処理フロー概要

**非同期処理パターン（SSE + バックグラウンドジョブ）**:

#### モード1: CSVアップロードON（バッチ処理モード）

```
1. ユーザーがキーワード情報を入力、対象特許番号リストのCSVファイルをアップロード
2. System Server が CSV をパースして特許番号リストを抽出
3. System Server が即座に "処理を開始しました" メッセージを返却（ノンブロッキング）
4. バックグラウンドジョブが AI Agent Server に SSE ストリーミングリクエスト（use_target_patents=true）
5. AI Agent Server が MCP Server の keyword-clearance() を並列バッチ処理で呼び出し
   - バッチサイズ: 20件
   - 最大並列数: 3～5バッチ
   - タイムアウト: なし（SSE対応）
6. 進行状況をリアルタイムで SSE イベントとして配信
   - connected: 接続確立
   - batch_start: バッチ処理開始
   - batch_progress: 進捗更新（バッチ完了ごと）
   - complete: 全処理完了
   - error: エラー発生
7. System Server が SSE イベントを受信し、DB に保存
8. 完了時に AI メッセージを自動生成
9. Frontend が対比表・評価リストをテーブル形式で表示
```

#### モード2: CSVアップロードOFF（ベクトル検索モード）

```
1. ユーザーがキーワード情報を入力（対象特許番号CSVはアップロードしない）
2. System Server が即座に "処理を開始しました" メッセージを返却（ノンブロッキング）
3. バックグラウンドジョブが AI Agent Server に SSE ストリーミングリクエスト（use_target_patents=false）
4. AI Agent Server が MCP Server の keyword-clearance() を呼び出し（target_patent_numbers=None）
5. MCP Server がベクトル検索で類似特許を自動抽出（最大1000件）
   - キーワード階層からクエリ生成（base, top_concept, bottom_concept, synonym）
   - Azure OpenAI Embedding + Azure AI Search で検索
   - 検索結果をそのまま分析対象に使用（バッチ処理なし）
6. 進行状況をリアルタイムで SSE イベントとして配信
   - connected: 接続確立
   - vector_search_start: ベクトル検索開始
   - complete: 検索・分析完了
   - error: エラー発生
7. System Server が SSE イベントを受信し、DB に保存
8. 完了時に AI メッセージを自動生成
9. Frontend が対比表・評価リストをテーブル形式で表示
```

**タイムアウト設定**:

- System Server → AI Agent Server（SSE）: headersTimeout=10分、bodyTimeout=無制限
- AI Agent Server → MCP Server: 30分（バッチ処理全体）
- 30分以上の処理にも対応可能（SSEストリーミング継続）

---

## 2. アーキテクチャ設計

### 2.1 システム構成

```
┌─────────────┐
│   Frontend  │ (React/Vite)
│             │ - AI Agent選択UI
│             │ - キーワード入力フォーム
│             │ - 特許番号CSVアップロード
│             │ - 対比表・評価リスト表示
│             │ - リアルタイム進捗表示（SSE）
└──────┬──────┘
       │ REST API（即座に応答）
       ↓
┌─────────────┐
│   System    │ (Node.js/Hono)
│   Server    │ - API Gateway
│             │ - Thread/Message管理
│             │ - タスク管理（KeywordClearanceTask）
│             │ - バックグラウンドジョブ実行
│             │ - SSE イベントハンドリング
└──────┬──────┘
       │ SSE Streaming (非同期)
       ↓
┌─────────────┐
│ AI Agent    │ (Python/FastAPI)
│   Server    │ - Keyword Clearance AI Agent
│             │ - MCP Server呼び出し（並列バッチ処理）
│             │ - SSE 進捗配信
└──────┬──────┘
       │ REST API（並列実行）
       ↓
┌─────────────┐
│ MCP Server  │ (Python/FastAPI)
│             │ - keyword-clearance() ツール
│             │ - キーワードベース特許分析
│             │ - JSON形式で結果返却
└─────────────┘
```

### 2.2 設計原則

- **統合 API 方式の採用**: Thread 内マルチ AI Agent 対応の統合メッセージ API を使用
- **AgentDispatcher パターン**: `agentType` に基づいて適切な AI Agent に処理を振り分け
- **非同期処理パターン**: SSE + バックグラウンドジョブによる長時間処理対応
  - ~~同期処理パターン~~（旧実装）→ 非同期処理に移行
  - Patent Clearance（v2.0）と同様の SSE ストリーミングパターンを採用
  - タイムアウト制限なし（30分以上の処理にも対応）
- **関数型プログラミング**: サービス層は関数型で実装
- **MCP Server 活用**: 既存の `keyword-clearance()` ツールをそのまま利用
- **並列バッチ処理**: 大量特許を効率的に処理（バッチサイズ20件、最大並列3～5バッチ）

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

#### キーワード特許クリアランス実行フロー（非同期処理パターン）

```md
1. User: UI 上で「キーワード特許クリアランス」AI Agent を選択
2. User: キーワード情報を入力（記載名、カテゴリー、キーワード、重要度）
3. User: 対象特許番号リストの CSV ファイルをアップロード（必須）
4. Frontend: CSV ファイルを読み込み、特許番号リストをパース
5. Frontend → System Server: POST /api/threads/:threadId/messages
   {
     content: "キーワード特許クリアランス分析をお願いします",
     agentType: "KEYWORD_CLEARANCE",
     agentOptions: {
       keywords: [
         {
           title: "記載名",
           category: "MOLECULAR_STRUCTURE",
           keyword: {
             base: "ベースキーワード",
             topConcept: ["上位概念1", "上位概念2"],
             bottomConcept: ["下位概念1", "下位概念2"],
             synonym: ["同義語1", "同義語2"]
           },
           importance: 0.8
         }
       ],
       targetPatentNumbers: ["JP2021-123456", "JP2020-987654"]
     }
   }

6. System Server (AgentDispatcher):
   - ユーザーメッセージを DB に保存
   - KeywordClearanceTask を作成（status: PROCESSING）
   - executeKeywordClearanceBackground() をバックグラウンドで起動（fire-and-forget）
   - 即座に "処理を開始しました" メッセージを返却（ノンブロッキング）

7. Frontend:
   - "処理を開始しました" メッセージを表示
   - （バックグラウンド処理が継続中）

8. System Server (Background Job):
   - AI Agent Server に SSE ストリーミングリクエスト: POST /keyword-clearance/execute-stream
   - Undici Agent 使用（headersTimeout: 10分、bodyTimeout: 無制限）

9. AI Agent Server:
   - SSE 接続確立、"connected" イベント送信
   - バッチ処理開始（バッチサイズ20件、最大並列3～5バッチ）
   - "batch_start" イベント送信
   - 各バッチを並列実行:
     - MCP Server の /api/v1/mcp/patent/keyword-clearance を呼び出し
     - バッチ完了ごとに "batch_progress" イベント送信（進捗率付き）

10. MCP Server（各バッチで並列実行）:
    - 各対象特許をキーワードベースで分析（Azure OpenAI 利用）
    - 一致可能性を算出
    - 対比表データ（summaryTable）と評価リスト（claimEvaluations）を生成（JSON形式）
    - レスポンス返却

11. AI Agent Server:
    - 全バッチ完了後、"complete" イベント送信
    - 結果データ（summaryTable, claimEvaluations, totalPatents, matchCount, uncertainCount, mismatchCount）を含む

12. System Server (SSE Event Handler):
    - "connected": ログ出力
    - "batch_start": ログ出力
    - "batch_progress": ログ出力（進捗率表示）
    - "complete":
      - KeywordClearanceTask を更新（status: COMPLETED、結果データ保存）
      - saveKeywordClearanceTaskDetails() で詳細データを KeywordClearanceTaskDetail に保存
      - createKeywordClearanceAIMessage() で AI 完了メッセージを自動生成
    - "error": エラーハンドリング

13. Frontend:
    - AI 完了メッセージを表示
    - 対比表（サマリー表）をテーブル形式で表示
    - 請求項・構成要件ごとの評価リストを表示
    - 統計情報を表示（総特許数、○/△/×の件数）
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

    Note over User,MCPServer: キーワード特許クリアランス実行フロー（非同期処理）

    User->>Frontend: 1. AI Agent選択「キーワード特許クリアランス」
    User->>Frontend: 2. キーワード情報入力<br/>3. 特許番号CSVファイルアップロード
    Frontend->>Frontend: 4. CSVファイルをパース<br/>特許番号リスト抽出
    Frontend->>SystemServer: 5. POST /api/threads/:threadId/messages<br/>{content, agentType: KEYWORD_CLEARANCE,<br/>agentOptions: {keywords, targetPatentNumbers}}

    SystemServer->>SystemServer: 6. ユーザーメッセージをDB保存<br/>KeywordClearanceTask作成（PROCESSING）
    SystemServer->>BgJob: 7. executeKeywordClearanceBackground()<br/>起動（fire-and-forget）

    SystemServer-->>Frontend: 8. 即座に応答<br/>"処理を開始しました"（ノンブロッキング）

    Frontend-->>User: 9. 開始メッセージ表示

    Note over BgJob,MCPServer: バックグラウンド処理（SSE ストリーミング）

    BgJob->>AIServer: 10. POST /keyword-clearance/execute-stream<br/>（SSE接続、Undici Agent使用）

    AIServer-->>BgJob: 11. SSE: "connected" イベント

    AIServer->>AIServer: 12. バッチ処理開始<br/>（バッチサイズ20件、最大並列3～5）

    AIServer-->>BgJob: 13. SSE: "batch_start" イベント

    loop 各バッチ（並列実行）
        AIServer->>MCPServer: 14. POST /api/v1/mcp/patent/keyword-clearance<br/>（バッチごと）
        MCPServer->>MCPServer: 15. キーワードベースで各特許を分析<br/>（Azure OpenAI利用）
        MCPServer-->>AIServer: 16. バッチ結果返却
        AIServer-->>BgJob: 17. SSE: "batch_progress" イベント<br/>（進捗率付き）
        BgJob->>SystemServer: 18. ログ出力（進捗率）
    end

    AIServer-->>BgJob: 19. SSE: "complete" イベント<br/>{summaryTable, claimEvaluations, totalPatents, matchCount}

    BgJob->>SystemServer: 20. KeywordClearanceTask更新<br/>（status: COMPLETED、結果保存）
    BgJob->>SystemServer: 21. saveKeywordClearanceTaskDetails()<br/>（詳細データ保存）
    BgJob->>SystemServer: 22. createKeywordClearanceAIMessage()<br/>（AI完了メッセージ自動生成）

    Note over Frontend,User: Frontend ポーリングまたは WebSocket で結果取得

    Frontend->>SystemServer: 23. GET /api/threads/:threadId/messages
    SystemServer-->>Frontend: 24. AI完了メッセージ返却
    Frontend->>Frontend: 25. 対比表・評価リスト表示<br/>統計情報表示
    Frontend-->>User: 26. 結果表示
```

---

## 4. データモデル設計

### 4.1 KeywordClearanceTask (PostgreSQL)

**既存モデル**: そのまま使用（変更なし）

```prisma
/* キーワード特許クリアランスのステータス */
enum KeywordClearanceStatus {
  PROCESSING  // 処理中
  COMPLETED   // 完了
  ERROR       // エラー
}

/* キーワード特許クリアランスタスク */
model KeywordClearanceTask {
  keywordClearanceTaskId String @id @default(uuid(7))
  threadId String
  userId String
  taskId String @unique

  // 入力データ
  keywords Json  // キーワード情報のリスト（JSON形式）
  targetPatentNumbers String[]  // クリアランス対象特許番号リスト
  csvFileName String?  // アップロードされたCSVファイル名（オプション）

  // ステータス
  status KeywordClearanceStatus @default(PROCESSING)

  // 分析結果
  summaryTable Json?  // 対比表（サマリー表）データ（JSON形式）
  claimEvaluations Json?  // 請求項・構成要件ごとの評価リスト（JSON形式）
  totalPatents Int?  // 分析した特許の総数
  matchCount Int?  // 一致可能性あり（○）の特許数
  uncertainCount Int?  // 不確実（△）の特許数
  mismatchCount Int?  // 不一致（×）の特許数

  // エラー情報
  errorMessage String?
  errorDetails String?

  // 処理時間
  processingTimeMs Int?

  // タイムスタンプ
  createdAt DateTime @default(now())
  updatedAt DateTime @updatedAt

  @@map("keyword_clearance_task")

  // Relation関係
  thread Thread @relation(fields: [threadId], references: [threadId], onDelete: Cascade)
  user User @relation(fields: [userId], references: [userId], onDelete: Cascade)

  @@index([threadId])
  @@index([userId])
  @@index([status])
}
```

### 4.2 KeywordClearanceTaskDetail (PostgreSQL)

**既存モデル**: そのまま使用（変更なし）

```prisma
/* キーワード特許クリアランスタスクの詳細情報 */
model KeywordClearanceTaskDetail {
  keywordClearanceTaskDetailId String @id @default(uuid(7))
  keywordClearanceTaskId String
  comparisonId String @unique  // 対比表ID（comparison_table_idとして使用）

  // 対比表データ
  comparisonTableData Json  // 対比表の詳細データ（JSON形式）

  // タイムスタンプ
  createdAt DateTime @default(now())
  updatedAt DateTime @updatedAt

  @@map("keyword_clearance_task_detail")

  // Relation関係
  keywordClearanceTask KeywordClearanceTask @relation(fields: [keywordClearanceTaskId], references: [keywordClearanceTaskId], onDelete: Cascade)

  @@index([keywordClearanceTaskId])
  @@index([comparisonId])
}
```

---

## 5. API 設計

### 5.1 System Server API

#### 5.1.1 統合メッセージ API（メイン）

**Endpoint**: `POST /api/threads/:threadId/messages`

**Request Body**:

```typescript
interface SendMessageRequest {
  content: string; // ユーザーメッセージ
  agentType: AIAgentType; // "KEYWORD_CLEARANCE"
  agentOptions?: {
    keywords?: KeywordClearance[]; // キーワード情報のリスト
    targetPatentNumbers?: string[]; // 対象特許番号リスト（CSVからパース、必須）
    csvFileName?: string; // CSVファイル名（オプション）
  };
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

#### 5.1.2 AgentDispatcher の Keyword Clearance 処理（更新）

**実装**: `system-server/src/services/agentDispatcher.ts`

**変更点**: 同期処理 → 非同期処理（fire-and-forget）

```typescript
case AIAgentType.KEYWORD_CLEARANCE:
  return await this.processKeywordClearance(
    threadId,
    userId,
    content,
    options?.keywords,
    options?.targetPatentNumbers
  );

private async processKeywordClearance(
  threadId: string,
  userId: string,
  content: string,
  keywords?: KeywordClearance[],
  targetPatentNumbers?: string[]
): Promise<AgentProcessResult> {
  try {
    if (!keywords || keywords.length === 0) {
      throw new Error("キーワード情報が指定されていません");
    }
    if (!targetPatentNumbers || targetPatentNumbers.length === 0) {
      throw new Error("対象特許番号リストが指定されていません");
    }

    // KeywordClearanceTaskを作成
    const taskId = generateTaskId();
    const task = await globalPrisma.keywordClearanceTask.create({
      data: {
        threadId,
        userId,
        taskId,
        keywords: keywords as Prisma.InputJsonValue,
        targetPatentNumbers,
        status: "PROCESSING",
      },
    });

    // バックグラウンドジョブ起動（fire-and-forget）
    executeKeywordClearanceBackground(
      threadId,
      userId,
      taskId,
      keywords,
      targetPatentNumbers
    ).catch((error) => {
      console.error("Keyword Clearance background job error:", error);
    });

    // 即座に応答を返す
    return {
      aiResponse: "キーワード特許クリアランス分析を開始しました。進行状況はリアルタイムで更新されます。",
      taskId,
      status: "processing",
    };
  } catch (error) {
    console.error("Keyword Clearance処理エラー:", error);
    throw new Error(
      `キーワード特許クリアランス処理に失敗しました: ${
        error instanceof Error ? error.message : "Unknown error"
      }`
    );
  }
}
```

#### 5.1.3 バックグラウンドジョブ実装（新規）

**実装**: `system-server/src/services/keywordClearance.ts`

**関数**: `executeKeywordClearanceBackground()`

```typescript
import { Agent } from "undici";

export const executeKeywordClearanceBackground = async (
  threadId: string,
  userId: string,
  taskId: string,
  keywords: KeywordClearance[],
  targetPatentNumbers: string[]
): Promise<void> => {
  try {
    // タスクをDBから取得
    const task = await globalPrisma.keywordClearanceTask.findUnique({
      where: { taskId },
    });
    if (!task) {
      throw new Error(`KeywordClearanceTask not found: ${taskId}`);
    }

    // AI Agent ServerのSSE APIを呼び出し
    const agent = new Agent({
      headersTimeout: 600000, // 10分（レスポンスヘッダー受信まで）
      bodyTimeout: 0, // 無制限（SSE必須）
    });

    const response = await fetch(
      `${AI_AGENT_SERVER_URL}/keyword-clearance/execute-stream`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          task_id: taskId,
          thread_id: threadId,
          user_id: userId,
          keywords,
          target_patent_numbers: targetPatentNumbers,
          temperature: 0.1,
        }),
        // @ts-expect-error
        dispatcher: agent,
      }
    );

    if (!response.ok) {
      throw new Error(`API call failed: ${response.status}`);
    }

    // SSEストリーム読み取り
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });

      // "data: {json}\n\n" 形式をパース
      const lines = buffer.split("\n\n");
      buffer = lines.pop() || "";

      for (const line of lines) {
        if (!line.trim() || !line.startsWith("data: ")) continue;

        const eventData = JSON.parse(line.substring(6));
        await handleKeywordClearanceProgressEvent(task, eventData);
      }
    }
  } catch (error) {
    console.error("Keyword Clearance background execution error:", error);
    // エラーステータスに更新
    await globalPrisma.keywordClearanceTask.update({
      where: { taskId },
      data: { status: "ERROR", errorMessage: String(error) },
    });
    throw error;
  }
};
```

#### 5.1.4 SSEイベントハンドラー（新規）

**実装**: `system-server/src/services/keywordClearance.ts`

**関数**: `handleKeywordClearanceProgressEvent()`

```typescript
const handleKeywordClearanceProgressEvent = async (
  task: KeywordClearanceTask,
  event: any
): Promise<void> => {
  switch (event.type) {
    case "connected":
      console.log(`[Keyword Clearance] SSE接続確立: ${task.threadId}`);
      // 進捗通知（オプション）
      break;

    case "batch_start":
      console.log(
        `[Keyword Clearance] バッチ処理開始: ${event.batch_info.batch_count}バッチ`
      );
      // 進捗通知（オプション）
      break;

    case "batch_progress":
      console.log(
        `[Keyword Clearance] バッチ進捗: ${event.progress_percentage}%`
      );
      // 進捗通知（オプション）
      break;

    case "complete":
      const result = event.result;

      // DB更新（COMPLETED）
      await globalPrisma.keywordClearanceTask.update({
        where: { keywordClearanceTaskId: task.keywordClearanceTaskId },
        data: {
          status: "COMPLETED",
          summaryTable: result.summaryTable as Prisma.InputJsonValue,
          claimEvaluations: result.claimEvaluations as Prisma.InputJsonValue,
          totalPatents: result.totalPatents,
          matchCount: result.matchCount,
          uncertainCount: result.uncertainCount,
          mismatchCount: result.mismatchCount,
        },
      });

      // KeywordClearanceTaskDetail保存（特許ごと）
      await saveKeywordClearanceTaskDetails(
        task.keywordClearanceTaskId,
        result.summaryTable
      );

      // AIメッセージ自動生成
      await createKeywordClearanceAIMessage(task.threadId, task.taskId, {
        totalPatents: result.totalPatents,
        matchCount: result.matchCount,
        uncertainCount: result.uncertainCount,
        mismatchCount: result.mismatchCount,
      });

      console.log(`[Keyword Clearance] 完了: ${task.taskId}`);
      break;

    case "error":
      // エラーステータスに更新
      await globalPrisma.keywordClearanceTask.update({
        where: { keywordClearanceTaskId: task.keywordClearanceTaskId },
        data: { status: "ERROR", errorMessage: event.error },
      });
      console.error(`[Keyword Clearance] エラー: ${event.error}`);
      break;
  }
};
```

### 5.2 AI Agent Server API

#### 5.2.1 キーワード特許クリアランス実行（SSEストリーミング）【新規】

**Endpoint**: `POST /keyword-clearance/execute-stream`

**Request Body**:

```python
class KeywordClearanceRequest(BaseModel):
    task_id: str
    thread_id: str
    user_id: str
    keywords: list[KeywordClearanceSchema]  # キーワード情報のリスト
    target_patent_numbers: list[str]  # 対象特許番号リスト（use_target_patents=Trueの場合のみ使用）
    use_target_patents: bool = True  # CSVアップロードON/OFF（True: CSV使用、False: ベクトル検索）
    temperature: float = 0.1  # 温度パラメータ
```

**パラメータ詳細**:

- `use_target_patents=True`（CSVアップロードON）: `target_patent_numbers` で指定された特許を並列バッチ処理
- `use_target_patents=False`（CSVアップロードOFF）: MCP Server がベクトル検索で類似特許を自動抽出して一括分析

**Response**: SSE（Server-Sent Events）ストリーミング

```
Content-Type: text/event-stream

data: {"type": "connected", "message": "キーワード特許クリアランス分析を開始します", "task_id": "...", "thread_id": "..."}

data: {"type": "batch_start", "message": "バッチ処理を開始します（対象: 100件、バッチ: 5回）", "batch_info": {"total_patents": 100, "batch_size": 20, "batch_count": 5}}

data: {"type": "batch_progress", "batch_index": 0, "completed_count": 1, "total_count": 5, "progress_percentage": 20, "processed_patents": 20}

data: {"type": "batch_progress", "batch_index": 1, "completed_count": 2, "total_count": 5, "progress_percentage": 40, "processed_patents": 40}

...

data: {"type": "complete", "message": "分析が完了しました（分析: 100件）", "result": {"summaryTable": [...], "claimEvaluations": [...], "totalPatents": 100, "matchCount": 15, "uncertainCount": 30, "mismatchCount": 55}}
```

**SSE イベントタイプ**:

- `connected`: 接続確立
- `batch_start`: バッチ処理開始（CSVアップロードONの場合のみ）
- `batch_progress`: バッチ進捗更新（CSVアップロードONの場合のみ）
- `vector_search_start`: ベクトル検索開始（CSVアップロードOFFの場合のみ）
- `complete`: 全処理完了（結果データ含む）
- `error`: エラー発生

**タイムアウト設定**: なし（SSE により制限なく処理継続）

#### 5.2.2 SSEストリーミング実装

**実装**: `ai-agent-server/services/keyword_clearance_service.py`

**関数**: `execute_keyword_clearance_stream()`

実装の詳細はPatent Clearance（v2.0）の`execute_clearance_stream()`を参考に実装します。

主要な実装ポイント:
- バッチ処理設定: `BATCH_SIZE = 20`, `MAX_CONCURRENT_BATCHES = 3～5`
- セマフォによる並列制御: `asyncio.Semaphore(MAX_CONCURRENT_BATCHES)`
- 進捗ロック: `progress_lock = asyncio.Lock()` でスレッドセーフな進捗管理
- SSEイベント: connected, batch_start, batch_progress, complete, error
- エラーハンドリング: `asyncio.gather(*batch_tasks, return_exceptions=True)`

#### 5.2.3 API Route実装

**実装**: `ai-agent-server/api/routes/keyword_clearance.py`

```python
@router.post("/execute-stream")
async def execute_keyword_clearance_stream(request: KeywordClearanceRequest):
    """SSEストリーミングエンドポイント"""
    async def event_generator():
        try:
            async for event in execute_keyword_clearance_stream(
                task_id=request.task_id,
                thread_id=request.thread_id,
                user_id=request.user_id,
                keywords=request.keywords,
                target_patent_numbers=request.target_patent_numbers,
                temperature=request.temperature,
            ):
                # SSE形式: data: {json}\n\n
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
        except Exception as e:
            logger.error(f"Stream execution error: {e}")
            error_event = {
                "type": "error",
                "message": f"エラー: {str(e)}",
                "task_id": request.task_id,
            }
            yield f"data: {json.dumps(error_event, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # nginxバッファリング無効化
        },
    )
```

### 5.3 MCP Server API（既存）

**Endpoint**: `POST /api/v1/mcp/patent/keyword-clearance`

**Note**: この API は既に MCP Server に実装済みです。変更なし。

---

## 6. エラーハンドリング

### 6.1 エラー種別と対応

#### 6.1.1 タイムアウトエラー【非同期処理で解消】

**エラーコード**: `KEYWORD_CLEARANCE_TIMEOUT`

**原因**: ~~対象特許数が多すぎる、分析処理に時間がかかりすぎる~~

**対応**（2025-12-24 改善）:

- **非同期処理パターン導入により実質的にタイムアウトなし**
  - SSE ストリーミングにより 30 分以上の処理にも対応
  - バックグラウンドジョブによりユーザーは即座に応答を受け取る
  - ~~タイムアウト設定（30分）~~ → 廃止
- **段階的タイムアウト設定**:
  - System Server → AI Agent Server（SSE）: headersTimeout=10分、bodyTimeout=無制限
  - AI Agent Server → MCP Server: 30分（バッチ処理全体）
- **エラー時の対応**:
  - SSE "error" イベントで通知
  - KeywordClearanceTask の status を ERROR に更新
  - エラーメッセージを DB に保存
- **新しいユーザーへの通知**: "キーワード特許クリアランス分析を開始しました。進行状況はリアルタイムで更新されます。"

#### 6.1.2 SSE接続エラー

**エラーコード**: `SSE_CONNECTION_ERROR`

**原因**: SSE接続の確立に失敗、ネットワークエラー

**対応**:

- リトライ処理（最大3回）
- ユーザーへの通知: "処理の開始中にエラーが発生しました。時間をおいて再度お試しください。"

#### 6.1.3 バッチ処理エラー

**エラーコード**: `BATCH_PROCESSING_ERROR`

**原因**: 一部のバッチで処理エラーが発生

**対応**:

- エラーログ出力
- 他のバッチは処理継続
- 完了イベントでは成功したバッチの結果のみ返却
- エラー詳細をDB保存

---

## 7. 実装タスク

### Phase 1: AI Agent Server実装（SSEストリーミング）

**優先度**: 最高

#### 1.1 サービス層実装

- [ ] `services/keyword_clearance_service.py` 更新
  - `execute_keyword_clearance_stream()` 関数（SSE Generator）
  - `process_keyword_clearance_batch_stream()` 関数（バッチ処理）
  - バッチ処理設定（`BATCH_SIZE=20`, `MAX_CONCURRENT_BATCHES=3~5`）
  - セマフォと進捗ロックによる並列制御
  - SSEイベント定義（connected, batch_start, batch_progress, complete, error）

#### 1.2 API Route実装

- [ ] `api/routes/keyword_clearance.py` 更新
  - `/execute-stream` エンドポイント追加
  - `StreamingResponse` with `text/event-stream`
  - `X-Accel-Buffering: no` ヘッダー

**成果物**: AI Agent Server SSE実装一式、ユニットテスト

---

### Phase 2: System Server実装（バックグラウンドジョブ）

**優先度**: 最高

#### 2.1 サービス層実装

- [ ] `src/services/keywordClearance.ts` 更新
  - `executeKeywordClearanceBackground()` 関数（新規）
  - `handleKeywordClearanceProgressEvent()` イベントハンドラー（新規）
  - Undici Agent設定（`headersTimeout: 600000, bodyTimeout: 0`）
  - SSEストリーム読み取りロジック
  - DB更新（KeywordClearanceTask, KeywordClearanceTaskDetail）
  - AIメッセージ自動生成

#### 2.2 AgentDispatcher更新

- [ ] `src/services/agentDispatcher.ts` 更新
  - `processKeywordClearance()` メソッドを非同期処理に変更
  - fire-and-forget方式で `executeKeywordClearanceBackground()` 起動
  - 即座に "処理を開始しました" メッセージを返却

**成果物**: System Server SSE実装一式、統合テスト

---

### Phase 3: テスト・ドキュメント

**優先度**: 中

- [ ] AI Agent Server ユニットテスト
- [ ] System Server 統合テスト
- [ ] E2E テスト
- [ ] `CLAUDE.md` 更新（キーワードクリアランスの非同期処理パターンを記載）

**成果物**: テストコード一式、ドキュメント

---

## 8. まとめ

本設計書では、キーワード特許クリアランス機能の**同期処理パターン**から**非同期処理パターン（SSE + バックグラウンドジョブ）**への移行の詳細設計を定義しました。

### 8.1 主要な設計ポイント

1. **非同期処理パターン**: fire-and-forget方式による即座の応答
2. **SSEストリーミング**: リアルタイム進捗配信
3. **バッチ処理**: 並列バッチ処理（バッチサイズ20件、最大並列3～5バッチ）
4. **タイムアウト無制限**: bodyTimeout=0によるSSE対応
5. **既存実装との一貫性**: 通常の特許クリアランス（v2.0）と同じアーキテクチャ

### 8.2 実装の優先順位

1. **Phase 1**: AI Agent Server実装（SSEストリーミング）（最高優先度）
2. **Phase 2**: System Server実装（バックグラウンドジョブ）（最高優先度）
3. **Phase 3**: テスト・ドキュメント（中優先度）

### 8.3 成功基準

- ✅ 200件以上の特許処理でもタイムアウトしない
- ✅ バッチごとの進捗率がリアルタイムで表示される
- ✅ ユーザーは即座に「処理開始」フィードバックを得られる
- ✅ エラー発生時も途中結果が保持される
- ✅ 既存の通常の特許クリアランス（v2.0）と一貫したアーキテクチャ
- ✅ SSEイベントハンドラーが正しく動作する
- ✅ KeywordClearanceTaskとKeywordClearanceTaskDetailにデータが正しく保存される
- ✅ AIメッセージが自動生成される

この設計に基づいて段階的に実装を進めることで、統合 API 方式に準拠し、タイムアウト問題を解消した高品質なキーワード特許クリアランス AI Agent 機能を実現します。

---

## 9. 付録

### 9.1 参考資料

- **要件書**: `docs/requirements/patent/keyword-clearance-sse.md`
- **通常の特許クリアランス（v2.0）**:
  - 設計書: `docs/spec-driven-dev/patent/patent-clearance.md`
  - AI Agent Server: `ai-agent-server/services/patent_clearance_service.py` - `execute_clearance_stream()`
  - System Server: `system-server/src/services/patentClearance.ts` - `executePatentClearanceBackground()`
- **ホワイトスペース探索**:
  - 設計書: `docs/spec-driven-dev/patent/patent-white-space-search.md`
  - AI Agent Server: `ai-agent-server/services/patent_whitespace_service.py`
- **既存のキーワードクリアランス実装**:
  - 設計書: `docs/spec-driven-dev/patent/keyword-clearance.md`（同期処理パターン）
  - AI Agent Server: `ai-agent-server/services/keyword_clearance_service.py`
  - System Server: `system-server/src/services/keywordClearance.ts`

### 9.2 用語集

- **SSE（Server-Sent Events）**: サーバーからクライアントへ一方向のリアルタイム通信を行うHTTP技術
- **fire-and-forget**: 処理を起動してすぐに制御を返す非同期処理パターン
- **Undici Agent**: Node.jsのHTTPクライアント、headersTimeoutとbodyTimeoutを設定可能
- **bodyTimeout: 0**: SSEストリーミングで必須、パケット間の遅延でタイムアウトしないようにする
- **バッチ処理**: 大量データを小さなバッチに分割して並列処理する手法

### 9.3 改訂履歴

| バージョン | 日付       | 変更内容                                                      | 担当者      |
| ---------- | ---------- | ------------------------------------------------------------- | ----------- |
| 1.0        | 2025-12-24 | 初版作成 - キーワードクリアランスのSSE化設計 | Claude Code |
| 1.1        | 2025-12-24 | ベクトル検索モード対応追加 - CSVアップロードON/OFF両対応、`use_target_patents`パラメータ追加、`vector_search_start`イベント追加 | Claude Code |
