# ホワイトスペース探索の処理フロー分析

## 概要

特許ホワイトスペース探索は、2 段階のワークフロー（Phase 1: 類似特許探索、Phase 2: 新規性評価）で構成される機能です。本ドキュメントでは、現在の実装における処理フローを詳細に分析します。

## システム構成

```
[Frontend] → [System Server] → [AI Agent Server] → [MCP Server]
                ↓
          [PostgreSQL]
          (タスク状態管理)
                ↓
          [SSE通知]
          (進捗リアルタイム表示)
```

### 各コンポーネントの役割

- **Frontend**: React/Vite、UI 表示、ユーザー入力、進捗表示
- **System Server**: Node.js/Hono、API Gateway、タスク管理、SSE 進捗通知
- **AI Agent Server**: Python/FastAPI、ワークフロー制御、MCP Server 呼び出し
- **MCP Server**: Python/FastAPI、Azure AI Search 統合、Azure OpenAI 統合、新規性評価ロジック

## Phase 1: 類似特許探索の処理フロー

### 1. ユーザー操作

1. ユーザーが「特許ホワイトスペース探索」AI Agent を選択
2. 仮請求項リストを入力（動的追加/削除可能）
3. 「類似特許を探索」ボタンをクリック

### 2. Frontend 処理

**ファイル**: `frontend/src/components/pages/talk-room/parts/chat-box/parts/message-input/index.tsx`

- 入力バリデーション（最低 1 つの仮請求項が必要）
- System Server にメッセージ送信: `POST /api/threads/:threadId/messages`
  ```typescript
  {
    content: "ホワイトスペース探索をお願いします",
    agentType: "PATENT_WHITESPACE",
    agentOptions: {
      provisionalClaims: ["仮請求項1", "仮請求項2", ...],
      phase: "PHASE1_SEARCH"
    }
  }
  ```

### 3. System Server 処理

**ファイル**: `system-server/src/services/agentDispatcher.ts`

- `AgentDispatcher.processPatentWhitespace()` が呼び出される
- `phase === "PHASE1_SEARCH"` の場合、Phase 1 処理を実行

**ファイル**: `system-server/src/services/patentWhitespace.ts`

- `executeWhitespaceSearch()` 関数が実行される
- 処理フロー:
  1. タスク ID を生成: `patent_whitespace_${Date.now()}`
  2. `PatentWhitespaceTask` を DB に作成（status: `PHASE1_SEARCHING`）
  3. AI Agent Server の Phase 1 API を呼び出し: `POST /patent-whitespace/search`
  4. タイムアウト設定: 10 分（600 秒）
  5. レスポンスを受け取り、DB を更新（status: `PHASE1_COMPLETED`）
  6. 類似特許リストを `similarPatents` フィールドに保存

### 4. AI Agent Server 処理

**ファイル**: `ai-agent-server/api/routes/patent_whitespace.py`

- `/patent-whitespace/search` エンドポイントが呼び出される
- `execute_whitespace_search()` 関数を実行

**ファイル**: `ai-agent-server/services/patent_whitespace_service.py`

- `execute_whitespace_search()` 関数の処理:
  1. タスクを作成（メモリストア）
  2. MCP Server の `/api/v1/mcp/patent/whitespace-search` を呼び出し
  3. レスポンスを受け取り、タスクを更新
  4. System Server に結果を返却

### 5. MCP Server 処理

**ファイル**: `mcp-server/app/api/api_v1/mcp/routers/patent.py`

- `/api/v1/mcp/patent/whitespace-search` エンドポイントが呼び出される
- `WhitespaceSearchUsecase` が実行される

**処理内容**:

