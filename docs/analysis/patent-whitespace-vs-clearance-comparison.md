# ホワイトスペース探索 vs 特許クリアランス AI エージェント機能 処理フロー比較分析

## 概要

本ドキュメントは、特許ホワイトスペース探索 AI エージェント機能と特許クリアランス AI エージェント機能の処理フローを詳細に比較分析したものです。

## 比較サマリー

| 項目                    | ホワイトスペース探索                              | 特許クリアランス                     |
| ----------------------- | ------------------------------------------------- | ------------------------------------ |
| **ワークフロー構造**    | 2 段階（Phase 1 → Phase 2）                       | 1 段階（同期処理）                   |
| **入力データ**          | 仮請求項リスト                                    | 発明製品説明 + 特許番号リスト（CSV） |
| **バッチ処理**          | あり（Phase 2 のみ、順次実行）                    | あり（並列実行）                     |
| **SSE 進捗通知**        | あり（Phase 2 のみ）                              | あり（バッチ処理時）                 |
| **MCP Server 呼び出し** | 2 種類（whitespace_search, whitespace_clearance） | 1 種類（clearance）                  |
| **処理時間**            | Phase 1: 15-40 秒、Phase 2: 3-4 分/100 件         | 3-4 分/100 件（バッチ処理時）        |
| **ユーザー承認**        | あり（Phase 1 完了後）                            | なし（一括処理）                     |
| **データ構造**          | 新規性スコア（0-100）                             | 一致可能性スコア（0-100）            |

---

## 1. ワークフロー構造の比較

### 1.1 ホワイトスペース探索（2 段階ワークフロー）

```
Phase 1: 類似特許探索
  ↓
ユーザー承認待ち
  ↓
Phase 2: 新規性評価
```

**特徴**:

- **Phase 1**: 仮請求項から類似特許を最大 1000 件探索
- **ユーザー承認**: Phase 1 の結果を確認後、Phase 2 実行を承認
- **Phase 2**: 類似特許に対して新規性スコア（0-100）を算出

**メリット**:

- ユーザーが類似特許リストを確認してから新規性評価を実行できる
- 仮請求項を修正して再検索が可能
- 大量の特許を一度に評価する前に確認できる

### 1.2 特許クリアランス（1 段階ワークフロー）

```
発明製品説明 + 特許番号リスト（CSV）
  ↓
一括処理（バッチ処理）
  ↓
一致可能性評価結果
```

**特徴**:

- **一括処理**: 入力された特許番号リストを一括で処理
- **ユーザー承認不要**: 一度のリクエストで完了
- **CSV 必須**: 特許番号リストは CSV ファイルでアップロード

**メリット**:

- シンプルなワークフロー
- 一度の操作で完了
- CSV ファイルで大量の特許番号を一括処理可能

---

## 2. 入力データの比較

### 2.1 ホワイトスペース探索

**入力データ**:

```typescript
{
  provisionalClaims: string[];  // 仮請求項リスト（1仮請求項1Input方式）
  phase?: "PHASE1_SEARCH" | "PHASE2_CLEARANCE";
  relatedTaskId?: string;  // Phase 2で使用（Phase 1のタスクID）
}
```

**特徴**:

- **仮請求項リスト**: 動的追加/削除可能な Input フィールド
- **Phase 1**: `provisionalClaims` のみ
- **Phase 2**: `provisionalClaims` + `relatedTaskId`（Phase 1 の結果を参照）

### 2.2 特許クリアランス

**入力データ**:

```typescript
{
  inventionClaims: string;  // 発明製品の説明テキスト
  targetPatentNumbers: string[];  // 対象特許番号リスト（CSVからパース）
  csvFileName?: string;  // アップロードされたCSVファイル名
}
```

**特徴**:

- **発明製品説明**: テキストエリアで入力
- **特許番号リスト**: CSV ファイルから抽出（必須）
- **CSV パース**: Frontend で CSV を読み込み、特許番号リストを抽出

