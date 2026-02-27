# 特許クリアランス AI エージェント機能 処理フロー分析

## 1. 概要

本ドキュメントは、特許クリアランス AI エージェント機能の詳細な処理フローを分析したものです。

### 1.1 機能の目的

発明製品の説明と対象特許を比較し、特許一致可能性を分析する AI エージェント機能です。MCP Server の`clearance()`機能を利用して、対比表を JSON 形式で生成し、テーブル表示します。

### 1.2 主要な特徴

- **同期処理パターン**: 特許構成表作成と同様の同期処理（ヒアリング不要）
- **並列バッチ処理**: 20 件ずつに分割して並列実行（最大 3 バッチ同時実行）
- **エラーハンドリング**: 詳細なエラーメッセージとリトライ機構
- **進捗通知**: System Server への進捗通知機能

---

## 2. システムアーキテクチャ

### 2.1 コンポーネント構成

```
┌─────────────┐
│   Frontend  │ (React/Vite)
│             │ - AI Agent選択UI
│             │ - 入力フォーム（発明製品説明、特許番号CSVアップロード）
│             │ - 対比表テーブル表示
└──────┬──────┘
       │ REST API
       ↓
┌─────────────┐
│   System    │ (Node.js/Hono)
│   Server    │ - API Gateway
│             │ - AgentDispatcher（処理振り分け）
│             │ - Thread/Message管理
│             │ - タスク管理（PatentClearanceTask）
└──────┬──────┘
       │ REST API
       ↓
┌─────────────┐
│ AI Agent    │ (Python/FastAPI)
│   Server    │ - Patent Clearance Service
│             │ - バッチ処理管理
│             │ - MCP Server呼び出し
└──────┬──────┘
       │ REST API
       ↓
┌─────────────┐
│ MCP Server  │ (Python/FastAPI)
│             │ - clearance() ツール
│             │ - 特許データ取得（Azure AI Search）
│             │ - 特許一致可能性分析（Azure OpenAI利用）
│             │ - JSON形式で結果返却
└─────────────┘
```

### 2.2 データフロー

```
[User Input]
  ↓
[Frontend: CSV解析・特許番号抽出]
  ↓
[System Server: AgentDispatcher]
  ↓
[System Server: executePatentClearance()]
  ↓
[AI Agent Server: execute_clearance_batch_analysis()]
  ↓
[MCP Server: clearance() × Nバッチ（並列実行）]
  ↓
[AI Agent Server: 結果マージ・ソート]
  ↓
[System Server: DB保存]
  ↓
[Frontend: テーブル表示]
```

---

## 3. 詳細処理フロー

### 3.1 全体シーケンス

```mermaid
sequenceDiagram
    actor User
    participant Frontend
    participant SystemServer as System Server<br/>(AgentDispatcher)
    participant AIServer as AI Agent Server
    participant MCPServer as MCP Server
    participant DB as PostgreSQL

    Note over User,DB: 特許クリアランス実行フロー（並列バッチ処理版）

    User->>Frontend: 1. AI Agent選択「特許クリアランス」
    User->>Frontend: 2. 発明製品説明入力<br/>3. 特許番号CSVファイルアップロード
    Frontend->>Frontend: 4. CSVファイルをパース<br/>特許番号リスト抽出
    Frontend->>SystemServer: 5. POST /api/threads/:threadId/messages<br/>{content, agentType: PATENT_CLEARANCE,<br/>agentOptions: {inventionClaims, targetPatentNumbers}}

    SystemServer->>DB: 6. ユーザーメッセージをDB保存
    SystemServer->>SystemServer: 7. AgentDispatcher起動<br/>processPatentClearance()呼び出し

    SystemServer->>DB: 8. PatentClearanceTask作成<br/>(status: PROCESSING)
    SystemServer->>AIServer: 9. POST /patent-clearance/execute<br/>{task_id, thread_id, user_id,<br/>invention_claims, target_patent_numbers}

    AIServer->>AIServer: 10. タスク作成（メモリストア）
    AIServer->>AIServer: 11. バッチ分割（20件/バッチ）<br/>並列実行準備

    par バッチ1（最大3バッチ同時実行）
        AIServer->>MCPServer: 12a. POST /api/v1/mcp/patent/clearance<br/>{invention_claims, target_patent_numbers[0-19]}
        MCPServer->>MCPServer: 13a. 各特許を分析（Azure OpenAI）
        MCPServer->>MCPServer: 14a. 一致可能性算出<br/>JSON生成
        MCPServer-->>AIServer: 15a. レスポンス返却<br/>{items, total_patents, high_risk_count}
    and バッチ2
        AIServer->>MCPServer: 12b. POST /api/v1/mcp/patent/clearance<br/>{invention_claims, target_patent_numbers[20-39]}
        MCPServer->>MCPServer: 13b. 各特許を分析
        MCPServer-->>AIServer: 15b. レスポンス返却
    and バッチ3
        AIServer->>MCPServer: 12c. POST /api/v1/mcp/patent/clearance<br/>{invention_claims, target_patent_numbers[40-59]}
        MCPServer->>MCPServer: 13c. 各特許を分析
        MCPServer-->>AIServer: 15c. レスポンス返却
    end

    AIServer->>AIServer: 16. 全バッチ結果をマージ<br/>一致可能性でソート（降順）
    AIServer->>SystemServer: 17. 進捗通知（完了）
    AIServer-->>SystemServer: 18. 結果返却<br/>{status: completed, analysis_results,<br/>total_patents, high_risk_count}

    SystemServer->>DB: 19. PatentClearanceTask更新<br/>(status: COMPLETED, analysisResults保存)
    SystemServer->>DB: 20. PatentClearanceTaskDetail作成<br/>(各comparison_idごとに保存)
    SystemServer->>DB: 21. AIメッセージ作成
    SystemServer-->>Frontend: 22. AIメッセージ表示<br/>対比表データ送信

    Frontend->>Frontend: 23. JSONデータをテーブル表示
    Frontend-->>User: 24. 対比表テーブル表示<br/>統計情報表示
```

