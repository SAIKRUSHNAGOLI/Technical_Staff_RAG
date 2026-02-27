# キーワード特許クリアランス SSE 化 要件定義書

- 作成日: 2025-12-24
- 対応チケット: AAA-287

## 概要

キーワード特許クリアランス機能を**同期処理パターン**から**非同期処理パターン（SSE + バックグラウンドジョブ）**に移行します。これにより、タイムアウト問題を解消し、リアルタイムの進捗表示を実現します。

## 背景・目的

### 現在の実装（同期処理パターン）

```
Frontend → System Server → AI Agent Server → MCP Server
           ↓ (30分タイムアウト待機)
           ↓
       結果返却
```

- **処理方式**: 同期処理（ブロッキング）
- **タイムアウト**: 30分（System Server側: AbortSignal.timeout(1800000)）
- **問題点**:
  - 対象特許数が多い場合（100件以上）、30分を超える可能性がある
  - 進行状況が一切表示されない
  - タイムアウトエラーが発生すると、途中結果が失われる
  - ユーザーはブラウザをリロードすると進捗が分からない

### 目指す実装（非同期処理パターン）

```
Frontend → System Server (即座に応答) → Background Job (SSE) → AI Agent Server → MCP Server
                                            ↓ リアルタイム進捗更新
                                            ↓
                                    Frontend ポーリング
```

- **処理方式**: 非同期処理（fire-and-forget + SSE ストリーミング）
- **タイムアウト**: 無制限（bodyTimeout: 0）
- **メリット**:
  - 30分以上の処理にも対応可能
  - バッチごとの進捗をリアルタイムで表示
  - エラー発生時も途中結果を保持
  - 既存実装（通常の特許クリアランス）との一貫性

---

## 現在の問題点

### 1. タイムアウトリスク

**現状**:
- System Server側: 30分タイムアウト（`AbortSignal.timeout(1800000)`）
- AI Agent Server側: バッチ単位で5分タイムアウト（MCP Server呼び出し）

**問題**:
- 対象特許数が100件の場合:
  - バッチサイズ20件 × 5バッチ = 処理時間約20-30分
  - **タイムアウトギリギリまたは超過のリスク**
- 200件以上の場合:
  - **確実に30分を超える**
  - タイムアウトエラーが発生し、全結果が失われる

### 2. 進行状況が見えない

**現状**:
- ユーザーは「処理中です…」というメッセージしか見えない
- 何%完了したか、あと何分かかるか分からない
- 処理が止まっているのか、進行しているのか判断できない

**影響**:
- ユーザー体験の低下
- 不安感、ストレス
- ブラウザをリロードしたくなる衝動（実際にリロードすると進捗が分からない）

### 3. 既存実装との不統一

**現状**:
- **通常の特許クリアランス（Patent Clearance）**: SSE ストリーミング対応済み（v2.0、2025-12-18実装）
- **キーワード特許クリアランス（Keyword Clearance）**: 同期処理のまま

**問題**:
- 実装パターンが不統一で、メンテナンス性が低下
- ドキュメントの一貫性が保たれない
- 将来的な拡張時に混乱が生じる

---

## SSE化による改善要件

### 1. タイムアウト無制限化

**要件**:
- System Server → AI Agent Server（SSE）:
  - `headersTimeout: 600000`（10分、レスポンスヘッダー受信まで）
  - `bodyTimeout: 0`（**無制限**、SSEパケット間の遅延をチェックしない）
- AI Agent Server → MCP Server:
  - `httpx.AsyncClient(timeout=1800.0)`（30分、バッチ処理全体）

**期待効果**:
- 30分以上の処理にも対応可能（200件、500件、1000件でもOK）
- タイムアウトエラーが発生しない

### 2. リアルタイム進捗表示

**要件**:
- バッチごとの進捗率を表示
  - 例: 「バッチ 3/10 完了（60件中30件分析済み）」
  - 進捗率: `(completed_batches / total_batches) * 100`
- SSEイベントで進捗を配信
  - `batch_start`: バッチ処理開始
  - `batch_progress`: 進捗更新（バッチ完了ごと）
  - `complete`: 全処理完了

**期待効果**:
- ユーザーは進行状況を把握できる
- 安心感、ストレス軽減
- ブラウザをリロードしても進捗を取得可能（タスクステータスから）

### 3. 非同期処理パターン

**要件**:
- System Server:
  - ユーザーメッセージを受け取ったら即座に「処理を開始しました」と応答
  - `executeKeywordClearanceBackground()` をバックグラウンドで起動（fire-and-forget）
- AI Agent Server:
  - SSEストリーミングエンドポイント `/keyword-clearance/execute-stream` を提供
  - async generator で進捗イベントを yield
- Frontend:
  - 即座に「処理開始」メッセージを受け取る
  - ポーリングまたはWebSocketで完了を検知

