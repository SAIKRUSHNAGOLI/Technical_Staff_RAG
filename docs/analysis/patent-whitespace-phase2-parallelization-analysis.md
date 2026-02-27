# ホワイトスペース探索 Phase 2 並列化の検討

## 概要

本ドキュメントは、ホワイトスペース探索 Phase 2（新規性評価）の順次実行処理を並列化することの可否と、その際のリスクについて分析したものです。

## 現状の実装

### 現在の実装（順次実行）

**実装ファイル**: `ai-agent-server/services/patent_whitespace_service.py`

**関数**: `execute_whitespace_clearance_stream()`

**処理方式**:

- **順次実行**: バッチを 1 つずつ順番に処理
- **SSE ストリーミング**: リアルタイムで進捗を yield
- **keepalive イベント**: 3 分間隔で送信（タイムアウト対策）

**処理フロー**:

```python
for batch_index in range(batch_count):
    # バッチ進行中イベント送信
    yield {"type": "batch_progress", ...}

    # keepaliveタスク起動
    keepalive_task = asyncio.create_task(...)

    # MCP Server呼び出し（バッチ単位、順次実行）
    batch_result = await call_mcp_whitespace_clearance(...)

    # keepaliveタスク停止
    keepalive_task.cancel()

    # バッチ完了イベント送信
    yield {"type": "batch_complete", ...}
```

**処理時間**: 約 15-20 分/100 件（5 バッチ × 3-4 分、順次実行）

### 参考実装（特許クリアランスの並列実行）

**実装ファイル**: `ai-agent-server/services/patent_clearance_service.py`

**関数**: `execute_clearance_batch_analysis()`

**処理方式**:

- **並列実行**: `asyncio.gather()` + `asyncio.Semaphore(3)` により最大 3 バッチまで並列実行
- **進捗通知**: System Server への POST リクエスト（SSE 経由）
- **処理時間**: 約 3-4 分/100 件（3 並列実行時）

---

## 並列化の可否

### 技術的には可能

並列化は技術的には可能です。特許クリアランスの実装を参考に、以下のように実装できます：

```python
# バッチタスクリストを作成
batch_tasks = []
for batch_index in range(batch_count):
    task_coro = process_batch(...)
    batch_tasks.append(task_coro)

# 全バッチを並列実行
batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)
```

### 処理時間の改善

**現在（順次実行）**:

- 100 件の場合: 約 15-20 分（5 バッチ × 3-4 分）

**並列化後（5 並列実行）**:

- 100 件の場合: 約 3-4 分（5 バッチを並列実行、GPT-5-mini 対応: TPM 500K により 5 並列が可能）
- **改善率**: 約 75-80% 短縮

---

## 並列化のリスクと課題

### 1. SSE ストリーミングとの整合性

**リスク**: 並列実行時にイベントの順序が保証されない

**現状の問題**:

- 現在は順次 `yield` しているため、イベントの順序が保証されている
- 並列実行時は、完了したバッチから順不同でイベントが送信される可能性がある

**影響**:

- Frontend での進捗表示が不正確になる可能性
- バッチ完了イベントの順序が前後する

**対策**:

```python
# バッチ完了イベントにバッチインデックスを含める
yield {
    "type": "batch_complete",
    "batch_index": batch_index,  # 順序を保証するため
    "message": f"バッチ {batch_index + 1}/{batch_count} が完了しました",
    ...
}

# Frontend側でバッチインデックスに基づいて順序を整理
```

### 2. keepalive イベントの管理

**リスク**: 並列実行時は複数の keepalive タスクが同時に動く

**現状の問題**:

- 現在は 1 つのバッチごとに 1 つの keepalive タスクを起動
- 並列実行時は、同時に複数の keepalive タスクが動く（例: 5 並列 → 5 つの keepalive タスク）

**影響**:

- keepalive イベントが重複して送信される可能性
- イベントの管理が複雑になる

**対策**:

```python
# グローバルなkeepaliveタスクを1つだけ起動
keepalive_task = asyncio.create_task(
    _send_keepalive_events(
        queue=keepalive_queue,
        interval=keepalive_interval,
        task_id=task_id,
        thread_id=thread_id,
        batch_index=None,  # グローバルなkeepalive
        batch_count=batch_count,
    )
)

# 全バッチ完了後に停止
keepalive_task.cancel()
```

