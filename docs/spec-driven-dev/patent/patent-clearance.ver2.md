# 特許クリアランス（並列 Batch 処理版）AI Agent 機能 詳細設計書

- 作成日: 2025/11/25
- バージョン: Ver.2 (並列 Batch 処理対応)

## 1. 概要

### 1.1 目的

特許クリアランス機能に並列 Batch 処理と SSE 進捗通知を導入し、大量の特許番号（100 件以上）を効率的に分析可能にする。Patent Whitespace Phase 2 の並列 Batch 処理パターンを踏襲し、安定性と保守性を確保する。

### 1.2 主な機能

- 並列 Batch 処理: 20 件ずつのバッチに自動分割し、最大 3 バッチを並列実行
- リアルタイム進捗表示: SSE でバッチ処理の進捗をリアルタイム配信
- 部分成功を許容: 一部のバッチが失敗しても、成功したバッチの結果を返す
- 大規模分析対応: 100 件以上の特許を効率的に分析可能

### 1.3 Ver.1 からの主な変更点

| 項目               | Ver.1    | Ver.2             |
| ------------------ | -------- | ----------------- |
| 処理パターン       | 同期処理 | 非同期処理（SSE） |
| 最大件数           | 20 件    | 無制限            |
| 進捗表示           | なし     | SSE 進捗通知      |
| エラーハンドリング | 全体失敗 | 部分成功を許容    |
| 処理時間（100 件） | 不可能   | 約 15-25 分       |

---

## 2. アーキテクチャ設計

### 2.1 システム構成

```
┌─────────────────────────────────────────────────────────────┐
│                         Frontend                            │
│  - AI Agent選択UI                                           │
│  - 入力フォーム（発明製品の説明、特許番号CSVアップロード）   │
│  - 進捗表示UI（SSE接続）                                     │
│  - 対比表テーブル表示                                        │
└─────┬──────────────────────────────────────────────┬────────┘
      │ REST API                                     │ SSE
      ↓                                              ↓
┌─────────────────────────────────────────────────────────────┐
│                      System Server                          │
│  - API Gateway                                              │
│  - Thread/Message管理                                       │
│  - タスク管理（PatentClearanceTask + Detail）               │
│  - 進捗管理（PatentClearanceProgress + SSE配信）            │
└─────┬───────────────────────────────────────────────────────┘
      │ REST API (タイムアウト: 30分)
      ↓
┌─────────────────────────────────────────────────────────────┐
│                    AI Agent Server                          │
│  - バッチ分割ロジック（20件ずつ）                           │
│  - 並列実行制御（セマフォ: 最大3バッチ）                    │
│  - 進捗通知（System Serverへ）                              │
│  - 結果マージ（一致可能性降順ソート）                       │
└─────┬──────┬────────────────────────────────────────────────┘
      │      │ REST API (並列実行: 最大3バッチ)
      │      ↓
      │ ┌──────────────────────────────────────────────┐
      │ │            MCP Server                        │
      │ │  - 一致可能性分析（Azure OpenAI GPT-4o）     │
      │ │  - 特許データ取得（Azure AI Search）         │
      │ │  - 対比表JSON生成                            │
      │ └──────────────────────────────────────────────┘
      │
      │ HTTP POST (進捗通知)
      ↓
┌─────────────────────────────────────────────────────────────┐
│              System Server Progress API                     │
│  (進捗通知受信 → メモリストア → SSE配信)                    │
└─────────────────────────────────────────────────────────────┘
```

### 2.2 処理フロー（並列 Batch 処理版）