1. Azure AI Search でベクトル検索を実行
2. 類似度上位 1000 件の特許を取得
3. 再ランキング実行（オプション、デフォルト有効）
4. レスポンス返却:
   ```json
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

### 6. 結果表示

- Frontend で類似特許リストをテーブル表示
- 「新規性評価を実行」ボタンを表示
- 「仮請求項を修正して再検索」ボタンを表示

## Phase 2: 新規性評価の処理フロー

### 1. ユーザー操作

1. 類似特許リストを確認
2. 「新規性評価を実行」ボタンをクリック

### 2. Frontend 処理

**ファイル**: `frontend/src/components/pages/talk-room/parts/patent-whitespace-message/index.tsx`

- System Server にメッセージ送信: `POST /api/threads/:threadId/messages`
  ```typescript
  {
    content: "新規性評価を実行してください",
    agentType: "PATENT_WHITESPACE",
    agentOptions: {
      phase: "PHASE2_CLEARANCE",
      relatedTaskId: "xxxxxxxx", // Phase 1のタスクID
      targetPatentNumbers: ["JP2024-123456", ...] // Phase 1で取得した特許番号リスト
    }
  }
  ```

### 3. System Server 処理

**ファイル**: `system-server/src/services/agentDispatcher.ts`

- `processPatentWhitespace()` が呼び出される
- `targetPatentNumbers` と `relatedTaskId` が存在する場合、Phase 2 処理を実行

**ファイル**: `system-server/src/services/patentWhitespace.ts`

- `executeWhitespaceClearanceBackground()` 関数が実行される（SSE ストリーミング版）
- 処理フロー:
  1. Phase 1 のタスクを取得
  2. ステータスを更新（status: `PHASE2_PROCESSING`）
  3. AI Agent Server の Stream API を呼び出し: `POST /patent-whitespace/clearance-stream`
  4. **重要**: undici Agent の dispatcher を使用:
     - `headersTimeout: 600000ms` (10 分): レスポンスヘッダー受信までの待機時間
     - `bodyTimeout: 0` (無制限): SSE ストリーミングではパケット間タイムアウトを無効化
  5. SSE ストリームを読み取り、進捗イベントを処理
  6. `handleProgressEvent()` で各イベントを処理:
     - `batch_start`: バッチ処理開始
     - `batch_progress`: バッチ進行中
     - `batch_complete`: バッチ完了
     - `batch_error`: バッチエラー
     - `complete`: 全処理完了
     - `error`: エラー発生
  7. 完了時に `PatentWhitespaceTask` を更新（status: `COMPLETED`）
  8. `PatentWhitespaceTaskDetail` に各対比表を保存

### 4. AI Agent Server 処理

**ファイル**: `ai-agent-server/api/routes/patent_whitespace.py`

- `/patent-whitespace/clearance-stream` エンドポイントが呼び出される
- `execute_whitespace_clearance_stream()` 関数を実行（async generator）

**ファイル**: `ai-agent-server/services/patent_whitespace_service.py`

- `execute_whitespace_clearance_stream()` 関数の処理:
  1. Phase 1 の結果から特許番号リストを抽出
  2. **バッチ処理の準備**:
     - `BATCH_SIZE = 20` (GPT-5-mini 対応: コンテキスト長 400K により可能)
     - `MAX_CONCURRENT_BATCHES = 5` (GPT-5-mini 対応: TPM 500K により可能)
     - バッチ数を計算: `batch_count = (total_patents + batch_size - 1) // batch_size`
  3. **接続確立イベント**を yield: `{"type": "connected", ...}`
  4. **バッチ処理開始イベント**を yield: `{"type": "batch_start", ...}`
  5. **グローバル keepalive タスク**を起動（3 分間隔で keepalive イベントを送信）
  6. **並列バッチ処理**:
     - `asyncio.Semaphore(MAX_CONCURRENT_BATCHES)` で同時実行数を制御
     - `process_batch_stream()` 関数で各バッチを処理
     - `asyncio.gather(*batch_tasks, return_exceptions=True)` で並列実行
  7. **各バッチ処理** (`process_batch_stream()`):
     - MCP Server の `/api/v1/mcp/patent/whitespace-clearance` を呼び出し（最大 20 件）
     - 完了バッチカウンターを更新（ロックを使用）
     - 進捗率を計算: `progress_percentage = int((completed / batch_count) * 100)`
  8. **バッチ完了イベント**を順序通りに yield（`batch_index`で順序を保証）
  9. **結果をマージ**:
     - 全バッチの結果を結合
     - 新規性スコアでソート（降順）
     - 統計情報を算出（`high_novelty_count`, `low_novelty_count`）
  10. **完了イベント**を yield: `{"type": "complete", "result": {...}}`