### 3. 進捗通知の確実性

**リスク**: 並列実行時は進捗通知のタイミングが不正確になる可能性

**現状の問題**:

- 順次実行では、各バッチ完了時に確実に進捗を通知できる
- 並列実行時は、完了したバッチから順不同で進捗が更新される

**影響**:

- 進捗パーセンテージが不正確になる可能性
- ユーザーへの進捗表示が不安定になる

**対策**:

```python
# ロックを使って進捗を安全に更新
async with progress_lock:
    completed_batches_count["value"] += 1
    current_completed = completed_batches_count["value"]
    progress_percentage = int((current_completed / batch_count) * 100)

    # 進捗通知
    yield {
        "type": "batch_complete",
        "progress_percentage": progress_percentage,
        ...
    }
```

### 4. Azure OpenAI API のレート制限

**リスク**: 並列実行数が多すぎるとレート制限に引っかかる

**現状の設定**:

```python
MAX_CONCURRENT_BATCHES = 5  # GPT-5-mini対応: TPM 500Kにより5並列が可能
```

**影響**:

- レート制限エラーが発生する可能性
- 処理が失敗する可能性

**対策**:

- 並列実行数を適切に設定（現在は 5 並列）
- レート制限エラー時のリトライ処理を実装
- エクスポネンシャルバックオフを実装

### 5. エラーハンドリングの複雑化

**リスク**: 並列実行時のエラー処理が複雑になる

**現状の問題**:

- 順次実行では、エラーが発生したバッチを個別に処理できる
- 並列実行時は、複数のバッチが同時に失敗する可能性がある

**影響**:

- エラーメッセージが複雑になる
- デバッグが困難になる

**対策**:

```python
# エラーも例外として返却
batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)

# エラーを個別に処理
for result in batch_results:
    if isinstance(result, Exception):
        logger.error(f"Batch execution failed: {result}")
        failed_batches.append(str(result))
        continue

    if result.get("success"):
        # 成功した場合のみ結果をマージ
        all_items.extend(result.get("items", []))
```

### 6. メモリ使用量の増加

**リスク**: 並列実行時はメモリ使用量が増加する

**影響**:

- 大量のバッチを並列実行すると、メモリ使用量が増加する可能性
- サーバーのリソースを圧迫する可能性

**対策**:

- 並列実行数を適切に設定（現在は 5 並列）
- メモリ使用量を監視
- 必要に応じて並列実行数を調整

---

## 並列化実装案

### 実装方針

1. **SSE ストリーミングを維持**: リアルタイム進捗通知を維持
2. **並列実行を実装**: `asyncio.gather()` + `asyncio.Semaphore()` を使用
3. **進捗通知の改善**: ロックを使って進捗を安全に更新
4. **keepalive の最適化**: グローバルな keepalive タスクを 1 つだけ起動

### 実装コード例