```
[Frontend]
  1. ユーザーが発明製品の説明 + CSV（100件）をアップロード
  2. CSVパース
  3. 「クリアランス分析を実行」ボタンクリック
  4. POST /threads/:threadId/messages
  5. SSE接続開始 GET /patent-clearance/:threadId/progress/stream

[System Server]
  6. agentDispatcher.processPatentClearance() 呼び出し
  7. executePatentClearance() → AI Agent Serverへリクエスト
  8. POST /patent-clearance/execute

[AI Agent Server]
  9. execute_clearance_batch_analysis() 呼び出し
  10. バッチ分割（100件 → 5バッチ）
  11. 並列実行ループ（最大3バッチ同時）
  12-16. [各バッチ処理]
      12. セマフォ取得
      13. call_mcp_clearance(invention_claims, batch[20件])
      14. MCP Serverレスポンス受信
      15. notify_progress() → System Serverへ進捗通知
      16. セマフォ解放
  17. 結果マージ（一致可能性降順ソート）
  18. レスポンス返却

[System Server]
  19. PatentClearanceTask + Detail をDB保存
  20. メッセージ返却 + SSE終了通知

[Frontend]
  21. 対比表をTable表示
```

---

## 3. データモデル設計

### 3.1 進捗通知データ（TypeScript）

```typescript
interface PatentClearanceProgress {
  taskId: string;
  phase: "PROCESSING" | "COMPLETED" | "ERROR";
  message: string;
  progress_percentage: number;
  batch_info?: {
    total_patents: number;
    batch_size: number;
    batch_count: number;
    current_batch: number;
    processed_patents: number;
    error?: string;
  };
}
```

### 3.2 バッチ情報データ（Python）

```python
from pydantic import BaseModel

class BatchInfo(BaseModel):
    """バッチ情報"""
    total_patents: int
    batch_size: int
    batch_count: int
    current_batch: int
    processed_patents: int
    error: str | None = None

class ClearanceProgress(BaseModel):
    """クリアランス進捗通知"""
    taskId: str
    phase: Literal["PROCESSING", "COMPLETED", "ERROR"]
    message: str
    progress_percentage: int
    batch_info: BatchInfo | None = None
```

---

## 4. API 設計

### 4.1 既存 API（変更あり）

#### クリアランス分析実行（AI Agent Server）

エンドポイント: `POST /patent-clearance/execute`

リクエスト Body:

```json
{
  "taskId": "patent_clearance_1234567890",
  "inventionClaims": "発明製品の説明...",
  "targetPatentNumbers": ["JP2021-123456", ...],  // 100件
  "systemServerUrl": "http://system-server:3755",
  "threadId": "019ab8ed-2410-74f2-a52e-70cfbef1ff4c"
}
```

変更点:

- `systemServerUrl` 追加: System Server への進捗通知用
- `threadId` 追加: 進捗通知の Thread 識別用
- `targetPatentNumbers` の最大件数制限を撤廃

レスポンス:

```json
{
  "status": "completed",
  "taskId": "patent_clearance_1234567890",
  "totalPatents": 100,
  "highRiskCount": 15,
  "analysisResults": {
    "items": [...]
  }
}
```

### 4.2 新規 API（System Server）

#### 進捗通知受信エンドポイント

エンドポイント: `POST /patent-clearance/:threadId/progress`

リクエスト Body:

```json
{
  "taskId": "patent_clearance_1234567890",
  "phase": "PROCESSING",
  "message": "バッチ 3 / 5 完了",
  "progress_percentage": 60,
  "batch_info": {
    "total_patents": 100,
    "batch_size": 20,
    "batch_count": 5,
    "current_batch": 3,
    "processed_patents": 60
  }
}
```

レスポンス:

```json
{
  "success": true
}
```

#### SSE 進捗配信エンドポイント

エンドポイント: `GET /patent-clearance/:threadId/progress/stream`

レスポンス: SSE

```
event: progress
data: {"taskId":"patent_clearance_1234567890","phase":"PROCESSING","progress_percentage":60,...}

event: progress
data: {"taskId":"patent_clearance_1234567890","phase":"COMPLETED","progress_percentage":100,...}
```

---

## 5. 実装クラス設計

### 5.1 AI Agent Server - バッチ処理ロジック

ファイル: `ai-agent-server/services/patent_clearance_service.py`

#### 定数定義