### 5. MCP Server 処理

**ファイル**: `mcp-server/app/api/api_v1/mcp/routers/patent.py`

- `/api/v1/mcp/patent/whitespace-clearance` エンドポイントが呼び出される
- `WhitespaceClearanceUsecase` が実行される

**処理内容**:

1. 仮請求項から構成要素リストを生成
2. 各特許との技術的差異点を分析（Azure OpenAI 利用）
3. **新規性スコア（0-100 点）を算出**:
   - 70-100 点: 高新規性（技術的差異が明確）
   - 30-69 点: 中程度の新規性（部分的な差別化が可能）
   - 0-29 点: 低新規性（既存特許と類似、競合リスクが高い）
4. 対比表 JSON 生成（`items → comparison_tables → claim_details` の階層構造）
5. レスポンス返却:
   ```json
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
     "total_patents": 20,
     "high_novelty_count": 15,
     "low_novelty_count": 2
   }
   ```

**重要制約**:

- `target_patent_numbers` は最大 20 件まで（Azure OpenAI API のトークン制限）
- バッチサイズは 20 件に設定（GPT-5-mini 対応）

### 6. 結果表示

- Frontend で SSE 接続（`usePatentWhitespaceProgress` hook）でリアルタイム進捗受信
- 進捗表示 UI: スピナー、プログレスバー、バッチ情報（X/Y 件、進捗%）
- 新規性評価結果テーブルを表示（特許番号、特許名、新規性スコア、要約、詳細ボタン、リンク）
- 統計情報バッジ（総特許数、高新規性特許数、低新規性特許数）を表示

## データフロー

### Phase 1: 類似特許探索

```
[User Input]
  ↓
[Frontend] → POST /api/threads/:threadId/messages
  ↓
[System Server] → executeWhitespaceSearch()
  ↓
  → PatentWhitespaceTask作成 (PHASE1_SEARCHING)
  ↓
  → POST /patent-whitespace/search
  ↓
[AI Agent Server] → execute_whitespace_search()
  ↓
  → POST /api/v1/mcp/patent/whitespace-search
  ↓
[MCP Server] → Azure AI Search ベクトル検索
  ↓
  → 類似度上位1000件取得
  ↓
[AI Agent Server] ← レスポンス
  ↓
[System Server] ← レスポンス
  ↓
  → PatentWhitespaceTask更新 (PHASE1_COMPLETED)
  ↓
[Frontend] ← 類似特許リスト表示
```

### Phase 2: 新規性評価

```
[User Click]
  ↓
[Frontend] → POST /api/threads/:threadId/messages
  ↓
[System Server] → executeWhitespaceClearanceBackground()
  ↓
  → PatentWhitespaceTask更新 (PHASE2_PROCESSING)
  ↓
  → POST /patent-whitespace/clearance-stream (SSE)
  ↓
[AI Agent Server] → execute_whitespace_clearance_stream()
  ↓
  → バッチ分割 (20件ずつ)
  ↓
  → 並列実行 (最大5バッチ同時)
  ↓
    → [バッチ1] POST /api/v1/mcp/patent/whitespace-clearance
    → [バッチ2] POST /api/v1/mcp/patent/whitespace-clearance
    → [バッチ3] POST /api/v1/mcp/patent/whitespace-clearance
    → [バッチ4] POST /api/v1/mcp/patent/whitespace-clearance
    → [バッチ5] POST /api/v1/mcp/patent/whitespace-clearance
  ↓
[MCP Server] → Azure OpenAI 新規性評価
  ↓
  → 新規性スコア算出 (0-100点)
  ↓
[AI Agent Server] ← バッチ結果
  ↓
  → SSEイベント送信 (batch_complete, progress)
  ↓
[System Server] ← SSEストリーム
  ↓
  → handleProgressEvent() で処理
  ↓
  → PatentWhitespaceTask更新 (COMPLETED)
  ↓
  → PatentWhitespaceTaskDetail保存
  ↓
[Frontend] ← SSE進捗通知
  ↓
  → 新規性評価結果表示
```