**期待効果**:
- ユーザーは即座にフィードバックを得られる
- 長時間処理でも応答が返ってくる
- 既存実装（通常の特許クリアランス）と一貫性

### 4. 既存実装との一貫性

**要件**:
- 通常の特許クリアランス（Patent Clearance）と同じアーキテクチャパターンを採用
- SSEイベントタイプ、バッチ処理設計を統一
- Undici Agent設定を統一

**期待効果**:
- コードの再利用性が向上
- ドキュメントの一貫性が保たれる
- メンテナンス性が向上

---

## 機能要件

### 1. SSEストリーミングによる進捗配信

**要件**:
- AI Agent Server は SSE（Server-Sent Events）形式で進捗イベントを配信
- Content-Type: `text/event-stream`
- イベント形式: `data: {json}\n\n`

**SSEイベントタイプ**:

| イベントタイプ | タイミング | データ内容 |
|---------------|-----------|-----------|
| `connected` | 接続確立時 | `{type, message, task_id, thread_id}` |
| `batch_start` | バッチ処理開始時 | `{type, message, batch_info: {total_patents, batch_size, batch_count}}` |
| `batch_progress` | 各バッチ完了時 | `{type, batch_index, completed_count, total_count, progress_percentage}` |
| `complete` | 全処理完了時 | `{type, message, result: {summaryTable, claimEvaluations, totalPatents, matchCount}}` |
| `error` | エラー発生時 | `{type, message, error}` |

### 2. バッチ処理の並列実行

**要件**:
- **バッチサイズ**: 20件（MCP Serverの制約に準拠）
- **最大並列数**: 3～5バッチ（Azure OpenAI APIレート制限対策）
- **並列制御**: `asyncio.Semaphore` + `progress_lock` でスレッドセーフな進捗管理

**進捗率計算**:
```python
progress_percentage = int((completed_batches / total_batches) * 100)
processed_patents = min(completed_batches * batch_size, total_patents)
```

### 3. Undici Agent設定

**要件**:
- System Server → AI Agent Server（SSE）:
  ```typescript
  const agent = new Agent({
    headersTimeout: 600000, // 10分（レスポンスヘッダー受信まで）
    bodyTimeout: 0, // 無制限（SSEパケット間の遅延をチェックしない）
  });
  ```

**重要**: `bodyTimeout: 0` はSSEストリーミングで**必須**。パケット間の遅延でタイムアウトしないようにする。

### 4. バックグラウンドジョブ実行

**要件**:
- System Server:
  - `executeKeywordClearanceBackground()` 関数を実装
  - fire-and-forget方式で起動（`await`しない）
  - SSEストリーム読み取り、イベントハンドリング、DB更新を実行

**処理フロー**:
```typescript
// AgentDispatcher
const task = await createKeywordClearanceTask(...);
executeKeywordClearanceBackground(threadId, userId, taskId, keywords, targetPatentNumbers)
  .catch((error) => console.error("Background job error:", error));
return { aiResponse: "処理を開始しました", taskId, status: "processing" };
```

### 5. SSEイベントハンドラー

**要件**:
- `handleKeywordClearanceProgressEvent()` 関数を実装
- 各SSEイベントに応じてDB更新、ログ出力、AIメッセージ自動生成

**イベントハンドラーの役割**:

| イベント | 処理内容 |
|---------|---------|
| `connected` | ログ出力 |
| `batch_start` | ログ出力（バッチ数表示） |
| `batch_progress` | ログ出力（進捗率表示） |
| `complete` | KeywordClearanceTask更新（status: COMPLETED）、KeywordClearanceTaskDetail保存、AIメッセージ自動生成 |
| `error` | KeywordClearanceTask更新（status: ERROR、errorMessage保存） |

---

## 非機能要件

### 1. 処理時間

**要件**:
- 30分以上の処理でもタイムアウトしない
- SSEストリーミングにより無制限に処理継続

**目安**:
- 20件: 約5分
- 50件: 約10-15分
- 100件: 約20-30分
- 200件以上: 30分以上（タイムアウトなし）

### 2. スケーラビリティ

**要件**:
- 200件以上の特許処理に対応
- 将来的に500件、1000件にも対応可能

**実現方法**:
- バッチサイズ20件 × 並列3～5バッチ = 60～100件/周期
- SSEストリーミングにより処理時間の制限なし

### 3. 信頼性

**要件**:
- バッチ単位でのエラーハンドリング
- 一部のバッチでエラーが発生しても、他のバッチは処理継続
- エラー発生時も途中結果を保持

**実現方法**:
```python
batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)
for result in batch_results:
    if isinstance(result, Exception):
        logger.error(f"Batch error: {result}")
        continue
    all_items.extend(result.get("items", []))
```

---

## ワークフロー（非同期処理パターン）

### 全体フロー