```python
BATCH_SIZE = 20
MAX_CONCURRENT_BATCHES = 3
REQUEST_TIMEOUT = 1800  # 30分（秒）
```

#### メイン関数

```python
async def execute_clearance_batch_analysis(
    task_id: str,
    invention_claims: str,
    target_patent_numbers: list[str],
    system_server_url: str,
    thread_id: str,
) -> dict[str, Any]:
    """バッチ処理でクリアランス分析を実行"""

    # 1. バッチ分割
    batches = [
        target_patent_numbers[i:i + BATCH_SIZE]
        for i in range(0, len(target_patent_numbers), BATCH_SIZE)
    ]

    # 2. 並列実行（セマフォで並列数制御）
    semaphore = asyncio.Semaphore(MAX_CONCURRENT_BATCHES)

    async def process_batch(batch_index: int, batch: list[str]):
        async with semaphore:
            try:
                result = await call_mcp_clearance(invention_claims, batch)
                await notify_progress(...)
                return result
            except Exception as e:
                logger.error(f"Batch {batch_index + 1} failed: {e}")
                await notify_progress_error(...)
                return None

    # 3. 全バッチを並列実行
    tasks = [process_batch(i, batch) for i, batch in enumerate(batches)]
    results = await asyncio.gather(*tasks)

    # 4. 結果マージ
    successful_results = [r for r in results if r is not None]
    if len(successful_results) == 0:
        raise Exception("全てのバッチが失敗しました")

    merged_result = merge_clearance_results(successful_results)
    return merged_result
```

### 5.2 System Server - 進捗管理サービス

ファイル: `system-server/src/services/patentClearanceProgress.ts`

```typescript
class PatentClearanceProgressService {
  private progressStore: Map<string, PatentClearanceProgress[]> = new Map();
  private emitters: Map<string, EventEmitter> = new Map();

  addProgress(threadId: string, progress: PatentClearanceProgress): void {
    if (!this.progressStore.has(threadId)) {
      this.progressStore.set(threadId, []);
    }
    this.progressStore.get(threadId)!.push(progress);

    const emitter = this.emitters.get(threadId);
    if (emitter) {
      emitter.emit("progress", progress);
    }
  }

  getOrCreateEmitter(threadId: string): EventEmitter {
    if (!this.emitters.has(threadId)) {
      this.emitters.set(threadId, new EventEmitter());
    }
    return this.emitters.get(threadId)!;
  }
}
```

### 5.3 System Server - 進捗エンドポイント

ファイル: `system-server/src/apis/patentClearance.ts`

```typescript
// 進捗通知受信エンドポイント
app.post("/:threadId/progress", async (c) => {
  const { threadId } = c.req.param();
  const progress = await c.req.json();
  patentClearanceProgressService.addProgress(threadId, progress);
  return c.json({ success: true });
});

// SSE進捗配信エンドポイント
app.get("/:threadId/progress/stream", (c) => {
  const { threadId } = c.req.param();
  return stream(c, async (stream) => {
    const emitter = patentClearanceProgressService.getOrCreateEmitter(threadId);

    const progressListener = (progress: any) => {
      stream.writeln(`event: progress`);
      stream.writeln(`data: ${JSON.stringify(progress)}`);
      stream.writeln("");
    };

    emitter.on("progress", progressListener);

    // タイムアウト（30分）
    setTimeout(() => {
      emitter.off("progress", progressListener);
      stream.close();
    }, 1800000);
  });
});
```

---

## 6. エラーハンドリング設計

### 6.1 エラー分類

| エラータイプ      | 発生箇所        | 対処方法                             |
| ----------------- | --------------- | ------------------------------------ |
| バッチ処理エラー  | AI Agent Server | 失敗したバッチをスキップして処理継続 |
| MCP Server エラー | MCP Server      | 進捗通知でエラー通知 + 処理継続      |
| 進捗通知失敗      | System Server   | ベストエフォート（ログ記録のみ）     |
| タイムアウト      | AI Agent Server | 処理済みバッチの結果を返す           |
| 全バッチ失敗      | AI Agent Server | Exception をスローしてエラー終了     |