---

## 3. バッチ処理の比較

### 3.1 ホワイトスペース探索（Phase 2 のみ）

**実装**: `ai-agent-server/services/patent_whitespace_service.py`

**バッチ処理設定**:

```python
BATCH_SIZE = 20  # GPT-5-mini対応: 10件 → 20件に増加
MAX_CONCURRENT_BATCHES = 5  # GPT-5-mini対応: 3 → 5に増加
```

**実行方式**:

- **順次実行**: バッチを 1 つずつ順番に処理（進捗通知の確実性を優先）
- **SSE ストリーミング**: `execute_whitespace_clearance_stream()` 関数を使用
- **keepalive イベント**: 3 分間隔で送信（タイムアウト対策）

**処理フロー**:

```python
for batch_index in range(batch_count):
    # バッチ進行中イベント送信
    yield {"type": "batch_progress", ...}

    # keepaliveタスク起動
    keepalive_task = asyncio.create_task(...)

    # MCP Server呼び出し（バッチ単位）
    batch_result = await call_mcp_whitespace_clearance(...)

    # keepaliveタスク停止
    keepalive_task.cancel()

    # バッチ完了イベント送信
    yield {"type": "batch_complete", ...}
```

### 3.2 特許クリアランス

**実装**: `ai-agent-server/services/patent_clearance_service.py`

**バッチ処理設定**:

```python
BATCH_SIZE = 20  # MCP Serverの制約: 最大20件まで
MAX_CONCURRENT_BATCHES = 3  # 並列実行するバッチ数
```

**実行方式**:

- **並列実行**: `asyncio.gather()` + `asyncio.Semaphore(3)` により最大 3 バッチまで並列実行
- **進捗通知**: System Server への POST リクエスト（SSE 経由）
- **エラーハンドリング**: 部分成功を許容（一部バッチが失敗しても処理継続）

**処理フロー**:

```python
# バッチタスクリストを作成
batch_tasks = []
for batch_index in range(batch_count):
    task_coro = process_clearance_batch(...)
    batch_tasks.append(task_coro)

# 全バッチを並列実行
batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)

# 結果をマージ
all_items = []
for result in batch_results:
    if result.get("success"):
        all_items.extend(result.get("items", []))
```

**比較ポイント**:

| 項目             | ホワイトスペース探索         | 特許クリアランス                 |
| ---------------- | ---------------------------- | -------------------------------- |
| **実行方式**     | 順次実行                     | 並列実行                         |
| **進捗通知**     | SSE ストリーミング（yield）  | POST リクエスト（SSE 経由）      |
| **keepalive**    | あり（3 分間隔）             | なし                             |
| **処理時間**     | 約 3-4 分/100 件（順次実行） | 約 3-4 分/100 件（3 並列時）     |
| **進捗の確実性** | 高い（順次実行により確実）   | 中程度（並列実行により若干遅延） |

---

## 4. SSE 進捗通知の比較

### 4.1 ホワイトスペース探索（Phase 2 のみ）

**実装**: `ai-agent-server/services/patent_whitespace_service.py`

**SSE ストリーミング関数**: `execute_whitespace_clearance_stream()`

**イベントタイプ**:

```python
{
    "type": "connected",      # 接続確立
    "type": "batch_start",    # バッチ処理開始
    "type": "batch_progress", # バッチ進行中
    "type": "batch_complete",  # バッチ完了
    "type": "batch_error",     # バッチエラー
    "type": "complete",        # 完了
    "type": "error",           # エラー
    "type": "keepalive",       # keepalive（3分間隔）
}
```

**System Server 側の処理**:

```typescript
// AI Agent Server Stream API呼び出し（SSEストリーミング版）
const response = await fetch(
  `${AI_AGENT_SERVER_URL}/patent-whitespace/clearance-stream`,
  {
    method: "POST",
    dispatcher: new Agent({
      headersTimeout: 600000, // 10分
      bodyTimeout: 0, // 無制限（SSEパケット間の遅延をチェックしない）
    }),
  }
);

// SSEストリーム処理
const reader = response.body.getReader();
while (true) {
  const { done, value } = await reader.read();
  if (done) break;

  // イベントをパースして処理
  const event = JSON.parse(dataStr);
  await handleProgressEvent(task, event);
}
```

**Frontend 側の処理**:

```typescript
// SSE接続確立
const eventSource = new EventSource(
  `/api/patent-whitespace/${threadId}/progress`
);

// 進捗イベント受信
eventSource.addEventListener("progress", (event) => {
  const progress: PatentWhitespaceProgress = JSON.parse(event.data);
  setProgress(progress);
});
```

### 4.2 特許クリアランス

**実装**: `ai-agent-server/services/patent_clearance_service.py`

**進捗通知関数**: `notify_progress_to_system_server()`

**通知タイミング**:

- バッチ処理開始時
- 各バッチ完了時（並列実行中の進捗更新）
- 処理完了時

**System Server 側の処理**:

```typescript
// AI Agent Server API呼び出し（同期処理）
const response = await fetch(
  `${AI_AGENT_SERVER_URL}/patent-clearance/execute`,
  {
    method: "POST",
    signal: AbortSignal.timeout(1800000), // 30分
  }
);

// 結果を待機（進捗通知は別途POSTリクエストで受信）
const result: PatentClearanceResult = await response.json();
```

**進捗通知の受信**:

```typescript
// System Server: 進捗通知エンドポイント
POST /patent-clearance/:threadId/progress

// Frontend: SSE接続
const eventSource = new EventSource(
  `/api/patent-clearance/${threadId}/progress`
);
```

**比較ポイント**:

| 項目                   | ホワイトスペース探索                    | 特許クリアランス                    |
| ---------------------- | --------------------------------------- | ----------------------------------- |
| **SSE ストリーミング** | あり（AI Agent Server → System Server） | あり（System Server → Frontend）    |
| **進捗通知の粒度**     | 細かい（バッチごと、keepalive 含む）    | 中程度（バッチ完了時）              |
| **keepalive**          | あり（3 分間隔）                        | なし                                |
| **タイムアウト対策**   | undici Agent 使用（bodyTimeout: 0）     | 標準 fetch API（30 分タイムアウト） |

---

## 5. MCP Server 呼び出しの比較

### 5.1 ホワイトスペース探索

**Phase 1: 類似特許探索**

**エンドポイント**: `POST /api/v1/mcp/patent/whitespace-search`

**リクエスト**:

```python
{
    "provisional_claims": ["仮請求項1", "仮請求項2", ...],
    "top": 1000,  # 取得する類似特許の最大件数
    "enable_reranking": true,  # 再ランキング有効化
    "reranking_count": 100,  # 再ランキング件数
}
```

**レスポンス**:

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

**処理内容**:

- Azure AI Search でベクトル検索実行
- 類似度上位 1000 件の特許を取得
- 再ランキング実行（オプション、デフォルト有効）

**Phase 2: 新規性評価**

**エンドポイント**: `POST /api/v1/mcp/patent/whitespace-clearance`

**リクエスト**:

```python
{
    "provisional_claims": ["仮請求項1", "仮請求項2", ...],
    "target_patent_numbers": ["JP2021-123456", ...],  # 最大20件
    "temperature": 0.1
}
```

**レスポンス**:

```python
{
    "items": [
        {
            "patent_number": "JP2021-123456",
            "patent_title": "...",
            "novelty_score": 85,  # 新規性スコア（0-100）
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
    "high_novelty_count": 75,  # スコア70以上
    "low_novelty_count": 5     # スコア30未満
}
```

**処理内容**:

- 仮請求項から構成要素リストを生成
- 各特許との技術的差異点を分析（Azure OpenAI 利用）
- 新規性スコア（0-100 点）を算出
- 対比表 JSON 生成

