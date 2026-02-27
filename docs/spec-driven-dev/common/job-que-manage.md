# Job/Queue管理機能 設計書

## 1. 概要

### 1.1 目的

Acompany ODC AI Agent Application に Job/Queue 管理機能を導入し、以下を実現します：

1. **非同期バックグラウンドタスクの永続化**
   - Redis + BullMQ によるタスクの永続化
   - サーバー再起動時でもタスクを継続可能

2. **水平スケーラビリティの実現**
   - 複数の AI Agent Server インスタンスで同じタスクキューを共有
   - ロードバランサーによる負荷分散

3. **信頼性の向上**
   - 自動リトライ処理による一時的な障害からの復旧
   - タスクキャンセル機能

4. **運用性の向上**
   - タスクの優先度制御、並行実行数の制限
   - エラーハンドリングの強化

### 1.2 主な機能

- **タスクの永続化**: Redis を使用してタスク状態、チャット履歴、進捗情報を永続化
- **Job/Queue イング**: BullMQ を使用してタスクをキューに登録・管理
- **リトライ処理**: 指数バックオフによる自動リトライ（最大 3 回）
- **タスクキャンセル**: 実行中のタスクをキャンセル可能
- **優先度制御**: タスクに優先度を設定し、高優先度タスクを優先的に処理
- **並行実行数制限**: 各キューの並行実行数を制限し、リソース不足を防止

### 1.3 対象 AI Agent

本設計は、以下の 6 種類の AI Agent すべてを対象とします：

- **CHAT_AI**: 通常のチャット AI
- **DEEP_RESEARCH**: 化学市場の Deep Research 調査
- **PATENT_SEARCH**: 特許検索式作成
- **PATENT_WORD_SEARCH**: 特許ワード検索
- **PATENT_STRUCTURE_TABLE**: 特許の構成表作成
- **PATENT_CLEARANCE**: 特許クリアランス

### 1.4 設計原則

1. **既存 API の互換性維持**: Frontend の API エンドポイントは変更しない
2. **段階的移行**: フィーチャーフラグにより新旧実装を切り替え可能
3. **関数型プログラミング**: System Server のサービス層は関数型で実装
4. **SSE 通信の維持**: 既存の進捗通知（SSE）は維持
5. **PostgreSQL との共存**: Redis（実行中のタスク）と PostgreSQL（最終結果）を併用

---

## 2. アーキテクチャ設計

### 2.1 システム構成図

```
┌─────────────────────────────────────────────────────────────┐
│                         Frontend                            │
│                      (React / Vite)                         │
└────────────────────────┬────────────────────────────────────┘
                         │ REST API (変更なし)
                         │ POST /threads/:threadId/messages
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                      System Server                          │
│                    (Node.js / Hono)                         │
│                                                             │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │ AgentDispatcher│→│ Job Producer │→│   BullMQ     │     │
│  └──────────────┘  └──────────────┘  │   Queue      │     │
│                                       └──────┬───────┘     │
│  ┌──────────────┐                           │              │
│  │ PostgreSQL   │←─────────────────────────┘              │
│  │ (Task Table) │  (最終結果の保存)                       │
│  └──────────────┘                                          │
└─────────────────────────────────────────────────────────────┘
                         │
                         │ HTTP API
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                   AI Agent Server #1                        │
│                  (Python / FastAPI)                         │
│                                                             │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │ Job Worker   │→│ Service層    │→│ AI Agent     │     │
│  │ (BullMQ)     │  │              │  │              │     │
│  └──────┬───────┘  └──────────────┘  └──────────────┘     │
│         │                                                   │
└─────────┼───────────────────────────────────────────────────┘
          │
          │ (SSE進捗通知)
          │
┌─────────┼───────────────────────────────────────────────────┐
│         ▼                                                   │
│  ┌──────────────┐                                          │
│  │ System Server│                                          │
│  │ Progress API │                                          │
│  └──────┬───────┘                                          │
│         │                                                   │
│         │ SSE                                               │
│         ▼                                                   │
│  ┌──────────────┐                                          │
│  │  Frontend    │                                          │
│  └──────────────┘                                          │
└─────────────────────────────────────────────────────────────┘
          │
          │
          ▼
┌─────────────────────────────────────────────────────────────┐
│                       Redis                                 │
│                  (永続化ストレージ)                          │
│                                                             │
│  - タスク状態 (BullMQ Job)                                  │
│  - チャット履歴 (Deep Research, Patent Word Search)        │
│  - 進捗情報                                                 │
│  - 中間結果                                                 │
│  - TTL管理                                                  │
│                                                             │
│  永続化設定:                                                │
│  - RDB: 15分ごとにスナップショット                          │
│  - AOF: 毎秒同期                                            │
└─────────────────────────────────────────────────────────────┘
```

### 2.2 BullMQ アーキテクチャ

```
System Server (Producer)
    ↓
┌─────────────────────┐
│  BullMQ Queue       │
│  (Redis)            │
│                     │
│  - chat-ai-queue    │
│  - deep-research-   │
│    queue            │
│  - patent-search-   │
│    queue            │
│  - patent-word-     │
│    search-queue     │
│  - patent-          │
│    structure-       │
│    table-queue      │
│  - patent-          │
│    clearance-queue  │
└─────────────────────┘
    ↓
AI Agent Server Worker (Consumer)
    ↓
┌─────────────────────┐
│  Job Processing     │
│  - execute()        │
│  - retry on error   │
│  - progress update  │
│  - completion       │
└─────────────────────┘
```

**Job のライフサイクル**:

```
waiting → active → completed
                 → failed → retrying (最大3回)
                 → cancelled
```

### 2.3 通信フロー

#### パターン 1: 非同期処理（Deep Research, Patent Word Search）