### 6.2 部分成功の処理

```python
# AI Agent Server
results = await asyncio.gather(*tasks)
successful_results = [r for r in results if r is not None]

if len(successful_results) == 0:
    raise Exception("全てのバッチが失敗しました")

# 部分成功
merged_result = merge_clearance_results(successful_results)
return merged_result
```

---

## 7. パフォーマンス設計

### 7.1 処理時間の見積もり

| 特許件数 | バッチ数  | 並列実行            | 推定処理時間 |
| -------- | --------- | ------------------- | ------------ |
| 20 件    | 1 バッチ  | 1 バッチ            | 約 3-5 分    |
| 60 件    | 3 バッチ  | 3 バッチ            | 約 3-5 分    |
| 100 件   | 5 バッチ  | 3 バッチ + 2 バッチ | 約 6-10 分   |
| 200 件   | 10 バッチ | 3 バッチ × 4 回     | 約 12-20 分  |

### 7.2 並列実行数の最適化

```python
MAX_CONCURRENT_BATCHES = 3  # 推奨値

# 理由:
# - Azure OpenAI API TPM: 240,000
# - 1バッチ: 約100,000トークン
# - 3バッチ並列: 約300,000トークン
# - 2-3バッチが最適（バランスを考慮して3）
```

---

## 8. テスト設計

### 8.1 単体テスト

```python
# AI Agent Server
async def test_execute_clearance_batch_analysis():
    task_id = "test_task_id"
    invention_claims = "テスト発明製品"
    target_patent_numbers = [f"JP202{i:07d}" for i in range(1, 101)]

    result = await execute_clearance_batch_analysis(
        task_id=task_id,
        invention_claims=invention_claims,
        target_patent_numbers=target_patent_numbers,
        system_server_url="http://localhost:3755",
        thread_id="test_thread_id",
    )

    assert result["items"] is not None
    assert len(result["items"]) <= 100
```

### 8.2 統合テスト

```typescript
// System Server
describe("Patent Clearance Batch Processing", () => {
  it("should process 100 patents with batch processing", async () => {
    const response = await api.post("/threads/:threadId/messages", {
      content: "クリアランス分析を実行",
      agentType: "PATENT_CLEARANCE",
      agentOptions: {
        inventionClaims: "テスト発明製品",
        targetPatentNumbers: Array.from({ length: 100 }, (_, i) => `JP202${i:07d}`),
      },
    });

    expect(response.status).toBe(200);
  });
});
```

---

## 9. デプロイ設計

### 9.1 環境変数

#### AI Agent Server

```bash
# .env
SYSTEM_SERVER_URL=http://system-server:3755
MCP_SERVER_URL=http://mcp-server:8000
```

#### System Server

```bash
# .env.dev
AI_AGENT_SERVER_URL=http://ai-agent-server:8222
AI_AGENT_SERVER_TIMEOUT=1800000  # 30分（ミリ秒）
```

### 9.2 タイムアウト設定

```typescript
// System Server - AI Agent Server呼び出し
const response = await axios.post(
  `${process.env.AI_AGENT_SERVER_URL}/patent-clearance/execute`,
  requestBody,
  {
    timeout: 1800000, // 30分
  }
);
```

---

## 10. 参考実装

- Patent Whitespace Phase 2: 並列 Batch 処理の参考実装
  - /ai-agent-server/services/patent_whitespace_service.py
  - /system-server/src/services/patentWhitespaceProgress.ts
  - /frontend/src/hooks/usePatentWhitespaceProgress.ts

---

## 11. 変更履歴

| 日付       | バージョン | 変更内容                              | 担当者      |
| ---------- | ---------- | ------------------------------------- | ----------- |
| 2025/11/25 | Ver.2      | 並列 Batch 処理対応の詳細設計書を作成 | Claude Code |