### 3.2 各レイヤーの処理詳細

#### 3.2.1 Frontend 層

**ファイル**: `frontend/src/components/pages/talk-room/parts/chat-box/index.tsx`

**処理フロー**:

1. **ユーザー入力受付**

   - AI Agent 選択: `PATENT_CLEARANCE`
   - 発明製品の説明テキスト入力
   - CSV ファイルアップロード（必須）

2. **CSV 解析処理**

   - CSV ファイルを読み込み
   - 特許番号リストを抽出
   - バリデーション（特許番号形式チェック）

3. **API リクエスト送信**

   ```typescript
   POST /api/threads/:threadId/messages
   {
     content: "特許クリアランス分析をお願いします",
     agentType: "PATENT_CLEARANCE",
     agentOptions: {
       inventionClaims: "発明製品の説明テキスト...",
       targetPatentNumbers: ["JP2021-123456", "JP2020-987654"],
       csvFileName: "patent_list.csv"
     }
   }
   ```

4. **結果表示**
   - `PatentClearanceMessage`コンポーネントで表示
   - `analysisResults`をテーブル形式で表示
   - 統計情報（総特許数、高一致性特許数）を表示

#### 3.2.2 System Server 層

**ファイル**: `system-server/src/services/agentDispatcher.ts`, `system-server/src/services/patentClearance.ts`

**処理フロー**:

1. **AgentDispatcher 処理**

   ```typescript
   case AIAgentType.PATENT_CLEARANCE:
     return await this.processPatentClearance(
       threadId,
       userId,
       content,
       options?.inventionClaims,
       options?.targetPatentNumbers
     );
   ```

2. **バリデーション**

   - `inventionClaims`が存在するか
   - `targetPatentNumbers`が存在し、1 件以上か

3. **タスク作成**

   ```typescript
   const taskId = `patent_clearance_${Date.now()}`;
   await globalPrisma.patentClearanceTask.create({
     data: {
       threadId,
       userId,
       taskId,
       inventionClaims,
       targetPatentNumbers,
       status: PatentClearanceStatus.PROCESSING,
     },
   });
   ```

4. **AI Agent Server 呼び出し**

   ```typescript
   POST ${AI_AGENT_SERVER_URL}/patent-clearance/execute
   {
     task_id: taskId,
     thread_id: threadId,
     user_id: userId,
     invention_claims: inventionClaims,
     target_patent_numbers: targetPatentNumbers,
     temperature: 0.1,
   }
   ```

   - タイムアウト: 30 分（1800000ms）

5. **結果保存**

   - `PatentClearanceTask`を更新（status: COMPLETED）
   - `analysisResults`（JSON）を保存
   - `PatentClearanceTaskDetail`を作成（各 comparison_id ごと）

