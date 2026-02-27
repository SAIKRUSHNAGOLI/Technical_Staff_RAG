# ホワイトスペース探索 AI エージェント機能 処理フロー分析

## 概要

本ドキュメントは、特許ホワイトスペース探索 AI エージェント機能の詳細な処理フローを分析したものです。

## アーキテクチャ概要

```
[User] → [Frontend] → [System Server] → [AI Agent Server] → [MCP Server]
                            ↓
                    [PostgreSQL]
                    (タスク状態管理)
                            ↓
                    [SSE通知]
                    (進捗リアルタイム表示)
```

## 処理フロー詳細

### Phase 1: 類似特許探索

#### 1. ユーザー操作（Frontend）

**場所**: `frontend/src/components/pages/talk-room/parts/patent-whitespace-input/`

1. ユーザーが「特許ホワイトスペース探索」AI Agent を選択
2. 仮請求項リストを入力（1 仮請求項 1Input 方式、動的追加/削除可能）
3. 「類似特許を探索」ボタンをクリック
4. バリデーション: 最低 1 つの仮請求項が必要

#### 2. Frontend → System Server

**エンドポイント**: `POST /api/threads/:threadId/messages`

**リクエスト例**:

```typescript
{
  content: "ホワイトスペース探索をお願いします",
  agentType: "PATENT_WHITESPACE",
  agentOptions: {
    provisionalClaims: ["仮請求項1", "仮請求項2", ...],
    phase: "PHASE1_SEARCH"  // オプション（実装では判定ロジックで自動判定）
  }
}
```

**実装**: `system-server/src/services/agentDispatcher.ts`

- `AgentDispatcher.processPatentWhitespace()` が呼び出される
- `provisionalClaims` が存在し、`relatedTaskId` が存在しない場合 → Phase 1 と判定

#### 3. System Server 処理

**実装**: `system-server/src/services/patentWhitespace.ts`

1. **タスク作成**

   ```typescript
   const taskId = `patent_whitespace_${Date.now()}`;
   const task = await globalPrisma.patentWhitespaceTask.create({
     data: {
       threadId,
       userId,
       taskId,
       provisionalClaims,
       status: PatentWhitespaceStatus.PHASE1_SEARCHING,
     },
   });
   ```

2. **AI Agent Server API 呼び出し**
   ```typescript
   const response = await fetch(
     `${AI_AGENT_SERVER_URL}/patent-whitespace/search`,
     {
       method: "POST",
       body: JSON.stringify({
         task_id: taskId,
         thread_id: threadId,
         user_id: userId,
         provisional_claims: provisionalClaims,
         top: 1000,
         enable_reranking: true,
         reranking_count: 100,
       }),
       signal: AbortSignal.timeout(600000), // 10分タイムアウト
     }
   );
   ```

#### 4. AI Agent Server 処理

**実装**: `ai-agent-server/services/patent_whitespace_service.py`

1. **タスク作成**（メモリストア）

   ```python
   task = create_task(task_id, thread_id, user_id, provisional_claims)
   ```

2. **MCP Server 呼び出し**

   ```python
   search_result = await call_mcp_whitespace_search(
       provisional_claims=provisional_claims,
       top=1000,
       enable_reranking=True,
       reranking_count=100,
   )
   ```

3. **タスク更新**

   ```python
   task["status"] = "PHASE1_COMPLETED"
   task["similar_patents"] = search_result
   task["total_patents"] = search_result.get("total_count", 0)
   ```

4. **レスポンス返却**
   ```python
   return {
       "status": "phase1_completed",
       "message": f"類似特許{total_count}件を発見しました。新規性評価を実行しますか？",
       "task_id": task_id,
       "thread_id": thread_id,
       "similar_patents": search_result,
       "total_count": total_count,
   }
   ```

#### 5. MCP Server 処理

**エンドポイント**: `POST /api/v1/mcp/patent/whitespace-search`