```python
async def execute_whitespace_clearance_stream_parallel(
    task_id: str,
    thread_id: str,
    provisional_claims: list[str],
    similar_patents: Dict[str, Any],
):
    """
    Phase 2: 新規性評価を実行（SSE ストリーミング版、並列実行対応）
    """
    try:
        # タスク取得
        task = get_task(task_id)
        if not task:
            raise Exception(f"Task not found: {task_id}")

        # タスク更新（Phase 2開始）
        task["status"] = "PHASE2_PROCESSING"

        # 接続確立イベント
        yield {
            "type": "connected",
            "message": "新規性評価を開始します",
            "task_id": task_id,
            "thread_id": thread_id,
        }

        # Phase 1の結果から特許番号リストを抽出
        patents = similar_patents.get("patents", [])
        target_patent_numbers = [p["patent_number"] for p in patents]
        total_patents = len(target_patent_numbers)

        if not target_patent_numbers:
            raise Exception("No patents found in Phase 1 results")

        # バッチ処理の準備
        batch_size = BATCH_SIZE
        batch_count = (total_patents + batch_size - 1) // batch_size

        # バッチ処理開始イベント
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

        # バッチ処理の並列実行
        semaphore = asyncio.Semaphore(MAX_CONCURRENT_BATCHES)
        completed_batches_count = {"value": 0}
        progress_lock = asyncio.Lock()

        # グローバルなkeepaliveタスクを1つだけ起動
        keepalive_interval = 180  # 3分ごとにkeepaliveを送信
        keepalive_queue = asyncio.Queue()
        keepalive_task = asyncio.create_task(
            _send_keepalive_events_global(
                queue=keepalive_queue,
                interval=keepalive_interval,
                task_id=task_id,
                thread_id=thread_id,
                batch_count=batch_count,
            )
        )

        # 結果の集約用
        all_items = []
        total_high_novelty = 0
        total_low_novelty = 0
        failed_batches = []

        # バッチタスクリストを作成
        batch_tasks = []
        for batch_index in range(batch_count):
            start_idx = batch_index * batch_size
            end_idx = min((batch_index + 1) * batch_size, total_patents)
            batch_patent_numbers = target_patent_numbers[start_idx:end_idx]

            # バッチタスクを作成
            task_coro = process_batch_parallel(
                batch_index=batch_index,
                batch_count=batch_count,
                batch_patent_numbers=batch_patent_numbers,
                provisional_claims=provisional_claims,
                thread_id=thread_id,
                task_id=task_id,
                total_patents=total_patents,
                batch_size=batch_size,
                semaphore=semaphore,
                completed_batches_count=completed_batches_count,
                progress_lock=progress_lock,
                keepalive_queue=keepalive_queue,  # keepaliveキューを共有
            )
            batch_tasks.append(task_coro)

        # 全バッチを並列実行
        batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)

        # keepaliveタスクを停止
        keepalive_task.cancel()
        try:
            await keepalive_task
        except asyncio.CancelledError:
            pass

        # keepaliveキューから全てのイベントをyield
        while not keepalive_queue.empty():
            keepalive_event = await keepalive_queue.get()
            yield keepalive_event

        # 結果をマージ
        for result in batch_results:
            if isinstance(result, Exception):
                logger.error(f"Batch execution failed: {result}")
                failed_batches.append(str(result))
                continue

            if result.get("success"):
                all_items.extend(result.get("items", []))
                total_high_novelty += result.get("high_novelty_count", 0)
                total_low_novelty += result.get("low_novelty_count", 0)
            else:
                failed_batches.append(
                    f"Batch {result.get('batch_index', '?') + 1}: {result.get('error', 'Unknown error')}"
                )

        # バッチ完了イベントを順序通りにyield（完了したバッチから）
        # 注意: 並列実行のため、完了順序は前後する可能性がある
        for batch_index in range(batch_count):
            # 該当するバッチの結果を探す
            batch_result = None
            for result in batch_results:
                if isinstance(result, Exception):
                    continue
                if result.get("batch_index") == batch_index:
                    batch_result = result
                    break

            if batch_result and batch_result.get("success"):
                yield {
                    "type": "batch_complete",
                    "batch_index": batch_index,  # 順序を保証するため
                    "message": f"バッチ {batch_index + 1}/{batch_count} が完了しました",
                    "progress_percentage": int(((batch_index + 1) / batch_count) * 100),
                    ...
                }

        # 新規性スコアでソート
        all_items.sort(key=lambda x: x.get("novelty_score", 0), reverse=True)

        # 完了イベント
        yield {
            "type": "complete",
            "message": f"新規性評価が完了しました（分析: {len(all_items)}件）",
            "result": {
                "items": all_items,
                "total_patents": len(all_items),
                "high_novelty_count": total_high_novelty,
                "low_novelty_count": total_low_novelty,
            },
            "progress_percentage": 100,
        }

    except Exception as e:
        logger.error(f"Phase 2 Stream execution error: {e}")
        update_task_status(task_id, "ERROR", str(e))
        yield {
            "type": "error",
            "message": f"新規性評価中にエラーが発生しました: {str(e)}",
            "error": str(e),
        }
```

---

## 推奨事項

### 1. 並列化を実装する場合

**メリット**:

- 処理時間の大幅な短縮（約 75-80% 短縮）
- ユーザー体験の向上

**デメリット**:

- 実装の複雑化
- 進捗通知の確実性が若干低下する可能性
- デバッグの難易度が上がる

**推奨**:

- **並列化を実装することを推奨**
- ただし、以下の対策を実装する必要がある：
  1. 進捗通知の改善（ロックを使用）
  2. keepalive の最適化（グローバルな keepalive タスク）
  3. エラーハンドリングの強化
  4. レート制限対策