6. **AI メッセージ作成**

   ```typescript
   const aiResponse = `特許クリアランス分析が完了しました。
   📊 分析特許数: ${totalPatents}件
   ⚠️ 高一致性特許数: ${highRiskCount}件
   
   詳細は対比表をご確認ください。`;
   ```

#### 3.2.3 AI Agent Server 層

**ファイル**: `ai-agent-server/api/routes/patent_clearance.py`, `ai-agent-server/services/patent_clearance_service.py`

**処理フロー**:

1. **エンドポイント受付**

   ```python
   POST /patent-clearance/execute
   ```

2. **タスク作成**

   ```python
   create_task(
       task_id=request.task_id,
       thread_id=request.thread_id,
       user_id=request.user_id,
       invention_claims=request.invention_claims,
       target_patent_numbers=request.target_patent_numbers,
   )
   ```

3. **バッチ処理実行**

   ```python
   result = await execute_clearance_batch_analysis(
       task_id=request.task_id,
       thread_id=request.thread_id,
       invention_claims=request.invention_claims,
       target_patent_numbers=request.target_patent_numbers,
   )
   ```

4. **バッチ分割処理**

   - バッチサイズ: 20 件（MCP Server の制約）
   - 最大並列数: 3 バッチ（Azure OpenAI API レート制限対策）
   - セマフォで並列実行数を制御

5. **各バッチ処理**

   ```python
   async def process_clearance_batch(...):
       # セマフォで並列実行数を制御
       async with semaphore:
           # MCP Server呼び出し
           batch_result = await call_mcp_clearance(
               invention_claims=invention_claims,
               target_patent_numbers=batch_patent_numbers,
               temperature=0.1,
           )

           # 進捗通知
           await notify_progress_to_system_server(...)

           return {
               "batch_index": batch_index,
               "success": True,
               "items": batch_result.get("items", []),
               "high_risk_count": batch_result.get("high_risk_count", 0),
           }
   ```

6. **結果マージ**

   - 全バッチの`items`をマージ
   - `high_risk_count`を合計
   - 一致可能性スコアでソート（降順）

7. **結果返却**
   ```python
   return {
       "status": "completed",
       "task_id": task_id,
       "analysis_results": {"items": all_items},
       "total_patents": total_analyzed,
       "high_risk_count": total_high_risk,
       "csv_content": None,
   }
   ```

#### 3.2.4 MCP Server 層

**ファイル**: `mcp-server/app/api/api_v1/mcp/routers/patent.py`

**処理フロー**:

1. **エンドポイント受付**

   ```python
   POST /api/v1/mcp/patent/clearance
   {
       "invention_claims": "発明製品の説明テキスト...",
       "target_patent_numbers": ["JP2021-123456", ...],
       "temperature": 0.1
   }
   ```

2. **特許データ取得**

   - Redis キャッシュから取得（優先）
   - キャッシュミス時: Azure AI Search インデックスから取得
   - Azure AI Search にない場合: エラーを返す（NotFoundException）

3. **特許分析処理**

   - 各特許に対して Azure OpenAI を利用して分析
   - 発明製品の説明と特許請求項を比較
   - 一致可能性スコア（0-100）を算出

4. **結果生成**

   ```python
   {
       "items": [
           {
               "patent_number": "JP2021-123456",
               "patent_title": "特許名",
               "infringement_score": 85,
               "summary": "要約",
               "google_patents_url": "https://patents.google.com/...",
               "comparison_tables": [
                   {
                       "comparison_id": "uuid",
                       "patent_number": "JP2021-123456",
                       "patent_title": "特許名",
                       "claim_details": {...},
                       "overall_judgment": "判断"
                   }
               ]
           },
           ...
       ],
       "total_patents": 20,
       "high_risk_count": 5
   }
   ```

5. **レスポンス返却**
   - JSON 形式で返却
   - Base64 エンコードされた CSV は返却しない（Ver.2 以降）

---

## 4. バッチ処理の詳細

### 4.1 バッチ分割ロジック

```python
# バッチ処理の準備
batch_size = 20  # MCP Serverの制約: 最大20件まで
batch_count = (total_patents + batch_size - 1) // batch_size

# バッチタスクリストを作成
batch_tasks = []
for batch_index in range(batch_count):
    start_idx = batch_index * batch_size
    end_idx = min((batch_index + 1) * batch_size, total_patents)
    batch_patent_numbers = target_patent_numbers[start_idx:end_idx]

    task_coro = process_clearance_batch(...)
    batch_tasks.append(task_coro)
```

