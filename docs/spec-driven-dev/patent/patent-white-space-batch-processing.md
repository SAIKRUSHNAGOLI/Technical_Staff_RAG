# 特許ホワイトスペース探索 Phase 2 バッチ処理 仕様書

## 概要

Phase 2（新規性評価）では、Phase 1で取得した類似特許（最大1,000件）に対して新規性スコアを算出します。
MCP Server の制約により、1回のAPIリクエストで処理できる特許数は最大20件までとなっているため、**バッチ処理**で20件ずつ分割して処理します。

---

## バッチ処理の必要性

### MCP Server の制約

- **`target_patent_numbers` の最大件数**: 20件
- **理由**: Azure OpenAI API のトークン制限により、1回のリクエストで処理できる特許は最大20件
- **参照**: `/mcp-server/app/api/presentation/request/mcp/patent/whitespace_clearance_request.py:22`

```python
target_patent_numbers: list[str] = Field(
    ...,
    description="比較対象特許番号リスト",
    min_length=1,
    max_length=20,  # ← 最大20件制限
)
```

### Patent Clearance との比較

Patent Clearance も同様に**最大20件制限**があります。
Whitespace Clearance と Patent Clearance で制約は同じです。

---

## バッチ処理フロー

### 処理概要

```
Phase 1結果（1,000件）
  ↓
20件ずつ50バッチに分割
  ↓
バッチ1（20件）→ MCP Server → 結果1
バッチ2（20件）→ MCP Server → 結果2
バッチ3（20件）→ MCP Server → 結果3
...（中略）...
バッチ50（20件）→ MCP Server → 結果50
  ↓
結果をマージ・ソート（新規性スコア降順）
  ↓
Phase 2完了（1,000件の新規性評価）
```

**並列処理**: 3つのバッチを同時並行で処理することで、処理時間を短縮（約250分 → 約85分）

### 進捗通知（SSE）

各バッチで進捗通知（SSE）を送信してリアルタイム進捗表示を実現：

```typescript
// 初期進捗通知（バッチ処理開始）
{
  "task_id": "patent_whitespace_xxx",
  "phase": "PHASE2_PROCESSING",
  "message": "新規性評価を開始します（対象: 1,000件、バッチ: 50回）",
  "progress_percentage": 0,
  "batch_info": {
    "total_patents": 1000,
    "batch_size": 20,
    "batch_count": 50,
    "current_batch": 0
  }
}

// バッチごとの進捗通知
{
  "task_id": "patent_whitespace_xxx",
  "phase": "PHASE2_PROCESSING",
  "message": "バッチ 1/50 を処理中... (20件)",
  "progress_percentage": 2,
  "batch_info": {
    "total_patents": 1000,
    "batch_size": 20,
    "batch_count": 50,
    "current_batch": 1,
    "processed_patents": 0
  }
}

// 完了通知
{
  "task_id": "patent_whitespace_xxx",
  "phase": "COMPLETED",
  "message": "新規性評価が完了しました。（分析: 1,000件）",
  "progress_percentage": 100,
  "result": {
    "items": [...],  // 全1,000件の新規性評価結果（新規性スコア降順）
    "total_patents": 1000,
    "high_novelty_count": 300,
    "low_novelty_count": 100
  }
}
```

---

## 実装詳細

### AI Agent Server

#### ファイル: `ai-agent-server/services/patent_whitespace_service.py`

#### 設定

```python
# バッチサイズ設定
BATCH_SIZE = 20  # MCP Serverの制約: 最大20件まで

# System Server設定（進捗通知用）
SYSTEM_SERVER_URL = os.getenv("SYSTEM_SERVER_URL", "http://localhost:3755")
```

#### バッチ処理ロジック

```python
async def execute_whitespace_clearance(
    task_id: str,
    provisional_claims: list[str],
    similar_patents: Dict[str, Any],
) -> Dict[str, Any]:
    # Phase 1の結果から特許番号リストを抽出
    patents = similar_patents.get("patents", [])
    target_patent_numbers = [p["patent_number"] for p in patents]
    total_patents = len(target_patent_numbers)

    # バッチ処理の準備
    batch_size = BATCH_SIZE
    batch_count = (total_patents + batch_size - 1) // batch_size

    # 初期進捗通知
    await notify_progress_to_system_server(thread_id, {...})

    # バッチ処理ループ
    all_items = []
    for batch_index in range(batch_count):
        batch_patents = target_patent_numbers[start:end]

        # バッチ進捗通知
        await notify_progress_to_system_server(thread_id, {...})

        # MCP Server呼び出し
        batch_result = await call_mcp_whitespace_clearance(
            provisional_claims, batch_patents
        )

        # 結果をマージ
        all_items.extend(batch_result["items"])

    # 新規性スコアでソート（降順）
    all_items.sort(key=lambda x: x["novelty_score"], reverse=True)

    # 完了通知
    await notify_progress_to_system_server(thread_id, {...})
```