**実装**: `mcp-server/app/api/api_v1/mcp/routers/patent.py`

1. **Azure AI Search でベクトル検索実行**

   - 仮請求項をベクトル化
   - Azure AI Search で類似度上位 1000 件の特許を取得

2. **再ランキング実行**（オプション、デフォルト有効）

   - LLM で上位候補を再評価
   - 処理時間: 10-30 秒程度

3. **レスポンス返却**
   ```python
   {
       "patents": [
           {
               "patent_number": "JP2024-123456",
               "title": "...",
               "summary": "...",
               "claims": "...",
               "similarity_score": 0.89
           }
       ],
       "total_count": 1000
   }
   ```

#### 6. System Server → Frontend

1. **DB 更新**

   ```typescript
   await globalPrisma.patentWhitespaceTask.update({
     where: { patentWhitespaceTaskId: task.patentWhitespaceTaskId },
     data: {
       status: PatentWhitespaceStatus.PHASE1_COMPLETED,
       similarPatents: result.similarPatents,
       totalCount: result.totalCount,
     },
   });
   ```

2. **AI メッセージ作成**

   ```typescript
   const aiResponse = `類似特許探索が完了しました。\n\n🔍 類似特許数: ${totalCount}件\n\n新規性評価を実行しますか？`;
   ```

3. **レスポンス返却**
   ```typescript
   return {
     aiResponse,
     taskId: result.taskId,
     status: "phase1_completed",
   };
   ```

#### 7. Frontend 表示

**実装**: `frontend/src/components/pages/talk-room/parts/patent-whitespace-phase1-result-table/`

1. AI メッセージを表示
2. 類似特許リストをテーブル形式で表示
   - 特許番号
   - タイトル
   - 類似度スコア（バッジ表示、色分け）
   - 要約
   - Google Patents へのリンク
3. 「新規性評価を実行」ボタンを表示
4. 「仮請求項を修正して再検索」ボタンを表示

---

### Phase 2: 新規性評価

#### 1. ユーザー操作（Frontend）

1. 類似特許リストを確認
2. 「新規性評価を実行」ボタンをクリック

#### 2. Frontend → System Server

**エンドポイント**: `POST /api/threads/:threadId/messages`

**リクエスト例**:

```typescript
{
  content: "新規性評価を実行してください",
  agentType: "PATENT_WHITESPACE",
  agentOptions: {
    phase: "PHASE2_CLEARANCE",  // オプション（実装では判定ロジックで自動判定）
    relatedTaskId: "xxxxxxxx"   // Phase 1のタスクID
  }
}
```

**実装**: `system-server/src/services/agentDispatcher.ts`

- `provisionalClaims` と `relatedTaskId` が存在する場合 → Phase 2 と判定

#### 3. System Server 処理

**実装**: `system-server/src/services/patentWhitespace.ts`

1. **Phase 1 の結果取得**

   ```typescript
   const task = await globalPrisma.patentWhitespaceTask.findUnique({
     where: { taskId: relatedTaskId },
   });

   const similarPatents = task.similarPatents as SimilarPatentsResult;
   const targetPatentNumbers = similarPatents.patents.map(
     (p) => p.patent_number
   );
   ```

2. **ステータス更新**

   ```typescript
   await globalPrisma.patentWhitespaceTask.update({
     where: { patentWhitespaceTaskId: task.patentWhitespaceTaskId },
     data: {
       status: PatentWhitespaceStatus.PHASE2_PROCESSING,
     },
   });
   ```

3. **AI Agent Server Stream API 呼び出し**（SSE ストリーミング版）

   ```typescript
   const response = await fetch(
     `${AI_AGENT_SERVER_URL}/patent-whitespace/clearance-stream`,
     {
       method: "POST",
       body: JSON.stringify({
         task_id: taskId,
         thread_id: task.threadId,
         user_id: task.userId,
         provisional_claims: provisionalClaims,
         target_patent_numbers: targetPatentNumbers,
         temperature: 0.1,
       }),
       dispatcher: new Agent({
         headersTimeout: 600000, // 10分（レスポンスヘッダー受信まで）
         bodyTimeout: 0, // 無制限（SSEパケット間の遅延をチェックしない）
       }),
     }
   );
   ```