### 4.2 並列実行制御

```python
# セマフォで同時実行数を制御（Azure OpenAI APIレート制限対策）
semaphore = asyncio.Semaphore(MAX_CONCURRENT_BATCHES)  # MAX_CONCURRENT_BATCHES = 3

# 全バッチを並列実行
batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)
```

### 4.3 進捗通知

```python
# バッチ完了後、進捗を通知
async with progress_lock:
    completed_batches_count["value"] += 1
    current_completed = completed_batches_count["value"]
    progress_percentage = int((current_completed / batch_count) * 100)

    await notify_progress_to_system_server(
        thread_id,
        {
            "task_id": task_id,
            "phase": "PROCESSING",
            "message": f"バッチ処理進行中... ({current_completed}/{batch_count}完了)",
            "progress_percentage": progress_percentage,
            "batch_info": {
                "total_patents": total_patents,
                "batch_size": batch_size,
                "batch_count": batch_count,
                "current_batch": current_completed,
                "processed_patents": processed_patents,
            },
        },
    )
```

### 4.4 結果マージ

```python
# 結果をマージ
all_items = []
total_high_risk = 0

for result in batch_results:
    if isinstance(result, Exception):
        # エラー処理
        continue

    if result.get("success"):
        all_items.extend(result.get("items", []))
        total_high_risk += result.get("high_risk_count", 0)

# 一致可能性でソート（降順: スコアが高い順）
all_items.sort(
    key=lambda x: x.get("infringement_score", 0), reverse=True
)
```

---

## 5. エラーハンドリング

### 5.1 エラー種別と対応

#### 5.1.1 MCP Server 接続エラー

**エラーコード**: `MCP_SERVER_CONNECTION_ERROR`

**原因**: MCP Server への接続失敗、ネットワークエラー、タイムアウト

**対応**:

- タイムアウト設定: 5 分（バッチ単位）
- エラーメッセージ: "MCP Server への接続に失敗しました。時間をおいて再度お試しください。"

#### 5.1.2 特許番号不正エラー

**エラーコード**: `INVALID_PATENT_NUMBER`

**原因**: 特許番号の形式が不正、存在しない特許番号

**対応**:

- HTTP 404 エラー: "指定された特許番号のデータが見つかりませんでした。"
- 詳細なエラーメッセージと確認事項を表示

#### 5.1.3 バッチサイズ超過エラー

**エラーコード**: `BATCH_SIZE_EXCEEDED`

**原因**: 1 バッチあたり 20 件を超える特許番号が指定された

**対応**:

- HTTP 422 エラー: "特許番号が 20 件を超えています。1 回のリクエストでは最大 20 件までしか処理できません。"
- 自動的にバッチ分割（AI Agent Server 側で処理）

#### 5.1.4 タイムアウトエラー

**エラーコード**: `CLEARANCE_TIMEOUT`

**原因**: 対象特許数が多すぎる、分析処理に時間がかかりすぎる

**対応**:

- System Server 側: 30 分タイムアウト
- AI Agent Server 側: バッチ単位で 5 分タイムアウト
- エラーメッセージ: "処理がタイムアウトしました。対象特許数を減らしてお試しください（推奨: 20 件以下）"

### 5.2 エラー時の処理フロー

```python
try:
    batch_result = await call_mcp_clearance(...)
except Exception as e:
    logger.error(f"Batch {batch_index + 1} failed: {str(e)}")

    # エラー時もカウンターを更新（失敗してもバッチは完了扱い）
    async with progress_lock:
        completed_batches_count["value"] += 1
        # エラー通知
        await notify_progress_to_system_server(...)

    return {
        "batch_index": batch_index,
        "success": False,
        "error": str(e),
        "items": [],
        "high_risk_count": 0,
    }
```

---

## 6. データモデル

### 6.1 PatentClearanceTask

```prisma
model PatentClearanceTask {
  patentClearanceTaskId String @id @default(uuid(7))
  threadId String
  userId String
  taskId String @unique

  // 入力データ
  inventionClaims String
  targetPatentNumbers String[]
  csvFileName String?

  // ステータス
  status PatentClearanceStatus @default(PROCESSING)

  // 分析結果
  analysisResults Json?  // JSON形式: {"items": [...]}
  csvContent String?      // 後方互換性のため維持（オプション）
  totalPatents Int?
  highRiskCount Int?

  // エラー情報
  errorMessage String?
  errorDetails String?

  // 処理時間
  processingTimeMs Int?

  // タイムスタンプ
  createdAt DateTime @default(now())
  updatedAt DateTime @updatedAt

  // リレーション
  thread Thread @relation(...)
  user User @relation(...)
  details PatentClearanceTaskDetail[]
}
```