```
1. User: UI上で「キーワード特許クリアランス」AI Agentを選択
2. User: キーワード情報を入力、対象特許番号リストのCSVファイルをアップロード
3. Frontend → System Server: POST /api/threads/:threadId/messages
4. System Server:
   - ユーザーメッセージをDB保存
   - KeywordClearanceTask作成（status: PROCESSING）
   - executeKeywordClearanceBackground() をfire-and-forget起動
   - 即座に "処理を開始しました" メッセージを返却
5. Background Job:
   - AI Agent Serverに SSEストリーミングリクエスト: POST /keyword-clearance/execute-stream
   - Undici Agent使用（headersTimeout: 10分、bodyTimeout: 無制限）
6. AI Agent Server:
   - SSE接続確立、"connected" イベント送信
   - バッチ処理開始（バッチサイズ20件、最大並列3～5バッチ）
   - "batch_start" イベント送信
   - 各バッチを並列実行:
     - MCP Server の /api/v1/mcp/patent/keyword-clearance を呼び出し
     - バッチ完了ごとに "batch_progress" イベント送信（進捗率付き）
7. MCP Server（各バッチで並列実行）:
   - 各対象特許をキーワードベースで分析（Azure OpenAI利用）
   - 一致可能性を算出
   - 対比表データを生成（JSON形式）
   - レスポンス返却
8. AI Agent Server:
   - 全バッチ完了後、"complete" イベント送信
   - 結果データ（summaryTable, claimEvaluations, totalPatents, matchCount）を含む
9. System Server (SSE Event Handler):
   - "connected": ログ出力
   - "batch_start": ログ出力
   - "batch_progress": ログ出力（進捗率表示）
   - "complete":
     - KeywordClearanceTask更新（status: COMPLETED、結果データ保存）
     - saveKeywordClearanceTaskDetails() で詳細データをKeywordClearanceTaskDetailに保存
     - createKeywordClearanceAIMessage() でAI完了メッセージを自動生成
   - "error": エラーハンドリング
10. Frontend:
    - AI完了メッセージを表示
    - 対比表（サマリー表）をテーブル形式で表示
    - 請求項・構成要件ごとの評価リストを表示
```

---

## 参考資料

### 1. 既存実装

- **通常の特許クリアランス（v2.0）**:
  - 要件定義書: `docs/requirements/patent/patent-clearance.md`
  - 設計書: `docs/spec-driven-dev/patent/patent-clearance.md`（非同期処理パターン、2025-12-18実装）
  - AI Agent Server: `ai-agent-server/services/patent_clearance_service.py` - `execute_clearance_stream()`
  - System Server: `system-server/src/services/patentClearance.ts` - `executePatentClearanceBackground()`

- **ホワイトスペース探索**:
  - 設計書: `docs/spec-driven-dev/patent/patent-white-space-search.md`
  - AI Agent Server: `ai-agent-server/services/patent_whitespace_service.py` - `execute_whitespace_clearance_stream()`
  - System Server: `system-server/src/services/patentWhitespace.ts` - `executeWhitespaceClearanceBackground()`

### 2. 既存のキーワードクリアランス実装

- **キーワード特許クリアランス（現行）**:
  - 要件定義書: `docs/requirements/patent/keyword-clearance.md`
  - 設計書: `docs/spec-driven-dev/patent/keyword-clearance.md`（同期処理パターン）
  - AI Agent Server: `ai-agent-server/services/keyword_clearance_service.py` - `execute_keyword_clearance_analysis()`
  - System Server: `system-server/src/services/keywordClearance.ts` - `executeKeywordClearance()`
  - MCP Server: `mcp-server/app/api/api_v1/mcp/routers/patent.py` - `keyword-clearance` エンドポイント

---

## まとめ

本要件定義書では、キーワード特許クリアランス機能の**同期処理パターン**から**非同期処理パターン（SSE + バックグラウンドジョブ）**への移行要件を定義しました。

### 主要な改善ポイント

1. **タイムアウト無制限化**: 30分以上の処理にも対応可能
2. **リアルタイム進捗表示**: バッチごとの進捗をユーザーに提示
3. **非同期処理パターン**: fire-and-forget方式で即座の応答
4. **既存実装との一貫性**: 通常の特許クリアランス（v2.0）と同じアーキテクチャ

### 成功基準

- ✅ 200件以上の特許処理でもタイムアウトしない
- ✅ バッチごとの進捗率がリアルタイムで表示される
- ✅ ユーザーは即座に「処理開始」フィードバックを得られる
- ✅ エラー発生時も途中結果が保持される
- ✅ 既存の通常の特許クリアランス（v2.0）と一貫したアーキテクチャ

この要件に基づいて詳細設計（`docs/spec-driven-dev/patent/keyword-clearance-sse.md`）を作成し、段階的に実装を進めます。