4. **SSE ストリーム処理**

   ```typescript
   const reader = response.body.getReader();
   const decoder = new TextDecoder();
   let buffer = "";

   while (true) {
     const { done, value } = await reader.read();
     if (done) break;

     buffer += decoder.decode(value, { stream: true });
     const lines = buffer.split("\n\n");
     buffer = lines.pop() || "";

     for (const line of lines) {
       if (!line.trim() || !line.startsWith("data: ")) continue;
       const dataStr = line.substring(6);
       const event = JSON.parse(dataStr);
       await handleProgressEvent(task, event);
     }
   }
   ```

#### 4. AI Agent Server 処理（SSE ストリーミング版）

**実装**: `ai-agent-server/services/patent_whitespace_service.py`

**関数**: `execute_whitespace_clearance_stream()`

1. **接続確立イベント送信**

   ```python
   yield {
       "type": "connected",
       "message": "新規性評価を開始します",
       "task_id": task_id,
       "thread_id": thread_id,
   }
   ```

2. **バッチ処理の準備**

   ```python
   # Phase 1の結果から特許番号リストを抽出
   patents = similar_patents.get("patents", [])
   target_patent_numbers = [p["patent_number"] for p in patents]
   total_patents = len(target_patent_numbers)

   # バッチ処理の準備
   batch_size = BATCH_SIZE  # 10件（タイムアウト対策）
   batch_count = (total_patents + batch_size - 1) // batch_size
   ```

3. **バッチ処理開始イベント送信**

   ```python
   yield {
       "type": "batch_start",
       "message": f"新規性評価を開始します（対象: {total_patents}件、バッチ: {batch_count}回）",
       "batch_info": {
           "total_patents": total_patents,
           "batch_size": batch_size,
           "batch_count": batch_count,
       },
       "progress_percentage": 0,
   }
   ```

4. **バッチ処理ループ**（順次実行）

   ```python
   for batch_index in range(batch_count):
       start_idx = batch_index * batch_size
       end_idx = min((batch_index + 1) * batch_size, total_patents)
       batch_patent_numbers = target_patent_numbers[start_idx:end_idx]

       # バッチ進行中イベント送信
       yield {
           "type": "batch_progress",
           "message": f"バッチ {batch_index + 1}/{batch_count} を処理中...",
           "batch_info": {
               "current_batch": batch_index + 1,
               "processed_patents": start_idx,
           },
           "progress_percentage": int((batch_index / batch_count) * 100),
       }

       # keepaliveタスク起動（3分間隔）
       keepalive_task = asyncio.create_task(
           _send_keepalive_events(...)
       )

       try:
           # MCP Server呼び出し（バッチ単位）
           batch_result = await call_mcp_whitespace_clearance(
               provisional_claims=provisional_claims,
               target_patent_numbers=batch_patent_numbers,
               temperature=0.1,
           )

           # keepaliveタスク停止
           keepalive_task.cancel()

           # 結果をマージ
           all_items.extend(batch_result.get("items", []))
           total_high_novelty += batch_result.get("high_novelty_count", 0)
           total_low_novelty += batch_result.get("low_novelty_count", 0)

           # バッチ完了イベント送信
           yield {
               "type": "batch_complete",
               "message": f"バッチ {batch_index + 1}/{batch_count} が完了しました",
               "batch_info": {
                   "current_batch": completed_batches_count["value"],
                   "processed_patents": processed_patents,
               },
               "progress_percentage": progress_percentage,
           }
       except Exception as e:
           # バッチエラーイベント送信（処理は継続）
           yield {
               "type": "batch_error",
               "message": f"バッチ {batch_index + 1} でエラーが発生しました: {str(e)}。処理を継続します。",
               "batch_info": {
                   "error": str(e),
               },
           }
   ```