### 2. 段階的な実装

**Phase 1**: 小規模な並列実行（3 並列）から開始

- リスクを最小限に抑える
- 動作確認を徹底する

**Phase 2**: 並列実行数を増やす（5 並列）

- Phase 1 で問題がなければ、並列実行数を増やす
- GPT-5-mini 対応: TPM 500K により 5 並列が可能

### 3. フォールバック機能

**実装**:

- 並列実行が失敗した場合、順次実行にフォールバック
- 環境変数で並列実行の有効/無効を切り替え可能にする

```python
# 環境変数で並列実行を制御
ENABLE_PARALLEL_EXECUTION = os.getenv("ENABLE_PARALLEL_EXECUTION", "true").lower() == "true"

if ENABLE_PARALLEL_EXECUTION:
    # 並列実行
    batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)
else:
    # 順次実行（フォールバック）
    batch_results = []
    for task_coro in batch_tasks:
        result = await task_coro
        batch_results.append(result)
```

---

## まとめ

### 並列化の可否

**結論**: **技術的には可能**

### リスク

1. **SSE ストリーミングとの整合性**: イベントの順序が保証されない（対策: バッチインデックスを含める）
2. **keepalive イベントの管理**: 複数の keepalive タスクが同時に動く（対策: グローバルな keepalive タスク）
3. **進捗通知の確実性**: 進捗が不正確になる可能性（対策: ロックを使用）
4. **Azure OpenAI API のレート制限**: レート制限に引っかかる可能性（対策: 並列実行数を適切に設定）
5. **エラーハンドリングの複雑化**: エラー処理が複雑になる（対策: `return_exceptions=True` を使用）
6. **メモリ使用量の増加**: メモリ使用量が増加する可能性（対策: 並列実行数を適切に設定）

### 推奨事項

1. **並列化を実装することを推奨**（処理時間の大幅な短縮）
2. **段階的な実装**（3 並列 → 5 並列）
3. **フォールバック機能**（並列実行失敗時に順次実行にフォールバック）
4. **十分なテスト**（並列実行時の動作確認を徹底）

### 期待される効果

- **処理時間**: 約 15-20 分 → 約 3-4 分（約 75-80% 短縮）
- **ユーザー体験**: 大幅に向上
- **システム負荷**: 若干増加（並列実行数の制御により適切に管理可能）

---

## 実装完了

### 実装日

2025-01-XX

### 実装内容

1. **`process_batch_stream()` 関数を追加**: SSE ストリーミング対応の並列実行用ヘルパー関数
2. **`_send_keepalive_events_global()` 関数を追加**: グローバルな keepalive イベント送信関数
3. **`execute_whitespace_clearance_stream()` 関数を並列実行に変更**:
   - `asyncio.gather()` + `asyncio.Semaphore()` を使用した並列実行
   - バッチ完了イベントを順序通りに yield（batch_index で順序を保証）
   - グローバルな keepalive タスクを 1 つだけ起動

### 変更ファイル

- `ai-agent-server/services/patent_whitespace_service.py`

### 主な変更点

1. **並列実行の実装**:

   ```python
   # バッチタスクリストを作成
   batch_tasks = []
   for batch_index in range(batch_count):
       task_coro = process_batch_stream(...)
       batch_tasks.append(task_coro)

   # 全バッチを並列実行
   batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)
   ```

2. **グローバルな keepalive タスク**:

   ```python
   # グローバルなkeepaliveタスクを1つだけ起動
   keepalive_task = asyncio.create_task(
       _send_keepalive_events_global(...)
   )
   ```

3. **バッチ完了イベントの順序保証**:
   ```python
   # バッチ完了イベントを順序通りにyield（batch_indexで順序を保証）
   for batch_index in range(batch_count):
       batch_result = find_batch_result(batch_results, batch_index)
       if batch_result:
           yield {"type": "batch_complete", "batch_index": batch_index, ...}
   ```

### テスト項目

- [ ] 並列実行時の処理時間が短縮されることを確認
- [ ] バッチ完了イベントが順序通りに送信されることを確認
- [ ] keepalive イベントが適切に送信されることを確認
- [ ] エラーハンドリングが正しく動作することを確認
- [ ] 進捗通知が正確に表示されることを確認