### 5.2 特許クリアランス

**エンドポイント**: `POST /api/v1/mcp/patent/clearance`

**リクエスト**:

```python
{
    "invention_claims": "発明製品の説明テキスト...",
    "target_patent_numbers": ["JP2021-123456", ...],  # 最大20件
    "temperature": 0.1
}
```

**レスポンス**:

```python
{
    "items": [
        {
            "patent_number": "JP2021-123456",
            "patent_title": "...",
            "infringement_score": 85,  # 一致可能性スコア（0-100）
            "summary": "...",
            "google_patents_url": "...",
            "comparison_tables": [
                {
                    "comparison_id": "...",
                    "claim_details": [
                        {
                            "claim_number": "請求項1",
                            "product_match": true,
                            "rationale": "一致する理由..."
                        }
                    ]
                }
            ]
        }
    ],
    "total_patents": 100,
    "high_risk_count": 75  # スコア70以上
}
```

**処理内容**:

- 発明製品の説明テキストから構成要素を抽出
- 各特許との一致可能性を分析（Azure OpenAI 利用）
- 一致可能性スコア（0-100 点）を算出
- 対比表 JSON 生成

**比較ポイント**:

| 項目                      | ホワイトスペース探索            | 特許クリアランス                              |
| ------------------------- | ------------------------------- | --------------------------------------------- |
| **MCP Server 呼び出し数** | 2 種類（Phase 1, Phase 2）      | 1 種類                                        |
| **Phase 1 の有無**        | あり（類似特許探索）            | なし                                          |
| **スコアの意味**          | 新規性スコア（高い=新規性あり） | 一致可能性スコア（高い=リスク高）             |
| **データ取得方法**        | Azure AI Search（ベクトル検索） | patent-db（PostgreSQL）または Azure AI Search |
| **再ランキング**          | あり（Phase 1 のみ）            | なし                                          |

---

## 6. データ構造の比較

### 6.1 ホワイトスペース探索

**Phase 1 結果（類似特許リスト）**:

```typescript
interface SimilarPatentsResult {
  patents: {
    patent_number: string;
    title: string;
    summary: string;
    claims: string;
    similarity_score: number; // 0-1の範囲
  }[];
  total_count: number;
}
```

**Phase 2 結果（新規性評価）**:

```typescript
interface NoveltyAnalysis {
  items: {
    patent_number: string;
    patent_title: string;
    novelty_score: number; // 0-100（高い=新規性あり）
    comparison_tables: {
      comparison_id: string;
      claim_details: {
        claim_number: string;
        product_match: boolean;
        rationale: string;
      }[];
    }[];
  }[];
  total_patents: number;
  high_novelty_count: number; // スコア70以上
  low_novelty_count: number; // スコア30未満
}
```

**データベースモデル**:

- `PatentWhitespaceTask`: Phase 1/2 の結果を保存
- `PatentWhitespaceTaskDetail`: 対比表詳細情報（comparison_id をキー）

### 6.2 特許クリアランス

**分析結果**:

```typescript
interface AnalysisResults {
  items: {
    patent_number: string;
    patent_title: string;
    infringement_score: number; // 0-100（高い=リスク高）
    summary: string;
    google_patents_url: string;
    comparison_tables: {
      comparison_id: string;
      claim_details: {
        claim_number: string;
        product_match: boolean;
        rationale: string;
      }[];
      overall_judgment: string;
    }[];
  }[];
}
```

**データベースモデル**:

- `PatentClearanceTask`: タスク情報、分析結果を保存
- `PatentClearanceTaskDetail`: 対比表詳細情報（comparison_id をキー）

**比較ポイント**:

| 項目               | ホワイトスペース探索                  | 特許クリアランス                  |
| ------------------ | ------------------------------------- | --------------------------------- |
| **スコアの意味**   | 新規性スコア（高い=新規性あり）       | 一致可能性スコア（高い=リスク高） |
| **スコアの範囲**   | 0-100                                 | 0-100                             |
| **統計情報**       | high_novelty_count, low_novelty_count | high_risk_count                   |
| **Phase 1 データ** | あり（similarPatents）                | なし                              |
| **データ構造**     | ほぼ同じ（スコア名が異なる）          | ほぼ同じ（スコア名が異なる）      |

---

## 7. エラーハンドリングの比較

### 7.1 ホワイトスペース探索

**Phase 1 エラー**:

- Azure AI Search 接続エラー → リトライ処理（最大 3 回）
- タイムアウトエラー → ユーザーに通知
- 検索結果 0 件 → ユーザーに通知（仮請求項の見直しを提案）

**Phase 2 エラー**:

- Azure OpenAI 接続エラー → リトライ処理（最大 3 回）
- タイムアウトエラー → 部分成功を許容（完了したバッチの結果のみを返却）
- バッチ処理エラー → エラー通知後、次のバッチに進む
- JSON 解析エラー → JSON 修復ロジック（MCP Server 側）

**エラー対策**:

- JSON 修復ロジック（不完全 JSON の自動補完）
- max_tokens 動的調整（バッチサイズに応じて 8000-20000）
- keepalive イベント（3 分間隔）
- undici Agent 使用（bodyTimeout: 0）

### 7.2 特許クリアランス

**エラー**:

- MCP Server 接続エラー → リトライ処理（最大 3 回）
- タイムアウトエラー → ユーザーに通知（対象特許数を減らすよう提案）
- バッチ処理エラー → 部分成功を許容（完了したバッチの結果のみを返却）
- 特許データ未検出（404） → 詳細なエラーメッセージを表示
- バリデーションエラー（422） → 20 件制限エラーの場合、分かりやすいメッセージを表示

**エラー対策**:

- 部分成功を許容（一部バッチが失敗しても処理継続）
- エラーメッセージの詳細化（404, 422 エラーの詳細表示）
- タイムアウト設定（30 分）

**比較ポイント**:

| 項目                  | ホワイトスペース探索 | 特許クリアランス                            |
| --------------------- | -------------------- | ------------------------------------------- |
| **JSON 修復ロジック** | あり                 | なし（MCP Server 側で実装されている可能性） |
| **keepalive**         | あり（3 分間隔）     | なし                                        |
| **タイムアウト対策**  | undici Agent 使用    | 標準 fetch API                              |
| **部分成功**          | あり                 | あり                                        |
| **エラーメッセージ**  | 標準的               | 詳細（404, 422 エラーの詳細表示）           |

---

## 8. 処理時間の比較

### 8.1 ホワイトスペース探索

**Phase 1: 類似特許探索**

- ベクトル検索: 5-10 秒
- 再ランキング: 10-30 秒（有効時）
- **合計**: 15-40 秒程度

**Phase 2: 新規性評価（GPT-5-mini 対応）**

- 1 バッチあたり: 約 3-4 分（20 件）
- 100 件の場合: 約 15-20 分（5 バッチ × 3-4 分、順次実行）
- 並列実行時: 約 3-4 分（5 並列、GPT-5-mini 対応: TPM 500K により 5 並列が可能）

**総処理時間**: 約 15-40 秒（Phase 1）+ 約 3-4 分/100 件（Phase 2）

### 8.2 特許クリアランス

**処理時間**:

- 1 バッチあたり: 約 3-4 分（20 件）
- 100 件の場合: 約 3-4 分（5 バッチ、3 並列実行時）
- 順次実行時: 約 15-20 分（5 バッチ × 3-4 分）

**総処理時間**: 約 3-4 分/100 件（3 並列実行時）

**比較ポイント**:

| 項目                 | ホワイトスペース探索        | 特許クリアランス            |
| -------------------- | --------------------------- | --------------------------- |
| **Phase 1 処理時間** | 15-40 秒                    | なし                        |
| **Phase 2 処理時間** | 3-4 分/100 件（順次実行）   | 3-4 分/100 件（3 並列実行） |
| **総処理時間**       | 約 15-40 秒 + 3-4 分/100 件 | 約 3-4 分/100 件            |
| **並列実行**         | なし（順次実行）            | あり（3 並列）              |
| **処理効率**         | 中程度（順次実行のため）    | 高い（並列実行のため）      |

---

## 9. 実装の違い

### 9.1 ホワイトスペース探索

**System Server 実装**:

- `executeWhitespaceSearch()`: Phase 1 実行
- `executeWhitespaceClearanceBackground()`: Phase 2 実行（SSE ストリーミング版）

**AI Agent Server 実装**:

- `execute_whitespace_search()`: Phase 1 実行
- `execute_whitespace_clearance_stream()`: Phase 2 実行（SSE ストリーミング版）

**特徴**:

- Phase 2 は SSE ストリーミング版を使用
- keepalive イベントを送信
- 順次実行により進捗通知の確実性を優先

### 9.2 特許クリアランス

**System Server 実装**:

- `executePatentClearance()`: 一括処理（同期処理）

**AI Agent Server 実装**:

- `execute_clearance_batch_analysis()`: バッチ処理（並列実行）

**特徴**:

- 一括処理で完了
- 並列実行により処理時間を短縮
- 進捗通知は POST リクエスト経由

---

## 10. まとめ

### 10.1 主な違い

1. **ワークフロー構造**

   - ホワイトスペース探索: 2 段階（Phase 1 → ユーザー承認 → Phase 2）
   - 特許クリアランス: 1 段階（一括処理）

2. **バッチ処理の実行方式**

   - ホワイトスペース探索: 順次実行（進捗通知の確実性を優先）
   - 特許クリアランス: 並列実行（処理時間の短縮を優先）

3. **SSE 進捗通知**

   - ホワイトスペース探索: AI Agent Server → System Server（SSE ストリーミング）
   - 特許クリアランス: System Server → Frontend（POST リクエスト経由）

4. **MCP Server 呼び出し**

   - ホワイトスペース探索: 2 種類（whitespace_search, whitespace_clearance）
   - 特許クリアランス: 1 種類（clearance）

5. **スコアの意味**
   - ホワイトスペース探索: 新規性スコア（高い=新規性あり）
   - 特許クリアランス: 一致可能性スコア（高い=リスク高）

### 10.2 共通点

1. **バッチ処理**: 両方ともバッチ処理を実装（20 件ずつ）
2. **エラーハンドリング**: 部分成功を許容
3. **データ構造**: ほぼ同じ構造（スコア名が異なる）
4. **詳細ページ**: 両方とも対比表詳細ページを実装
5. **MCP Server 制約**: 両方とも最大 20 件まで（Azure OpenAI API のトークン制限）

### 10.3 今後の改善案

1. **ホワイトスペース探索**:

   - Phase 2 の並列実行を検討（処理時間の短縮）
   - ただし、進捗通知の確実性とのバランスを考慮

2. **特許クリアランス**:

   - SSE ストリーミング版の実装を検討（より細かい進捗通知）
   - keepalive イベントの追加を検討（長時間処理時のタイムアウト対策）

3. **共通化**:
   - バッチ処理の共通ライブラリ化
   - エラーハンドリングの共通化
   - 進捗通知の共通化

---

## 11. 参考資料

- **ホワイトスペース探索設計書**: `/docs/spec-driven-dev/patent/patent-white-space-search.md`
- **特許クリアランス設計書**: `/docs/spec-driven-dev/patent/patent-clearance.md`
- **ホワイトスペース探索処理フロー分析**: `/docs/analysis/patent-whitespace-flow-analysis.md`
- **実装コード**:
  - `ai-agent-server/services/patent_whitespace_service.py`
  - `ai-agent-server/services/patent_clearance_service.py`
  - `system-server/src/services/patentWhitespace.ts`
  - `system-server/src/services/patentClearance.ts`