5. **最終結果のソート・集計**

   ```python
   # 新規性スコアでソート（降順）
   all_items.sort(key=lambda x: x.get("novelty_score", 0), reverse=True)

   # 統計情報算出
   clearance_result = {
       "items": all_items,
       "total_patents": len(all_items),
       "high_novelty_count": total_high_novelty,
       "low_novelty_count": total_low_novelty,
   }
   ```

6. **完了イベント送信**
   ```python
   yield {
       "type": "complete",
       "message": f"新規性評価が完了しました（分析: {len(all_items)}件）",
       "result": clearance_result,
       "progress_percentage": 100,
   }
   ```

#### 5. MCP Server 処理（各バッチ）

**エンドポイント**: `POST /api/v1/mcp/patent/whitespace-clearance`

**制約**: `target_patent_numbers` は最大 20 件まで（Azure OpenAI API のトークン制限）

**実装**: `mcp-server/app/api/api_v1/mcp/routers/patent.py`

1. **構成要素リスト生成**

   - 仮請求項から構成要素を抽出

2. **技術的差異点分析**（Azure OpenAI 利用）

   - 各特許との技術的差異点を分析
   - 新規性スコア（0-100 点）を算出

3. **対比表 JSON 生成**
   ```python
   {
       "items": [
           {
               "patent_number": "JP2021-123456",
               "patent_title": "...",
               "novelty_score": 85,
               "comparison_tables": [
                   {
                       "comparison_id": "...",
                       "claim_details": [
                           {
                               "claim_number": "請求項1",
                               "product_match": false,
                               "rationale": "新規性がある理由..."
                           }
                       ]
                   }
               ]
           }
       ],
       "total_patents": 100,
       "high_novelty_count": 75,
       "low_novelty_count": 5
   }
   ```

#### 6. System Server 進捗処理

**実装**: `system-server/src/services/patentWhitespace.ts`

**関数**: `handleProgressEvent()`

1. **進捗イベント受信**

   ```typescript
   const progress: PatentWhitespaceProgress = {
     taskId: event.task_id || task.taskId,
     phase: "PHASE2_PROCESSING",
     message: event.message,
     progress_percentage: event.progress_percentage || 0,
     batch_info: event.batch_info,
     threadId: task.threadId,
     timestamp: new Date().toISOString(),
   };
   ```

2. **イベントタイプ別処理**

   - `connected`: 接続確立
   - `batch_start`: バッチ処理開始
   - `batch_progress`: バッチ進行中
   - `batch_complete`: バッチ完了
   - `batch_error`: バッチエラー
   - `complete`: 完了
   - `error`: エラー

3. **完了時の DB 更新**

   ```typescript
   case "complete": {
       // PatentWhitespaceTask を更新
       await globalPrisma.patentWhitespaceTask.update({
           where: { patentWhitespaceTaskId: task.patentWhitespaceTaskId },
           data: {
               status: PatentWhitespaceStatus.COMPLETED,
               noveltyAnalysis: noveltyAnalysis,
               totalPatents: event.result?.total_patents || null,
               highNoveltyCount: event.result?.high_novelty_count || null,
               lowNoveltyCount: event.result?.low_novelty_count || null,
           },
       });

       // PatentWhitespaceTaskDetail を保存
       const items = noveltyAnalysis.items || [];
       for (const item of items) {
           for (const comparisonTable of item.comparison_tables) {
               await globalPrisma.patentWhitespaceTaskDetail.create({
                   data: {
                       patentWhitespaceTaskId: task.patentWhitespaceTaskId,
                       comparisonId: comparisonTable.comparison_id,
                       patentNumber: comparisonTable.patent_number,
                       patentTitle: comparisonTable.patent_title,
                       noveltyScore: item.novelty_score,
                       comparisonTableData: comparisonTable,
                   },
               });
           }
       }

       // AIメッセージ作成
       const aiMessageContent = `新規性評価が完了しました。\n\n📊 分析特許数: ${totalPatents}件\n✅ 高新規性特許数: ${highNoveltyCount}件\n⚠️ 低新規性特許数: ${lowNoveltyCount}件\n\n詳細は対比表をご確認ください。`;

       await globalPrisma.message.create({
           data: {
               userId: task.userId,
               threadId: task.threadId,
               sender: Sender.AI,
               content: aiMessageContent,
               agentType: AIAgentType.PATENT_WHITESPACE,
               relatedTaskId: task.taskId,
           },
       });
   }
   ```