```
[Frontend]
    ↓ POST /threads/:threadId/messages (agentType: DEEP_RESEARCH)
[System Server - AgentDispatcher]
    ↓ 1. ユーザーメッセージをDBに保存 (Message)
    ↓ 2. executeDeepResearch()を呼び出し
[System Server - deepResearch.ts]
    ↓ 1. DeepResearchTaskをDBに作成 (status: PENDING)
    ↓ 2. BullMQにJob登録
[System Server - BullMQ Producer]
    ↓ Queue.add('deep-research', { taskId, threadId, userId, ... })
    ↓ 3. すぐにレスポンスを返す
[Frontend] ← レスポンス受信

[Redis - deep-research-queue]
    ↓ Jobが登録される (waiting状態)

[AI Agent Server - Worker]
    ↓ 1. Workerが自動的にJobを取得 (active状態)
    ↓ 2. execute_with_hearing() を実行
    ↓ 3. SSE経由で進捗をSystem Serverに送信
[System Server - Progress API]
    ↓ POST /deep-research/:threadId/progress
    ↓ DeepResearchProgressをDBに保存
    ↓ SSE接続があればFrontendに送信
[Frontend] ← リアルタイム進捗更新

[AI Agent Server - Worker]
    ↓ 4. タスク完了後、Jobを完了状態に更新 (completed)
    ↓ 5. System ServerにHTTPコールバック (省略可能)
[System Server]
    ↓ DeepResearchTaskを更新 (status: COMPLETED)
    ↓ 最終結果をPostgreSQLに保存
```

#### パターン 2: 同期→非同期化（Patent Structure Table, Patent Clearance）

**Before（同期処理）**:

```
Frontend → System Server → AI Agent Server (同期) → MCP Server
                              ↓ (最大300秒待機)
Frontend ← System Server ← AI Agent Server
```

**After（非同期処理）**:

```
Frontend → System Server → BullMQ Queue → Worker (AI Agent Server) → MCP Server
    ↓ すぐにレスポンス                      ↓ SSE進捗通知
Frontend ← System Server ← Worker

Frontend: タスク実行中の表示
    ↓ (リアルタイム進捗更新)
Frontend: 完了通知受信
```

---

## 3. データモデル設計

### 3.1 Redis Job 構造（BullMQ）

**Job データ構造**:

```typescript
interface BullMQJob {
  // Job メタデータ（BullMQ自動管理）
  id: string;                    // Job ID（自動生成）
  name: string;                  // Job名（例: 'deep-research'）
  queueName: string;             // Queue名（例: 'deep-research-queue'）

  // タスク情報（data フィールド）
  data: {
    taskId: string;              // タスクID（System Serverで生成）
    threadId: string;            // スレッドID
    userId: string;              // ユーザーID
    agentType: AIAgentType;      // AI Agent種類
    content: string;             // ユーザーメッセージ
    agentOptions?: {             // Agent固有のオプション
      researchType?: string;
      searchType?: string;
      pdfContent?: string;
      filename?: string;
      inventionClaims?: string;
      targetPatentNumbers?: string[];
      keywordColumnMappings?: KeywordColumnMapping[];
      keywordMatchMode?: 'AND' | 'OR';
    };
  };

  // Job オプション（BullMQ設定）
  opts: {
    priority: number;            // 優先度（1-10）
    attempts: number;            // リトライ回数（3）
    backoff: {
      type: 'exponential';       // バックオフ戦略
      delay: number;             // 初期遅延（1000ms）
    };
    removeOnComplete: false;     // 完了後も保持
    removeOnFail: false;         // 失敗後も保持
  };

  // Job ステータス（BullMQ自動管理）
  progress: number;              // 進捗率（0-100）
  returnvalue: any;              // 戻り値（最終結果）
  failedReason: string;          // 失敗理由
  stacktrace: string[];          // スタックトレース
  attemptsMade: number;          // リトライ試行回数
  processedOn: number;           // 処理開始時刻
  finishedOn: number;            // 処理完了時刻
}
```

**例（Deep Research）**:

```json
{
  "id": "1",
  "name": "deep-research",
  "queueName": "deep-research-queue",
  "data": {
    "taskId": "dr_1234567890",
    "threadId": "thread_abc123",
    "userId": "user_xyz789",
    "agentType": "DEEP_RESEARCH",
    "content": "バイオマスプラスチックの市場調査をお願いします",
    "agentOptions": {
      "researchType": "CHEMICAL_MARKET"
    }
  },
  "opts": {
    "priority": 5,
    "attempts": 3,
    "backoff": {
      "type": "exponential",
      "delay": 1000
    },
    "removeOnComplete": false,
    "removeOnFail": false
  },
  "progress": 75,
  "attemptsMade": 0,
  "processedOn": 1699876543210,
  "finishedOn": null
}
```

### 3.2 PostgreSQL 既存 Task テーブルとの関連

**データ保存の役割分担**:

| データ | Redis（BullMQ） | PostgreSQL（Task Table） |
|-------|----------------|-------------------------|
| **タスク基本情報** | ✅ | ✅ |
| **タスクステータス** | ✅（waiting, active, completed, failed, cancelled） | ✅（PENDING, RUNNING, COMPLETED, FAILED, CANCELLED） |
| **チャット履歴** | ✅（揮発性、TTL付き） | ❌ |
| **進捗情報** | ✅（リアルタイム） | ✅（DeepResearchProgress テーブル） |
| **中間結果** | ✅（揮発性） | ✅（hearingResult, instructionResult 等） |
| **最終結果** | ✅（Job returnvalue） | ✅（finalReport, results 等） |
| **エラー情報** | ✅（failedReason, stacktrace） | ✅（errorMessage） |