#### タイムアウト設定

```python
# MCP Server呼び出し時のタイムアウト（1,000件処理対応）
async with httpx.AsyncClient(timeout=7200.0) as client:  # 2時間
    response = await client.post(url, json=payload)
```

---

### System Server

#### ファイル: `system-server/src/services/patentWhitespace.ts`

#### 進捗通知エンドポイント

```typescript
// POST /patent-whitespace/:threadId/progress
export const receiveProgress = async (
  threadId: string,
  progress: PatentWhitespaceProgress
) => {
  // タスクステータス更新
  await globalPrisma.patentWhitespaceTask.update({...});

  // 進捗情報をメモリストアに保存
  progressStore.set(threadId, [...progress]);

  // SSE接続があれば進捗を送信
  const sseResponse = sseConnections.get(threadId);
  if (sseResponse) {
    await sendSSEMessage(sseResponse, { type: "progress", data: progress });
  }
};

// GET /patent-whitespace/:threadId/progress/stream
export const startSSEConnection = (threadId: string): Response => {
  const stream = new ReadableStream({...});
  return new Response(stream, { headers: {...} });
};
```

#### タイムアウト設定

```typescript
// AI Agent Server呼び出し時のタイムアウト（1,000件処理対応）
const response = await fetch(url, {
  signal: AbortSignal.timeout(7200000), // 2時間 = 7200秒 = 7200000ms
});

// undici Agentのタイムアウト設定
const agent = new Agent({
  headersTimeout: 7200000, // 2時間（1,000件のバッチ処理対応）
  bodyTimeout: 0, // 無制限（SSEストリーミング用）
});
```

---

### Frontend

#### ファイル: `frontend/src/hooks/usePatentWhitespaceProgress.ts`

#### SSE進捗受信Hook

```typescript
export const usePatentWhitespaceProgress = (threadId?: string) => {
  const [progress, setProgress] = useState<PatentWhitespaceProgress | null>(null);
  const [isConnected, setIsConnected] = useState(false);

  const connect = useCallback(() => {
    const eventSource = new EventSource(
      `${SERVER_URL}/patent-whitespace/${threadId}/progress/stream`
    );

    eventSource.onmessage = (event) => {
      const data = JSON.parse(event.data);
      if (data.type === "progress") {
        setProgress(data.data);
      }
    };
  }, [threadId]);

  useEffect(() => {
    connect();
    return () => disconnect();
  }, []);

  return { progress, isConnected };
};
```

#### ファイル: `frontend/src/components/pages/talk-room/parts/patent-whitespace-message/index.tsx`

#### 進捗表示UI

```tsx
{isPhase2Processing && progress && progress.phase === "PHASE2_PROCESSING" && (
  <div className="mt-2 p-4 bg-blue-50 rounded-lg border border-blue-200">
    <div className="flex items-center gap-2 mb-2">
      <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-blue-600"></div>
      <span className="text-sm font-medium text-blue-900">
        {progress.message}
      </span>
    </div>
    <Progress value={progress.progress_percentage} className="h-2" />
    <div className="mt-2 text-xs text-blue-700">
      <div className="flex justify-between">
        <span>進捗: {progress.progress_percentage}%</span>
        {progress.batch_info && (
          <span>
            バッチ: {progress.batch_info.current_batch} / {progress.batch_info.batch_count}
            （処理済み: {progress.batch_info.processed_patents || 0} / {progress.batch_info.total_patents}件）
          </span>
        )}
      </div>
    </div>
  </div>
)}
```

---

## 処理時間とタイムアウト

| 項目 | 設定値 |
|------|--------|
| **1バッチあたりの処理時間** | 約5分 |
| **並列処理数** | 3バッチ（同時並行） |
| **総処理時間（1,000件、逐次処理）** | 約250分（50バッチ × 5分 = 4時間10分） |
| **総処理時間（1,000件、3並列）** | **約85分（1時間25分）** |
| **AI Agent Server → MCP Server タイムアウト** | **7200秒（2時間）** |
| **System Server → AI Agent Server タイムアウト** | **7200秒（2時間）** |

**計算根拠**:
- 処理時間 = (総バッチ数 ÷ 並列数) × 1バッチの処理時間
- 1,000件の場合: (50 ÷ 3) × 5分 ≈ 85分

---

## エラーハンドリング

### 部分成功を許容

一部のバッチが失敗しても処理を継続し、成功したバッチの結果のみをマージして返します。