4. **SSE 接続への進捗送信**
   ```typescript
   const sseController = sseConnections.get(task.threadId);
   if (sseController) {
     await sendSSEMessage(sseController, {
       type: "progress",
       data: progress,
     });
   }
   ```

#### 7. Frontend 進捗表示

**実装**: `frontend/src/components/pages/talk-room/hooks/usePatentWhitespaceProgress.ts`

1. **SSE 接続確立**

   ```typescript
   const eventSource = new EventSource(
     `/api/patent-whitespace/${threadId}/progress`
   );
   ```

2. **進捗イベント受信**

   ```typescript
   eventSource.addEventListener("progress", (event) => {
     const progress: PatentWhitespaceProgress = JSON.parse(event.data);
     setProgress(progress);
   });
   ```

3. **進捗表示 UI**
   - スピナー
   - プログレスバー
   - バッチ情報（X/Y 件、進捗%）
   - メッセージ表示

#### 8. Frontend 結果表示

**実装**: `frontend/src/components/pages/talk-room/parts/patent-whitespace-phase2-result-table/`

1. AI メッセージを表示
2. 新規性評価結果テーブルを表示
   - 特許番号
   - 特許名
   - 新規性スコア（バッジ表示、色分け: 70 以上=緑、30-69=黄、30 未満=赤）
   - 要約
   - 詳細ボタン（対比表詳細ページへ遷移）
   - Google Patents へのリンク
3. 統計情報バッジ表示
   - 総特許数
   - 高新規性特許数（スコア 70 以上）
   - 低新規性特許数（スコア 30 未満）

---

## データフロー

### Phase 1 データフロー

```
User Input (仮請求項リスト)
  ↓
Frontend: バリデーション
  ↓
System Server: POST /api/threads/:threadId/messages
  ↓
AgentDispatcher: processPatentWhitespace()
  ↓
patentWhitespace.ts: executeWhitespaceSearch()
  ↓
AI Agent Server: POST /patent-whitespace/search
  ↓
patent_whitespace_service.py: execute_whitespace_search()
  ↓
MCP Server: POST /api/v1/mcp/patent/whitespace-search
  ↓
Azure AI Search: ベクトル検索 + 再ランキング
  ↓
MCP Server: 類似特許リスト返却
  ↓
AI Agent Server: 結果返却
  ↓
System Server: DB更新 (PatentWhitespaceTask)
  ↓
Frontend: 類似特許リスト表示
```

### Phase 2 データフロー

```
User Action (新規性評価実行)
  ↓
Frontend: POST /api/threads/:threadId/messages
  ↓
System Server: AgentDispatcher.processPatentWhitespace()
  ↓
patentWhitespace.ts: executeWhitespaceClearanceBackground()
  ↓
AI Agent Server: POST /patent-whitespace/clearance-stream (SSE)
  ↓
patent_whitespace_service.py: execute_whitespace_clearance_stream()
  ↓
  ├─→ バッチ1: MCP Server呼び出し (10件)
  ├─→ バッチ2: MCP Server呼び出し (10件)
  ├─→ バッチ3: MCP Server呼び出し (10件)
  └─→ ...
  ↓
MCP Server: POST /api/v1/mcp/patent/whitespace-clearance
  ↓
Azure OpenAI: 新規性評価（各バッチ）
  ↓
MCP Server: 対比表JSON返却（各バッチ）
  ↓
AI Agent Server: バッチ結果マージ + SSEイベント送信
  ↓
System Server: handleProgressEvent() → DB更新 + SSE配信
  ↓
Frontend: SSE受信 → 進捗表示 → 結果表示
```