**データ同期フロー**:

```
1. System Server: Task作成 (PostgreSQL)
    ↓
2. System Server: Job登録 (Redis BullMQ)
    ↓
3. Worker: Job実行中 (Redis Jobのprogress更新)
    ↓ SSE
4. System Server: Progress更新 (PostgreSQL DeepResearchProgress)
    ↓
5. Worker: Job完了 (Redis Jobのreturnvalue設定)
    ↓ HTTPコールバック
6. System Server: Task更新 (PostgreSQL, status: COMPLETED, 最終結果保存)
```

**TTL 設定**:

- **完了した Job**: 7 日間保持（Redis）
- **失敗した Job**: 3 日間保持（Redis）
- **実行中の Job**: 無期限（完了または失敗まで）
- **PostgreSQL Task**: 無期限（手動削除またはアーカイブ）

### 3.3 ステータス遷移図

```
[Job 登録]
    ↓
┌─────────┐
│ waiting │ (キュー待ち)
└────┬────┘
     │
     │ Worker が取得
     ▼
┌─────────┐
│ active  │ (実行中)
└────┬────┘
     │
     ├──→ 成功 → ┌───────────┐
     │            │ completed │
     │            └───────────┘
     │
     ├──→ 失敗 → ┌─────────┐
     │            │ failed  │ (リトライ回数チェック)
     │            └────┬────┘
     │                 │
     │                 ├──→ リトライ可能 → waiting (リトライ)
     │                 │
     │                 └──→ リトライ上限 → failed (最終)
     │
     └──→ キャンセル → ┌───────────┐
                        │ cancelled │
                        └───────────┘
```

**ステータスの意味**:

- **waiting**: キュー待ち状態、Worker が処理を開始していない
- **active**: Worker が処理を実行中
- **completed**: 処理が正常に完了
- **failed**: 処理が失敗（リトライ中または最終失敗）
- **cancelled**: ユーザーによってキャンセルされた

---

## 4. API 設計

### 4.1 System Server API

#### (1) タスク登録（既存 API、内部実装のみ変更）

**エンドポイント**: `POST /api/threads/:threadId/messages`

**リクエスト**（変更なし）:

```typescript
interface SendMessageRequest {
  content: string;
  agentType: AIAgentType;
  agentOptions?: {
    researchType?: string;
    searchType?: string;
    pdfContent?: string;
    filename?: string;
    inventionClaims?: string;
    targetPatentNumbers?: string[];
    keywordColumnMappings?: KeywordColumnMapping[];
    keywordMatchMode?: 'AND' | 'OR';
  };
}
```

**レスポンス**（変更なし）:

```typescript
interface SendMessageResponse {
  message: Message;
  task: {
    taskId: string;
    status: string;
  };
}
```

**内部実装（変更）**:

```typescript
// Before: AI Agent Serverに直接HTTPリクエスト
const response = await axios.post(`${AI_AGENT_SERVER_URL}/deep-research/execute`, {
  taskId,
  threadId,
  userId,
  userMessage: content,
});

// After: BullMQにJob登録
const queue = getQueue(agentType); // 'deep-research-queue'
const job = await queue.add('deep-research', {
  taskId,
  threadId,
  userId,
  content,
  agentOptions,
}, {
  priority: 5,
  attempts: 3,
  backoff: {
    type: 'exponential',
    delay: 1000,
  },
});
```

#### (2) タスクステータス確認（新規）

**エンドポイント**: `GET /api/tasks/:taskId/status`

**リクエスト**: なし

**レスポンス**:

```typescript
interface TaskStatusResponse {
  taskId: string;
  status: 'waiting' | 'active' | 'completed' | 'failed' | 'cancelled';
  progress: number; // 0-100
  attemptsMade: number;
  failedReason?: string;
  returnvalue?: any;
}
```

**実装**:

```typescript
const job = await queue.getJob(taskId);
if (!job) {
  throw new Error('Task not found');
}

return {
  taskId: job.id,
  status: await job.getState(),
  progress: job.progress,
  attemptsMade: job.attemptsMade,
  failedReason: job.failedReason,
  returnvalue: job.returnvalue,
};
```

#### (3) タスクキャンセル（新規）

**エンドポイント**: `DELETE /api/tasks/:taskId/cancel`

**リクエスト**: なし

**レスポンス**:

```typescript
interface CancelTaskResponse {
  taskId: string;
  status: 'cancelled';
  message: string;
}
```

**実装**:

```typescript
const job = await queue.getJob(taskId);
if (!job) {
  throw new Error('Task not found');
}

// Jobをキャンセル
await job.discard();

// PostgreSQL Taskテーブルも更新
await updateTaskStatus(taskId, 'CANCELLED');

return {
  taskId: job.id,
  status: 'cancelled',
  message: 'Task cancelled successfully',
};
```

### 4.2 BullMQ Queue 定義

**Queue 設定**:

```typescript
// system-server/src/queues/config.ts

import { Queue, QueueOptions } from 'bullmq';
import Redis from 'ioredis';

const redisConnection = new Redis({
  host: process.env.REDIS_HOST || 'localhost',
  port: parseInt(process.env.REDIS_PORT || '6379'),
  password: process.env.REDIS_PASSWORD,
  maxRetriesPerRequest: null,
});

const defaultQueueOptions: QueueOptions = {
  connection: redisConnection,
  defaultJobOptions: {
    attempts: 3,
    backoff: {
      type: 'exponential',
      delay: 1000,
    },
    removeOnComplete: false,
    removeOnFail: false,
  },
};

// Queue定義
export const queues = {
  chatAi: new Queue('chat-ai-queue', defaultQueueOptions),
  deepResearch: new Queue('deep-research-queue', defaultQueueOptions),
  patentSearch: new Queue('patent-search-queue', defaultQueueOptions),
  patentWordSearch: new Queue('patent-word-search-queue', defaultQueueOptions),
  patentStructureTable: new Queue('patent-structure-table-queue', defaultQueueOptions),
  patentClearance: new Queue('patent-clearance-queue', defaultQueueOptions),
};

export function getQueue(agentType: AIAgentType): Queue {
  switch (agentType) {
    case 'CHAT_AI':
      return queues.chatAi;
    case 'DEEP_RESEARCH':
      return queues.deepResearch;
    case 'PATENT_SEARCH':
      return queues.patentSearch;
    case 'PATENT_WORD_SEARCH':
      return queues.patentWordSearch;
    case 'PATENT_STRUCTURE_TABLE':
      return queues.patentStructureTable;
    case 'PATENT_CLEARANCE':
      return queues.patentClearance;
    default:
      throw new Error(`Unknown agent type: ${agentType}`);
  }
}
```

### 4.3 Worker 実装（AI Agent Server側）

**概要**:

AI Agent Server 側では、Node.js で BullMQ Worker を実装し、Python の FastAPI サービス層を呼び出します。

**Worker 設計パターン**:

```
[Node.js Worker] → [Python FastAPI Service] → [AI Agent Logic]
```

**Worker 実装例（Deep Research）**:

```typescript
// ai-agent-server/workers/deepResearchWorker.ts

import { Worker, Job } from 'bullmq';
import axios from 'axios';

const worker = new Worker('deep-research-queue', async (job: Job) => {
  const { taskId, threadId, userId, content, agentOptions } = job.data;

  // 進捗更新
  await job.updateProgress(10);

  try {
    // Python FastAPI サービス層を呼び出し（HTTPリクエスト）
    const response = await axios.post('http://localhost:8222/deep-research/execute', {
      taskId,
      threadId,
      userId,
      userMessage: content,
      researchType: agentOptions?.researchType,
    });

    // 進捗更新（定期的に）
    await job.updateProgress(50);

    // 最終結果を返す
    return response.data;
  } catch (error) {
    // エラーをスロー（BullMQが自動的にリトライ）
    throw new Error(`Deep Research failed: ${error.message}`);
  }
}, {
  connection: redisConnection,
  concurrency: 2, // 並行実行数
});

worker.on('completed', async (job) => {
  console.log(`Job ${job.id} completed`);

  // PostgreSQL Taskテーブルを更新（HTTPコールバック）
  await axios.post(`${SYSTEM_SERVER_URL}/api/tasks/${job.data.taskId}/complete`, {
    result: job.returnvalue,
  });
});

worker.on('failed', async (job, err) => {
  console.error(`Job ${job.id} failed:`, err);

  // PostgreSQL Taskテーブルを更新
  await axios.post(`${SYSTEM_SERVER_URL}/api/tasks/${job.data.taskId}/fail`, {
    error: err.message,
  });
});
```

**代替案（Python側でWorkerを実装）**:

もし Python 側で Worker を実装する場合は、`python-rq` または `Celery` を使用します。ただし、今回は System Server（Node.js）で統一管理するため、Node.js Worker を採用します。

---

## 5. 各 AI Agent への適用方針

### 5.1 Deep Research（非同期・SSE）

**現状**:
- 非同期処理（FastAPI BackgroundTasks）
- SSE 使用
- メモリベースのチャット履歴（`_hearing_sessions`）

**変更点**:

1. **Job/Queue 化**:
   - System Server → BullMQ Job 登録
   - AI Agent Server Worker → Python Service 呼び出し

2. **チャット履歴の永続化**:
   - Redis に ChatHistory を保存（JSON シリアライズ）
   - TTL: 7 日間

3. **SSE 進捗通知の維持**:
   - Worker 内から System Server に HTTP POST（`/deep-research/:threadId/progress`）
   - System Server → Frontend への SSE ストリーム

**実装タスク**:

- [ ] BullMQ Queue 作成（`deep-research-queue`）
- [ ] System Server: Job 登録ロジック実装（`executeDeepResearch()`）
- [ ] AI Agent Server: Worker 実装（Node.js）
- [ ] AI Agent Server: ChatHistory Redis 保存・復元ロジック実装（Python）
- [ ] System Server: Job 完了時のコールバックAPI実装
- [ ] テスト: サーバー再起動時のチャット履歴復元

### 5.2 Patent Word Search（非同期・SSE）

**現状**:
- 非同期処理（`asyncio.create_task`）
- SSE 使用
- メモリベースのタスクストア（`_task_store`）

**変更点**:

1. **Job/Queue 化**:
   - System Server → BullMQ Job 登録
   - AI Agent Server Worker → Python Service 呼び出し

2. **タスクストアの削除**:
   - `_task_store` を削除
   - Redis（BullMQ Job）をタスクストアとして使用

3. **リトライ処理の強化**:
   - 接続リトライ（既存）に加えて、検索処理自体のリトライを追加

**実装タスク**:

- [ ] BullMQ Queue 作成（`patent-word-search-queue`）
- [ ] System Server: Job 登録ロジック実装（`processPatentWordSearch()`）
- [ ] AI Agent Server: Worker 実装（Node.js）
- [ ] AI Agent Server: `_task_store` 削除、Redis Job データを使用
- [ ] リトライ処理の強化（BigQuery / PostgreSQL エラー時）
- [ ] テスト: サーバー再起動時のタスク復元

### 5.3 Patent Search（同期→非同期化）

**現状**:
- 同期処理
- 短時間実行（数秒）

**変更点**:

1. **非同期化**:
   - System Server → BullMQ Job 登録
   - すぐにレスポンスを返す