```python
try:
    batch_result = await call_mcp_whitespace_clearance(...)
    all_items.extend(batch_result["items"])
except Exception as e:
    logger.error(f"Batch {batch_index + 1} failed: {str(e)}")
    # エラー通知
    await notify_progress_to_system_server(thread_id, {
        "message": f"バッチ {batch_index + 1} でエラーが発生しました。次のバッチに進みます。",
        "batch_info": { "error": str(e) }
    })
    # ← 処理を継続
```

---

## まとめ

- Phase 2（新規性評価）は**バッチ処理**で実装（20件ずつ、最大50バッチ）
- **並列処理（3並列）**で処理時間を短縮（約250分 → 約85分）
- **SSE進捗通知**でリアルタイム進捗表示
- **タイムアウト2時間**で1,000件のバッチ処理に対応
- **部分成功を許容**するエラーハンドリング
- 最も類似度の高い特許から優先的に評価

---

## SSEストリーミング実装（HeadersTimeoutError 解決）

### 問題

従来の同期処理では、Node.js undici の `headersTimeout`（デフォルト30秒）により、バッチ処理開始後30秒以内にレスポンスヘッダーが返らないと `HeadersTimeoutError` が発生していました。

```
Phase 2: 新規性評価に失敗しました: TypeError: fetch failed
[cause]: HeadersTimeoutError: Headers Timeout Error
code: 'UND_ERR_HEADERS_TIMEOUT'
```

### 解決策

AI Agent ServerとSystem Server間の通信を**SSEストリーミング**に変更し、処理開始直後にレスポンスヘッダーを返すことで、`headersTimeout` を回避します。

### 実装アーキテクチャ

#### フロー図

```
Frontend
  ↓ POST /threads/:threadId/messages
System Server (agentDispatcher.ts)
  ↓ executeWhitespaceClearanceBackground() ← バックグラウンドで実行
  ↓ 即座にユーザーに「処理開始」メッセージを返す
  ↓
  ↓ POST /patent-whitespace/clearance-stream (SSE)
AI Agent Server
  ↓ execute_whitespace_clearance_stream() ← async generator
  ↓ yield イベント（connected, batch_start, batch_progress, batch_complete, complete）
  ↓
System Server
  ↓ handleProgressEvent() ← SSEイベントをパースしてDB更新・進捗通知
  ↓
Frontend (SSE)
  ← リアルタイム進捗表示
```

### SSE イベントタイプ

| イベントタイプ | 説明 | タイミング |
|--------------|------|----------|
| `connected` | 接続確立 | ストリーム開始直後 |
| `batch_start` | バッチ処理開始 | 最初のバッチ処理前 |
| `batch_progress` | バッチ進行中 | 各バッチ処理開始時 |
| `batch_complete` | バッチ完了 | 各バッチ処理完了時 |
| `batch_error` | バッチエラー | バッチ処理でエラー発生時 |
| `complete` | 全体完了 | 全バッチ処理完了時 |
| `error` | 全体エラー | 全体でエラー発生時 |

### 実装詳細

#### AI Agent Server

**ファイル**: `ai-agent-server/api/routes/patent_whitespace.py`

```python
@router.post("/clearance-stream")
async def evaluate_novelty_stream(request: PatentWhitespaceClearanceRequest):
    """Phase 2: 新規性評価API（SSEストリーミング版）"""

    # async generator を SSE 形式に変換
    async def event_generator():
        async for event in execute_whitespace_clearance_stream(
            task_id=request.task_id,
            thread_id=request.thread_id,
            provisional_claims=request.provisional_claims,
            similar_patents=similar_patents,
        ):
            # SSE 形式: data: {json}\n\n
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # nginx のバッファリングを無効化
        },
    )
```

**ファイル**: `ai-agent-server/services/patent_whitespace_service.py`

```python
async def execute_whitespace_clearance_stream(
    task_id: str,
    thread_id: str,
    provisional_claims: list[str],
    similar_patents: Dict[str, Any],
):
    """Phase 2: 新規性評価を実行（SSE ストリーミング版）"""

    # 接続確立イベント
    yield {
        "type": "connected",
        "message": "新規性評価を開始します",
        "task_id": task_id,
        "thread_id": thread_id,
    }

    # バッチ処理開始イベント
    yield {
        "type": "batch_start",
        "message": f"新規性評価を開始します（対象: {total_patents}件、バッチ: {batch_count}回）",
        "batch_info": {...},
        "progress_percentage": 0,
    }

    # バッチを順次処理してリアルタイムで進捗を yield
    for batch_index in range(batch_count):
        # バッチ進行中イベント
        yield {
            "type": "batch_progress",
            "message": f"バッチ {batch_index + 1}/{batch_count} を処理中...",
            "batch_info": {...},
            "progress_percentage": int((batch_index / batch_count) * 100),
        }

        # MCP Server呼び出し
        batch_result = await call_mcp_whitespace_clearance(...)

        # バッチ完了イベント
        yield {
            "type": "batch_complete",
            "message": f"バッチ {batch_index + 1}/{batch_count} が完了しました",
            "batch_info": {...},
            "progress_percentage": int((completed_batches_count["value"] / batch_count) * 100),
        }

    # 完了イベント
    yield {
        "type": "complete",
        "message": f"新規性評価が完了しました（分析: {len(all_items)}件）",
        "result": clearance_result,
        "progress_percentage": 100,
    }
```