### 6.2 PatentClearanceTaskDetail

```prisma
model PatentClearanceTaskDetail {
  patentClearanceTaskDetailId String @id @default(uuid(7))
  patentClearanceTaskId String
  comparisonId String @unique

  patentNumber String
  patentTitle String
  infringementScore Int
  summary String
  googlePatentsUrl String?
  claimDetails Json  // JSON形式
  overallJudgment String

  createdAt DateTime @default(now())
  updatedAt DateTime @updatedAt

  // リレーション
  task PatentClearanceTask @relation(...)
}
```

### 6.3 分析結果データ構造

```typescript
interface AnalysisResults {
  items: Array<{
    patent_number: string;
    patent_title: string;
    infringement_score: number; // 0-100
    summary: string;
    google_patents_url?: string;
    comparison_tables: Array<{
      comparison_id: string;
      patent_number: string;
      patent_title: string;
      claim_details: {
        // 請求項詳細
      };
      overall_judgment: string;
    }>;
  }>;
}

interface PatentClearanceResult {
  status: "completed" | "error";
  taskId: string;
  threadId: string;
  analysisResults?: AnalysisResults;
  totalPatents?: number;
  highRiskCount?: number;
  errorMessage?: string;
}
```

---

## 7. パフォーマンス特性

### 7.1 処理時間

- **1 バッチ（20 件）**: 約 30 秒～ 2 分
- **10 バッチ（200 件）**: 約 5 分～ 10 分（並列実行時）
- **タイムアウト**: 30 分（System Server 側）

### 7.2 並列実行の効果

- **逐次実行**: N バッチ × 2 分 = 2N 分
- **並列実行（3 バッチ同時）**: (N/3) × 2 分 = 2N/3 分
- **効果**: 約 3 倍の高速化（理論値）

### 7.3 リソース使用量

- **Azure OpenAI API**: バッチごとに複数回の API 呼び出し
- **レート制限対策**: 最大 3 バッチ同時実行
- **メモリ**: バッチ結果をメモリに保持（マージ時に解放）

---

## 8. 改善点と今後の拡張

### 8.1 現在の制約

1. **バッチサイズ**: MCP Server の制約で 20 件まで
2. **並列数**: Azure OpenAI API レート制限で最大 3 バッチ
3. **タイムアウト**: 30 分（大量の特許を処理する場合に不足する可能性）

### 8.2 改善案

1. **ストリーミング対応**: SSE（Server-Sent Events）でリアルタイム進捗表示
2. **リトライ機構**: 失敗したバッチの自動リトライ
3. **優先度制御**: 高リスク特許を優先的に処理

### 8.3 今後の拡張

1. **CSV エクスポート**: 分析結果を CSV 形式でダウンロード
2. **詳細レポート**: 各特許の詳細な対比表を PDF 形式で生成
3. **履歴管理**: 過去の分析結果の比較・参照機能
4. **通知機能**: 分析完了時のメール通知

---

## 9. まとめ

特許クリアランス AI エージェント機能は、以下の特徴を持つ処理フローで実現されています：

1. **同期処理パターン**: ヒアリング不要の一括処理
2. **並列バッチ処理**: 20 件ずつに分割して最大 3 バッチ同時実行
3. **堅牢なエラーハンドリング**: 詳細なエラーメッセージとリトライ機構
4. **進捗通知**: System Server への進捗通知機能
5. **データ永続化**: PostgreSQL への詳細な結果保存

この処理フローにより、大量の特許を効率的に分析し、ユーザーに分かりやすい形で結果を提供できます。

---

## 10. 参考資料

- **設計書**: `docs/spec-driven-dev/patent/patent-clearance.md`
- **要件書**: `docs/requirements/patent/patent-clearance.md`
- **実装ファイル**:
  - `system-server/src/services/agentDispatcher.ts`
  - `system-server/src/services/patentClearance.ts`
  - `ai-agent-server/api/routes/patent_clearance.py`
  - `ai-agent-server/services/patent_clearance_service.py`
  - `mcp-server/app/api/api_v1/mcp/routers/patent.py`