---

## 重要な設計ポイント

### 1. 2 段階ワークフロー

- **Phase 1**: 類似特許探索（最大 1000 件）
- **Phase 2**: 新規性評価（バッチ処理、最大 100 件）

### 2. バッチ処理

- **バッチサイズ**: 20 件（GPT-5-mini 対応: 10 件 → 20 件に増加、コンテキスト長 400K により可能）
- **並列実行**: 順次実行（進捗通知の確実性を優先）
- **タイムアウト対策**:
  - keepalive イベント（3 分間隔）
  - undici Agent 使用（`bodyTimeout: 0`）

### 3. SSE 進捗通知

- **System Server → Frontend**: SSE ストリーミング
- **AI Agent Server → System Server**: SSE ストリーミング
- **リアルタイム進捗表示**: バッチ情報、進捗%を表示

### 4. エラーハンドリング

- **部分成功を許容**: 一部バッチが失敗しても処理継続
- **エラー通知**: バッチエラーを進捗通知で伝達
- **リトライ**: MCP Server 呼び出し時のリトライ処理

### 5. データベース設計

- **PatentWhitespaceTask**: タスク情報、Phase 1/2 結果を保存
- **PatentWhitespaceTaskDetail**: 対比表詳細情報（comparison_id をキー）

---

## 処理時間の目安

### Phase 1: 類似特許探索

- **ベクトル検索**: 5-10 秒
- **再ランキング**: 10-30 秒（有効時）
- **合計**: 15-40 秒程度

### Phase 2: 新規性評価（GPT-5-mini 対応）

- **1 バッチあたり**: 約 3-4 分（20 件、GPT-5-mini の性能向上により短縮）
- **100 件の場合**: 約 15-20 分（5 バッチ × 3-4 分、順次実行）
- **並列実行時**: 約 3-4 分（5 並列、GPT-5-mini 対応: TPM 500K により 5 並列が可能）

---

## エラー対策

### 1. JSON 解析エラー対策

- **MCP Server**: JSON 修復ロジック追加
- **max_tokens 動的調整**: バッチサイズに応じて 40000-100000 に調整（GPT-5-mini 対応: コンテキスト長 400K により大幅増加）

### 2. タイムアウトエラー対策

- **System Server**: undici Agent 使用（`bodyTimeout: 0`）
- **AI Agent Server**: keepalive イベント追加（3 分間隔）
- **バッチサイズ**: 20 件（GPT-5-mini 対応: コンテキスト長 400K により 20 件が可能）

### 3. プロンプト最適化

- **文字数制限**: `item_description` 100 文字、`rationale` 200 文字など

---

## まとめ

ホワイトスペース探索 AI エージェント機能は、以下の特徴を持つ 2 段階ワークフローです：

1. **Phase 1**: 類似特許探索（最大 1000 件、15-40 秒）
2. **Phase 2**: 新規性評価（バッチ処理、20 件ずつ、約 3-4 分/100 件、GPT-5-mini 対応）

**GPT-5-mini 対応による改善**:

- **バッチサイズ**: 10 件 → 20 件（2 倍）
- **並列実行数**: 3 → 5（1.67 倍）
- **max_tokens**: 最大 20K → 最大 100K（5 倍）
- **処理時間**: 約 50 分 → 約 3-4 分/100 件（92-94%短縮）

SSE 進捗通知により、ユーザーはリアルタイムで処理状況を確認できます。バッチ処理とエラー対策により、大量データの処理も安定して実行できます。