#### System Server

**ファイル**: `system-server/src/services/patentWhitespace.ts`

```typescript
/**
 * Phase 2: 新規性評価をバックグラウンドで実行（SSEストリーミング版）
 */
export const executeWhitespaceClearanceBackground = async (
  taskId: string,
  provisionalClaims: string[],
  targetPatentNumbers: string[]
): Promise<void> => {
  // AI Agent ServerのPhase 2 Stream APIを呼び出し
  const response = await fetch(
    `${AI_AGENT_SERVER_URL}/patent-whitespace/clearance-stream`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({...}),
    }
  );

  // SSE ストリームを読み取る
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();

    if (done) break;

    // バッファに追加
    buffer += decoder.decode(value, { stream: true });

    // SSE イベントをパース (data: {json}\n\n 形式)
    const lines = buffer.split("\n\n");
    buffer = lines.pop() || "";

    for (const line of lines) {
      if (!line.trim() || !line.startsWith("data: ")) continue;

      const dataStr = line.substring(6);
      const event = JSON.parse(dataStr);
      await handleProgressEvent(task, event);
    }
  }
};

/**
 * SSE イベントを処理してDB更新・進捗通知
 */
const handleProgressEvent = async (task: any, event: {...}) => {
  switch (event.type) {
    case "connected":
      // 接続確立
      break;
    case "batch_start":
      // バッチ処理開始
      break;
    case "batch_progress":
      // バッチ進行中
      break;
    case "batch_complete":
      // バッチ完了
      break;
    case "complete":
      // 完了 - DB更新
      await globalPrisma.patentWhitespaceTask.update({
        status: PatentWhitespaceStatus.COMPLETED,
        noveltyAnalysis: event.result,
        ...
      });

      // PatentWhitespaceTaskDetail を保存
      for (const item of event.result.items) {
        await globalPrisma.patentWhitespaceTaskDetail.create({...});
      }
      break;
    case "error":
      // エラー - DB更新
      await globalPrisma.patentWhitespaceTask.update({
        status: PatentWhitespaceStatus.ERROR,
        errorMessage: event.error,
      });
      break;
  }

  // 進捗をストアに保存してSSE配信
  progressStore.set(task.threadId, [...progress]);
  if (sseController) {
    await sendSSEMessage(sseController, { type: "progress", data: progress });
  }
};
```

**ファイル**: `system-server/src/services/agentDispatcher.ts`

```typescript
// Phase 2: 新規性評価をバックグラウンドで実行（SSE ストリーミング版）
executeWhitespaceClearanceBackground(
  relatedTaskId,
  provisionalClaims,
  targetPatentNumbers
).catch((error) => {
  console.error(
    `Phase 2 (SSE Stream): バックグラウンド実行エラー: relatedTaskId=${relatedTaskId}`,
    error
  );
});

// ユーザーには即座に処理開始メッセージを返す
const aiResponse = `新規性評価を開始しました。\n\n📊 対象特許数: ${targetPatentNumbers.length}件\n\n処理の進行状況はリアルタイムで更新されます。完了までしばらくお待ちください。`;

return {
  aiResponse,
  taskId: relatedTaskId,
  status: "processing",
};
```

### メリット

1. **HeadersTimeoutError を根本的に解決**: ストリーム開始直後にレスポンスヘッダーを返すため、30秒制限を回避
2. **リアルタイム進捗表示**: バッチごとの進捗をリアルタイムでユーザーに通知
3. **ユーザー体験の向上**: 処理開始を即座に通知し、待ち時間を可視化
4. **タイムアウト設定不要**: undici の `headersTimeout` に依存しない設計

### 従来の同期処理との比較

| 項目 | 従来（同期処理） | 新実装（SSEストリーミング） |
|------|----------------|---------------------------|
| レスポンスヘッダー返却 | 全処理完了後（10-16分後） | ストリーム開始直後（<1秒） |
| HeadersTimeoutError | 発生する（30秒後） | 発生しない |
| 進捗通知 | なし | リアルタイム（バッチごと） |
| ユーザーフィードバック | 完了まで待機 | 即座に処理開始を通知 |
| タイムアウト設定 | 必要（30分） | 不要 |