## 重要な設計ポイント

### 1. 2 段階ワークフロー

- **Phase 1**: 類似特許探索（最大 1000 件）
- **Phase 2**: 新規性評価（ユーザー承認後）

### 2. バッチ処理

- **バッチサイズ**: 20 件（GPT-5-mini 対応、コンテキスト長 400K により可能）
- **並列実行数**: 最大 5 バッチ（GPT-5-mini 対応、TPM 500K により可能）
- **処理時間の改善**: 逐次処理（25 分）→ 並列処理（約 5 分、80%短縮）

### 3. SSE ストリーミング

- **リアルタイム進捗通知**: バッチ処理の進行状況をリアルタイムで配信
- **タイムアウト対策**: undici Agent の dispatcher を使用
  - `headersTimeout: 600000ms` (10 分)
  - `bodyTimeout: 0` (無制限、SSE ストリーミングに必須)
- **keepalive イベント**: 3 分間隔で送信（長時間処理時のタイムアウト防止）

### 4. エラーハンドリング

- **部分成功を許容**: 一部バッチが失敗しても処理を継続
- **エラー通知**: バッチエラー時も進捗通知でユーザーに通知
- **リトライ機構**: MCP Server 呼び出し時のエラーはリトライ（最大 3 回）

### 5. データベース設計

- **PatentWhitespaceTask**: タスクの基本情報と Phase 1/Phase 2 の結果を保存
- **PatentWhitespaceTaskDetail**: 各対比表の詳細情報を保存（`comparisonId`でユニーク）

## 処理時間の目安

### Phase 1: 類似特許探索

- **処理時間**: 10-30 秒程度（再ランキング有効時）
- **タイムアウト**: 10 分（600 秒）

### Phase 2: 新規性評価

- **バッチサイズ**: 20 件
- **1 バッチあたりの処理時間**: 約 1 分
- **並列実行数**: 最大 5 バッチ
- **100 件の場合**: 約 5 分（5 バッチ × 1 分、5 並列）
- **1000 件の場合**: 約 50 分（50 バッチ × 1 分、5 並列）
- **タイムアウト**: 30 分（1800 秒）

## 改善点と今後の課題

### 1. 処理時間の最適化

- バッチサイズの動的調整（エラー発生時に自動縮小）
- 並列実行数の動的調整（Azure OpenAI API のレート制限に応じて）

### 2. エラー処理の強化

- JSON 解析エラーの自動修復（既に実装済み）
- タイムアウトエラーの詳細なログ出力

### 3. パフォーマンス最適化

- 類似特許データのキャッシュ（特許データのみ）

### 4. リアルタイム進捗通知の強化

- WebSocket への移行（SSE の代替）
- より詳細な進捗情報の提供

## まとめ

ホワイトスペース探索の処理フローは、2 段階のワークフローとバッチ処理、SSE ストリーミングを組み合わせた堅牢な設計となっています。特に Phase 2 の新規性評価では、並列バッチ処理により処理時間を大幅に短縮し、SSE ストリーミングによりリアルタイムな進捗通知を実現しています。

現在の実装では、GPT-5-mini の性能を最大限に活用し、バッチサイズ 20 件、最大 5 並列実行により、効率的な処理を実現しています。