2. **結果通知**:
   - SSE またはポーリングで結果を取得
   - 完了後に Frontend に通知

**実装タスク**:

- [ ] BullMQ Queue 作成（`patent-search-queue`）
- [ ] System Server: Job 登録ロジック実装（`executePatentSearch()`）
- [ ] AI Agent Server: Worker 実装（Node.js）
- [ ] Frontend: 非同期処理対応（SSE 受信またはポーリング）
- [ ] テスト: タスク登録・実行・完了フロー

### 5.4 Patent Structure Table（同期→非同期化）

**現状**:
- 同期処理
- MCP Server 依存
- タイムアウト 300 秒

**変更点**:

1. **非同期化**:
   - System Server → BullMQ Job 登録
   - すぐにレスポンスを返す

2. **MCP Server 呼び出しを Worker に移行**:
   - Worker が MCP Server を呼び出し
   - タイムアウトを延長（600 秒）

3. **リトライ処理**:
   - MCP Server 接続エラー時に自動リトライ（最大 3 回）

**実装タスク**:

- [ ] BullMQ Queue 作成（`patent-structure-table-queue`）
- [ ] System Server: Job 登録ロジック実装（`processPatentStructureTable()`）
- [ ] AI Agent Server: Worker 実装（Node.js）
- [ ] Worker: MCP Server 呼び出しロジック実装
- [ ] Frontend: 非同期処理対応（SSE 受信）
- [ ] テスト: 長時間実行タスク（大きなPDF）

### 5.5 Patent Clearance（同期→非同期化、バッチ処理）

**現状**:
- 同期処理
- MCP Server 依存
- タイムアウト 300 秒
- 対象特許数によって処理時間が変動

**変更点**:

1. **非同期化**:
   - System Server → BullMQ Job 登録
   - すぐにレスポンスを返す

2. **バッチ処理**:
   - 大量特許（20 件超）の場合、10 件ずつ分割処理
   - 各バッチの結果を集約

3. **リトライ処理**:
   - MCP Server 接続エラー時に自動リトライ

**実装タスク**:

- [ ] BullMQ Queue 作成（`patent-clearance-queue`）
- [ ] System Server: Job 登録ロジック実装（`processPatentClearance()`）
- [ ] AI Agent Server: Worker 実装（Node.js）
- [ ] Worker: バッチ処理ロジック実装（10 件ずつ分割）
- [ ] Worker: MCP Server 呼び出しロジック実装
- [ ] Frontend: 非同期処理対応（SSE 受信）
- [ ] テスト: 大量特許（30 件）のバッチ処理

### 5.6 Chat AI（同期→Job化）

**現状**:
- 同期処理
- 短時間実行（数秒）

**変更点**:

1. **Job 化**（統一性のため）:
   - System Server → BullMQ Job 登録
   - すぐにレスポンスを返す

2. **結果通知**:
   - WebSocket または SSE で結果を取得

**実装タスク**:

- [ ] BullMQ Queue 作成（`chat-ai-queue`）
- [ ] System Server: Job 登録ロジック実装（`executeChatAI()`）
- [ ] AI Agent Server: Worker 実装（Node.js）
- [ ] Frontend: 非同期処理対応（WebSocket または SSE）
- [ ] テスト: 短時間タスクの Job 化

---

## 6. ディレクトリ構造

### 6.1 System Server の新規ディレクトリ

```
system-server/src/
├── queues/                # BullMQ Queue管理（新規）
│   ├── index.ts           # Queue エクスポート
│   └── config.ts          # Queue 設定（Redis接続、defaultOptions）
│
├── jobs/                  # BullMQ Job定義（新規）
│   ├── deepResearchJob.ts
│   ├── patentSearchJob.ts
│   ├── patentWordSearchJob.ts
│   ├── patentStructureTableJob.ts
│   ├── patentClearanceJob.ts
│   └── chatAiJob.ts
│
├── workers/               # Worker実装（新規、AI Agent Server側に配置する場合は不要）
│   ├── deepResearchWorker.ts
│   ├── patentSearchWorker.ts
│   ├── patentWordSearchWorker.ts
│   ├── patentStructureTableWorker.ts
│   ├── patentClearanceWorker.ts
│   └── chatAiWorker.ts
│
├── services/              # 既存（Job登録ロジック追加）
│   ├── deepResearch.ts    # executeDeepResearch() → Job登録
│   ├── patentSearch.ts
│   ├── patentWordSearch.ts
│   ├── patentStructureTable.ts
│   ├── patentClearance.ts
│   ├── message.ts
│   └── agentDispatcher.ts
│
├── apis/                  # 既存（Task API追加）
│   ├── tasks.ts           # GET /tasks/:taskId/status, DELETE /tasks/:taskId/cancel（新規）
│   ├── deepResearch.ts
│   └── ...
│
└── utils/                 # ユーティリティ
    └── jobQueue.ts        # Job登録ヘルパー関数（新規）
```

### 6.2 AI Agent Server の変更点

**Worker 配置方針**:

- **Option 1**: System Server に Worker を配置（推奨）
  - Node.js Worker から Python FastAPI Service を HTTP 呼び出し
  - System Server で統一管理

- **Option 2**: AI Agent Server に Worker を配置
  - Python 側で Worker を実装（`python-rq` または `Celery`）
  - AI Agent Server が自律的にタスクを処理

**推奨: Option 1（System Server に Worker 配置）**

**AI Agent Server の変更点**:

```
ai-agent-server/
├── api/routes/            # 既存（HTTPエンドポイント維持）
│   ├── deep_research.py   # POST /deep-research/execute（Worker から呼ばれる）
│   ├── patent_search.py
│   ├── patent_word_search.py
│   ├── patent_structure_table.py
│   └── patent_clearance.py
│
├── services/              # 既存（ビジネスロジック）
│   ├── deep_research.py   # execute_with_hearing()
│   ├── patent_word_search_service.py
│   ├── patent_structure_table_service.py
│   └── patent_clearance_service.py
│
├── infrastructure/        # Redis統合（新規）
│   ├── redis_client.py    # Redis接続クライアント
│   └── task_store.py      # ChatHistory保存・復元ロジック
│
└── workers/               # Worker実装（Option 2の場合）
    └── deep_research_worker.py
```

---

## 7. 実装フェーズ

### Phase 1: インフラ準備（1〜2 日）

**タスク**:

- [ ] Redisコンテナの追加（`docker-compose.yml`）
  ```yaml
  redis:
    image: redis:7-alpine
    container_name: company-redis
    ports:
      - "6379:6379"
    volumes:
      - redis-data:/data
      - ./redis.conf:/usr/local/etc/redis/redis.conf
    command: redis-server /usr/local/etc/redis/redis.conf
    restart: always
  ```

- [ ] Redis設定ファイルの作成（`redis.conf`）
  ```conf
  # 永続化設定
  save 900 1
  save 300 10
  save 60 10000
  appendonly yes
  appendfsync everysec

  # メモリ管理
  maxmemory 512mb
  maxmemory-policy allkeys-lru
  ```

- [ ] 環境変数の追加（`.env`）
  ```env
  REDIS_HOST=redis
  REDIS_PORT=6379
  REDIS_PASSWORD=your_secure_password
  USE_JOB_QUEUE=true  # フィーチャーフラグ
  ```

- [ ] BullMQパッケージの追加（`system-server/package.json`）
  ```bash
  npm install bullmq ioredis
  ```

- [ ] Redis接続テストの作成（`system-server/src/utils/redisTest.ts`）

**成果物**:
- Docker環境でRedisが起動
- System ServerからRedis接続可能
- フィーチャーフラグで新旧実装を切り替え可能

### Phase 2: BullMQ 統合基盤（3〜4 日）

**タスク**:

- [ ] Queue設定の実装（`system-server/src/queues/config.ts`）
  - Redis接続設定
  - defaultQueueOptions設定
  - 6つのQueue定義

- [ ] Job定義の実装（`system-server/src/jobs/`）
  - deepResearchJob.ts
  - patentSearchJob.ts
  - patentWordSearchJob.ts
  - patentStructureTableJob.ts
  - patentClearanceJob.ts
  - chatAiJob.ts

- [ ] Job登録ヘルパー関数の実装（`system-server/src/utils/jobQueue.ts`）
  ```typescript
  export async function registerJob(
    agentType: AIAgentType,
    data: JobData,
    options?: JobOptions
  ): Promise<Job> {
    const queue = getQueue(agentType);
    const job = await queue.add(agentType, data, {
      ...defaultJobOptions,
      ...options,
    });
    return job;
  }
  ```

- [ ] Task API の実装（`system-server/src/apis/tasks.ts`）
  - `GET /api/tasks/:taskId/status`
  - `DELETE /api/tasks/:taskId/cancel`

- [ ] ユニットテストの作成

**成果物**:
- BullMQ統合基盤が完成
- Jobの登録・ステータス確認・キャンセルが可能

### Phase 3: 最優先 AI Agent への適用（5〜7 日）

#### Deep Research

**タスク**:

- [ ] System Server: Job登録ロジック実装（`services/deepResearch.ts`）
  ```typescript
  export async function executeDeepResearch(
    taskId: string,
    threadId: string,
    userId: string,
    content: string,
    researchType: string
  ): Promise<void> {
    // フィーチャーフラグチェック
    if (process.env.USE_JOB_QUEUE === 'true') {
      // 新実装: Job登録
      await registerJob('DEEP_RESEARCH', {
        taskId,
        threadId,
        userId,
        content,
        agentOptions: { researchType },
      });
    } else {
      // 旧実装: 直接HTTPリクエスト
      await axios.post(`${AI_AGENT_SERVER_URL}/deep-research/execute`, {
        taskId,
        threadId,
        userId,
        userMessage: content,
        researchType,
      });
    }
  }
  ```

- [ ] AI Agent Server: Worker実装（`workers/deepResearchWorker.ts`）

- [ ] AI Agent Server: ChatHistory Redis保存・復元ロジック実装（Python）
  ```python
  # infrastructure/task_store.py
  def save_chat_history(task_id: str, chat_history: ChatHistory):
      redis_client.setex(
          f"chat_history:{task_id}",
          604800,  # 7日間
          json.dumps(chat_history.serialize())
      )

  def load_chat_history(task_id: str) -> Optional[ChatHistory]:
      data = redis_client.get(f"chat_history:{task_id}")
      if data:
          return ChatHistory.deserialize(json.loads(data))
      return None
  ```

- [ ] System Server: Job完了時のコールバックAPI実装

- [ ] テスト: サーバー再起動時のチャット履歴復元

#### Patent Word Search

**タスク**:

- [ ] System Server: Job登録ロジック実装（`services/patentWordSearch.ts`）

- [ ] AI Agent Server: Worker実装（`workers/patentWordSearchWorker.ts`）

- [ ] AI Agent Server: `_task_store`削除、Redis Job データを使用

- [ ] リトライ処理の強化（BigQuery / PostgreSQLエラー時）

- [ ] テスト: サーバー再起動時のタスク復元

**成果物**:
- Deep Research、Patent Word SearchがJob/Queue化
- サーバー再起動時でもタスク継続可能

### Phase 4: 高優先度 AI Agent への適用（7〜10 日）

#### Patent Structure Table

**タスク**:

- [ ] System Server: Job登録ロジック実装

- [ ] AI Agent Server: Worker実装

- [ ] Worker: MCP Server呼び出しロジック実装

- [ ] Frontend: 非同期処理対応（SSE受信）

- [ ] テスト: 長時間実行タスク

#### Patent Clearance

**タスク**:

- [ ] System Server: Job登録ロジック実装

- [ ] AI Agent Server: Worker実装

- [ ] Worker: バッチ処理ロジック実装（10件ずつ分割）

- [ ] Worker: MCP Server呼び出しロジック実装

- [ ] Frontend: 非同期処理対応（SSE受信）

- [ ] テスト: 大量特許（30件）のバッチ処理

#### Patent Search

**タスク**:

- [ ] System Server: Job登録ロジック実装

- [ ] AI Agent Server: Worker実装

- [ ] Frontend: 非同期処理対応（SSE受信またはポーリング）

- [ ] テスト: タスク登録・実行・完了フロー

**成果物**:
- Patent Structure Table、Patent Clearance、Patent SearchがJob/Queue化
- 同期処理から非同期処理への移行完了

### Phase 5: 低優先度 AI Agent への適用（1〜2 日）

#### Chat AI

**タスク**:

- [ ] System Server: Job登録ロジック実装

- [ ] AI Agent Server: Worker実装

- [ ] Frontend: 非同期処理対応（WebSocketまたはSSE）

- [ ] テスト: 短時間タスクのJob化

**成果物**:
- すべてのAI AgentがJob/Queue化
- 統一的なタスク管理を実現

### Phase 6: テスト・デバッグ（3〜4 日）

**タスク**:

- [ ] 単体テスト
  - Job登録
  - リトライ処理
  - キャンセル処理
  - ステータス確認

- [ ] 統合テスト
  - System Server ↔ AI Agent Server
  - Redis ↔ PostgreSQL データ同期
  - SSE進捗通知

- [ ] 負荷テスト
  - 並行100タスク
  - スケーラビリティ検証（1→3インスタンス）

- [ ] デバッグ
  - エラーハンドリング
  - ログ出力
  - パフォーマンス最適化

**成果物**:
- すべてのテストが通過
- 本番環境へのデプロイ準備完了

---

## 8. マイグレーション計画

### 8.1 フィーチャーフラグによる段階的移行

**フィーチャーフラグ**:

```env
# .env
USE_JOB_QUEUE=true  # true: Job/Queue使用, false: 旧実装使用
```

**実装例**:

```typescript
// system-server/src/services/deepResearch.ts

export async function executeDeepResearch(...args) {
  if (process.env.USE_JOB_QUEUE === 'true') {
    // 新実装: Job/Queue
    await registerJob('DEEP_RESEARCH', { ... });
  } else {
    // 旧実装: 直接HTTPリクエスト
    await axios.post(`${AI_AGENT_SERVER_URL}/deep-research/execute`, { ... });
  }
}
```

**移行ステップ**:

1. **Phase 1-2**: `USE_JOB_QUEUE=false`（開発環境で新実装をテスト）
2. **Phase 3-5**: `USE_JOB_QUEUE=true`（開発環境で新実装を有効化）
3. **Phase 6**: `USE_JOB_QUEUE=true`（本番環境で新実装を有効化）
4. **Phase 7（将来）**: 旧実装を削除、フィーチャーフラグを削除

### 8.2 ロールバック戦略

**ロールバック手順**:

1. **環境変数変更**: `USE_JOB_QUEUE=false` に設定
2. **System Server再起動**: 旧実装に切り替わる
3. **Redis停止**: Redisコンテナを停止（オプション）

**ロールバック時の影響**:

- ✅ Frontend APIは変更なし、影響なし
- ✅ 既存のタスク（PostgreSQL）は引き続き動作
- ❌ Redis上の実行中タスクは失われる（再実行が必要）

### 8.3 データ移行

**移行が必要なデータ**: なし

- Redis: 新規データのみ（既存データの移行不要）
- PostgreSQL: 既存テーブル構造は変更なし

---

## 9. テスト計画

### 9.1 単体テスト

**テスト対象**:

- Job登録（`registerJob()`）
- Job取得（`getJob()`）
- Jobキャンセル（`job.discard()`）
- ステータス確認（`job.getState()`）
- リトライ処理（自動リトライ）
- TTL設定（完了後7日で削除）

**テストツール**: Vitest

**例**:

```typescript
// system-server/src/tests/unit/jobQueue.test.ts

describe('Job Queue', () => {
  it('should register a job successfully', async () => {
    const job = await registerJob('DEEP_RESEARCH', {
      taskId: 'test_task_1',
      threadId: 'thread_1',
      userId: 'user_1',
      content: 'Test message',
    });

    expect(job.id).toBeDefined();
    expect(job.data.taskId).toBe('test_task_1');
  });

  it('should retry on failure', async () => {
    // Mock: Worker が失敗をスロー
    // テスト: 3回リトライされること
  });

  it('should cancel a job successfully', async () => {
    const job = await registerJob('DEEP_RESEARCH', { ... });
    await job.discard();

    const state = await job.getState();
    expect(state).toBe('cancelled');
  });
});
```

### 9.2 統合テスト

**テスト対象**:

- System Server → BullMQ → Worker → AI Agent Server のフロー
- Redis ↔ PostgreSQL データ同期
- SSE進捗通知

**テストシナリオ**:

1. **Deep Research 実行テスト**:
   - Frontend → System Server: タスク登録
   - System Server → BullMQ: Job登録
   - Worker → AI Agent Server: Python Service呼び出し
   - AI Agent Server → System Server: SSE進捗通知
   - Worker → System Server: 完了コールバック
   - System Server → PostgreSQL: 最終結果保存

2. **サーバー再起動テスト**:
   - Deep Researchタスクを実行中
   - System Serverを再起動
   - Redis からチャット履歴を復元
   - タスクが正常に継続

3. **リトライテスト**:
   - MCP Server をダウン
   - Patent Structure Tableタスクを実行
   - 自動的に3回リトライ
   - 最終的に失敗ステータス

**テストツール**: Vitest（統合テスト）

### 9.3 負荷テスト

**テスト対象**:

- 並行実行数の制限
- スケーラビリティ
- パフォーマンス

**テストシナリオ**:

1. **並行100タスク実行**:
   - 100個のDeep Researchタスクを同時登録
   - 並行実行数制限（2）が機能すること
   - すべてのタスクが完了すること

2. **スケーラビリティテスト**:
   - AI Agent Serverを1インスタンスで実行
   - 100タスクの処理時間を計測
   - AI Agent Serverを3インスタンスに増やす
   - 100タスクの処理時間を計測
   - スループットが2.5倍以上になること

3. **パフォーマンステスト**:
   - タスク登録レイテンシ: < 100ms（99 percentile）
   - タスク取得レイテンシ: < 10ms（99 percentile）

**テストツール**: Apache JMeter または k6

---

## 10. 運用計画

### 10.1 Redis バックアップ・リストア

**バックアップ**:

- **RDB スナップショット**: 15分ごとに自動保存（`/data/dump.rdb`）
- **AOF ファイル**: 毎秒同期（`/data/appendonly.aof`）

**リストア**:

1. Redisコンテナを停止
2. `/data/dump.rdb` または `/data/appendonly.aof` を復元
3. Redisコンテナを再起動

**バックアップスケジュール**:

- 日次: RDBスナップショットをS3にアップロード
- 週次: 完全バックアップ

### 10.2 最小限の監視

**監視項目**:

- **Redisメモリ使用量**: < 512MB（maxmemory）
- **Job失敗率**: < 5%
- **Job実行時間**: 平均 < 60秒（AI Agent種別ごと）

**監視ツール**:

- Redis CLI: `redis-cli info memory`
- BullMQ: `queue.getJobCounts()`（completed, failed, active, waiting）

**アラート**:

- Redisメモリ使用量が80%を超えた場合
- Job失敗率が10%を超えた場合

### 10.3 トラブルシューティング

#### 問題1: Redisがダウンした場合

**症状**: System Serverがタスクを登録できない

**対処**:

1. Redisコンテナのログを確認
2. Redisコンテナを再起動
3. データが復元されているか確認（RDB/AOF）

#### 問題2: Workerが停止した場合

**症状**: タスクがキューに溜まり続ける

**対処**:

1. AI Agent Serverのログを確認
2. AI Agent Serverを再起動
3. Workerが自動的にタスクを処理開始

#### 問題3: Jobが無限にリトライする

**症状**: 同じJobが何度も失敗している

**対処**:

1. Jobの失敗理由を確認（`job.failedReason`）
2. リトライ上限を超えている場合は手動でJobを削除（`job.remove()`）
3. 根本原因を修正（AI Agent Server、MCP Server等）

---

## 11. まとめ

### 11.1 設計ポイント

1. **既存APIの互換性維持**
   - Frontend の API エンドポイントは変更なし
   - 内部実装のみを Job/Queue 化

2. **段階的移行**
   - フィーチャーフラグ（`USE_JOB_QUEUE`）で新旧実装を切り替え
   - リスクを最小化

3. **Redis + PostgreSQL のハイブリッド**
   - Redis: 実行中のタスク情報、チャット履歴、進捗情報
   - PostgreSQL: 最終結果、タスク基本情報

4. **BullMQ による統一管理**
   - System Server で全 AI Agent のタスクを統一管理
   - 成熟したライブラリで機能が豊富

5. **SSE 進捗通知の維持**
   - 既存の SSE 通信を維持
   - リアルタイム進捗更新

### 11.2 優先順位

#### 最優先（Phase 1-2）
- Redis インフラ準備
- BullMQ 統合基盤

#### 高優先度（Phase 3）
- Deep Research（チャット履歴永続化）
- Patent Word Search（タスクストア永続化）

#### 中優先度（Phase 4）
- Patent Structure Table（同期→非同期化）
- Patent Clearance（バッチ処理）
- Patent Search（同期→非同期化）

#### 低優先度（Phase 5）
- Chat AI（統一性のため Job 化）

### 11.3 成功基準

#### 機能面
- ✅ すべての AI Agent でタスクが Job/Queue として管理されている
- ✅ サーバー再起動後もチャット履歴が保持される
- ✅ タスク実行失敗時に自動的にリトライされる
- ✅ 実行中のタスクをキャンセルできる

#### 非機能面
- ✅ 複数の AI Agent Server インスタンスで同じタスクキューを共有できる
- ✅ タスク登録レイテンシが 100ms 以内
- ✅ Redis 再起動後もタスクデータが復元される

#### ユーザー体験
- ✅ サーバー再起動時でもユーザーが対話を継続できる
- ✅ 一時的なエラーでタスクが失敗しない（リトライにより復旧）
- ✅ タスクの実行状態をリアルタイムで確認できる（SSE）

#### 運用面
- ✅ フィーチャーフラグにより、新旧実装を切り替え可能
- ✅ 開発期間 3〜4 週間以内に完了

---

## 12. 関連ドキュメント

- [Job/Queue 管理機能 要件定義書](../../requirements/common/job-que-manage.md)
- [タスクストア永続化 改善計画](./task-store.md)

---

**最終更新日**: 2025-11-13
**作成者**: AI Development Team
**バージョン**: 1.0
