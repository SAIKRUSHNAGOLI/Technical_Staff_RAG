# 特許クリアランス詳細機能 設計書 Ver.2.0

- 作成日: 2025-10-23
- 対応要件書: `docs/requirements/patent/patent-clearance-detail.md`

---

## 1. 概要

### 1.1 目的

特許クリアランス機能を拡張し、対比表のサマリー情報だけでなく、詳細な請求項ごとの対比情報を表示できるようにします。これにより、ユーザーは特許一致可能性をより詳細に把握できるようになります。

### 1.2 主な機能

- **詳細対比表ページの追加**: 各特許の請求項ごとの詳細な対比情報を表示
- **サマリー表から詳細ページへの遷移**: サマリー表の各行に詳細ページへのリンクを追加
- **MCP Server のスキーマ変更対応**: CSV 形式から JSON サマリー形式への移行
- **データベース拡張**: 詳細対比表情報を管理する新エンティティ `PatentClearanceTaskDetail` の追加

### 1.3 処理フロー概要

```
1. ユーザーが特許クリアランスを実行
2. MCP Server が JSON サマリー（items, comparison_tables, claim_details）を返却
3. System Server が PatentClearanceTask と PatentClearanceTaskDetail を DB に保存
4. Frontend がサマリー表を表示（詳細ページへのリンク付き）
5. ユーザーが詳細ページリンクをクリック
6. Frontend が詳細対比表ページを別タブで表示（請求項ごとの詳細情報）
```

---

## 2. スキーマ変更概要（MCP Server）

### 2.1 変更前（Ver.1.0）: CSV 形式

**レスポンス構造**:

```python
class ClearanceResponse(BaseModel):
    csv_content: str  # Base64エンコードされたCSV
    total_patents: int
    high_risk_count: int
```

**CSV 形式**:

```csv
特許番号,特許名,一致可能性,要約,Google Patents URL
JP2021-123456,高強度樹脂組成物,85,本発明と類似の構成要素を含む,https://patents.google.com/patent/JP2021123456
```

**特徴**:

- 対比表のサマリー情報のみ
- 請求項ごとの詳細情報なし
- CSV ダウンロード対応

### 2.2 変更後（Ver.2.0）: JSON サマリー形式

**レスポンス構造**:

```python
class ClearanceResponse(BaseModel):
    items: list[ClearanceItemSchema]  # JSONサマリー
    total_patents: int
    high_risk_count: int
    meta: Optional[dict]

class ClearanceItemSchema(BaseModel):
    patent_number: str  # 特許番号
    patent_title: str  # 特許名
    infringement_score: int  # 一致可能性(0-100)
    summary: str  # 一致可能性の要約説明
    google_patents_url: str  # Google Patents URL
    comparison_tables: list[ComparisonTableSchema]  # 詳細対比表（新規追加）

class ComparisonTableSchema(BaseModel):
    comparison_id: str  # 対比表の一意識別子（UUID）
    patent_number: str  # 特許番号
    patent_title: str  # 特許名
    claim_details: list[ClaimDetailSchema]  # 請求項詳細のリスト（新規追加）
    overall_judgment: str  # 全体の判定結果（"一致" / "不一致"）

class ClaimDetailSchema(BaseModel):
    claim_item: str  # 請求項番号（例: "請求項1"）
    claim_content: str  # 請求項の内容
    product_match: str  # 開発製品との対比（"○" / "x" / "-"）
    rationale: str  # 判定の根拠
```

**JSON サマリーの例**:

```json
{
  "items": [
    {
      "patent_number": "JP2021-123456",
      "patent_title": "高強度樹脂組成物",
      "infringement_score": 85,
      "summary": "本発明と類似の構成要素を含む",
      "google_patents_url": "https://patents.google.com/patent/JP2021123456",
      "comparison_tables": [
        {
          "comparison_id": "01935c8f-1234-7890-abcd-ef1234567890",
          "patent_number": "JP2021-123456",
          "patent_title": "高強度樹脂組成物",
          "claim_details": [
            {
              "claim_item": "請求項1",
              "claim_content": "ポリエチレン樹脂と、炭素繊維と、を含む高強度樹脂組成物。",
              "product_match": "○",
              "rationale": "発明製品もポリエチレン樹脂と炭素繊維を含むため、一致する。"
            },
            {
              "claim_item": "請求項2",
              "claim_content": "前記炭素繊維の含有量が10〜30重量%である、請求項1に記載の高強度樹脂組成物。",
              "product_match": "x",
              "rationale": "発明製品の炭素繊維含有量は5%であり、範囲外である。"
            }
          ],
          "overall_judgment": "侵害"
        }
      ]
    }
  ],
  "total_patents": 5,
  "high_risk_count": 2
}
```

**特徴**:

- ✅ サマリー情報 + 詳細情報を含む
- ✅ 請求項ごとの詳細な対比情報（`claim_details`）
- ✅ 全体の判定結果（`overall_judgment`）
- ✅ JSON → CSV 変換が必要（Frontend で実装）

### 2.3 変更の影響範囲

| レイヤー            | 変更内容                                                                 |
| ------------------- | ------------------------------------------------------------------------ |
| **MCP Server**      | レスポンススキーマ変更（`csv_content` → `items`）                        |
| **AI Agent Server** | MCP Server のレスポンス受け取り処理を更新                                |
| **System Server**   | `analysisResults` に JSON データを保存、`PatentClearanceTaskDetail` 追加 |
| **Frontend**        | CSV パース → JSON データ直接表示、詳細ページ追加                         |
| **ドキュメント**    | MCP Server ツールドキュメント更新、設計書追加                            |

---

## 3. データモデル設計

### 3.1 PatentClearanceTaskDetail (新規追加)

**目的**: 特許クリアランスの詳細対比表（請求項ごとの詳細情報）を管理

**Prisma スキーマ**:

```prisma
/* 特許クリアランス詳細対比表 */
model PatentClearanceTaskDetail {
  patentClearanceTaskDetailId String @id @default(uuid(7)) // UUID v7を指定する。
  patentClearanceTaskId String // PatentClearanceTaskを特定するための外部キー

  // 対比表情報
  comparisonId String @unique // 対比表の一意識別子（MCP Serverから取得したUUID）
  patentNumber String // 特許番号
  patentTitle String // 特許名
  infringementScore Int // 一致可能性(0-100)
  summary String @db.Text // 一致可能性の要約説明
  googlePatentsUrl String? // Google Patents URL

  // 詳細情報（JSON）
  claimDetails Json // 請求項詳細のリスト（ClaimDetailSchema[]）
  overallJudgment String // 全体の判定結果（"一致" / "不一致"）

  // タイムスタンプ
  createdAt DateTime @default(now())
  updatedAt DateTime @updatedAt @default(now())

  @@map("patent_clearance_task_detail") // テーブル名を指定する。

  // Relation関係
  patentClearanceTask PatentClearanceTask @relation(fields: [patentClearanceTaskId], references: [patentClearanceTaskId], onDelete: Cascade) // PatentClearanceTask:PatentClearanceTaskDetail = 1:N の関係を持つ。

  @@index([patentClearanceTaskId])
  @@index([comparisonId])
  @@index([patentNumber])
}
```

**フィールド説明**:

| フィールド                    | 型       | 説明                                                    |
| ----------------------------- | -------- | ------------------------------------------------------- |
| `patentClearanceTaskDetailId` | String   | UUID v7（プライマリキー）                               |
| `patentClearanceTaskId`       | String   | 外部キー（PatentClearanceTask）                         |
| `comparisonId`                | String   | 対比表の一意識別子（MCP Server から取得、ユニーク制約） |
| `patentNumber`                | String   | 特許番号（例: "JP2021-123456"）                         |
| `patentTitle`                 | String   | 特許名                                                  |
| `infringementScore`           | Int      | 一致可能性（0-100）                                     |
| `summary`                     | String   | 一致可能性の要約説明                                    |
| `googlePatentsUrl`            | String?  | Google Patents URL（オプション）                        |
| `claimDetails`                | Json     | 請求項詳細のリスト（`ClaimDetailSchema[]`）             |
| `overallJudgment`             | String   | 全体の判定結果（"一致" / "不一致"）                     |
| `createdAt`                   | DateTime | 作成日時                                                |
| `updatedAt`                   | DateTime | 更新日時                                                |

**claimDetails の JSON 構造**:

```typescript
interface ClaimDetail {
  claim_item: string; // "請求項1"
  claim_content: string; // 請求項の内容
  product_match: string; // "○" / "x" / "-"
  rationale: string; // 判定の根拠
}

// 例
[
  {
    claim_item: "請求項1",
    claim_content: "ポリエチレン樹脂と、炭素繊維と、を含む高強度樹脂組成物。",
    product_match: "○",
    rationale: "発明製品もポリエチレン樹脂と炭素繊維を含むため、一致する。",
  },
  {
    claim_item: "請求項2",
    claim_content:
      "前記炭素繊維の含有量が10〜30重量%である、請求項1に記載の高強度樹脂組成物。",
    product_match: "x",
    rationale: "発明製品の炭素繊維含有量は5%であり、範囲外である。",
  },
];
```

### 3.2 PatentClearanceTask (既存モデル更新)

**変更点**:

- `analysisResults` フィールドの使用方法を明確化
  - MCP Server の `items` をそのまま保存（JSON 形式）
- `csvContent` フィールドは後方互換性のため維持（オプション）

**Prisma スキーマ（既存）**:

```prisma
/* 特許クリアランスタスク */
model PatentClearanceTask {
  patentClearanceTaskId String @id @default(uuid(7)) // UUID v7を指定する。
  threadId String // スレッドを特定するための外部キー
  userId String // ユーザーを特定するための外部キー
  taskId String @unique // AI Agent Serverから送信されるタスクID

  // 入力データ
  inventionClaims String // 発明製品の説明テキスト
  targetPatentNumbers String[] // クリアランス対象特許番号リスト
  csvFileName String? // アップロードされたCSVファイル名（オプション）

  // ステータス
  status PatentClearanceStatus @default(PROCESSING) // タスクのステータス

  // 分析結果
  csvContent String? // Base64エンコードされたCSVファイル（後方互換性のため維持）
  totalPatents Int? // 分析した特許の総数
  highRiskCount Int? // 高一致性特許の数（スコア70以上）
  analysisResults Json? // 詳細な分析結果データ (MCP Serverの items をそのまま保存)

  // エラー情報
  errorMessage String? // エラーメッセージ
  errorDetails String? // エラー詳細

  // 処理時間
  processingTimeMs Int? // 処理時間（ミリ秒）

  // タイムスタンプ
  createdAt DateTime @default(now())
  updatedAt DateTime @updatedAt @default(now())

  @@map("patent_clearance_task") // テーブル名を指定する。

  // Relation関係
  thread Thread @relation(fields: [threadId], references: [threadId], onDelete: Cascade)
  user User @relation(fields: [userId], references: [userId], onDelete: Cascade)
  patentClearanceTaskDetails PatentClearanceTaskDetail[] // PatentClearanceTask:PatentClearanceTaskDetail = 1:N の関係を持つ。

  @@index([threadId])
  @@index([userId])
  @@index([status])
}
```

**analysisResults の JSON 構造**:

```typescript
// MCP Server の items をそのまま保存
interface AnalysisResults {
  items: ClearanceItem[];
}

interface ClearanceItem {
  patent_number: string;
  patent_title: string;
  infringement_score: number;
  summary: string;
  google_patents_url: string;
  comparison_tables: ComparisonTable[];
}

interface ComparisonTable {
  comparison_id: string;
  patent_number: string;
  patent_title: string;
  claim_details: ClaimDetail[];
  overall_judgment: string;
}
```

### 3.3 Relation 関係

```
User (1) ---- (N) PatentClearanceTask (1) ---- (N) PatentClearanceTaskDetail
Thread (1) ---- (N) PatentClearanceTask
```

---

## 4. API 設計

### 4.1 MCP Server API（既存、スキーマ変更）

#### 4.1.1 特許クリアランス分析

**Endpoint**: `POST /api/v1/mcp/patent/clearance`

**Request Body**:

```python
class ClearanceRequest(BaseModel):
    invention_claims: str  # 発明製品の請求項（構成表）
    target_patent_numbers: list[str]  # 対象特許番号リスト
    temperature: float = 0.1  # 温度パラメータ
```

**Response**:

```python
class ClearanceResponse(BaseModel):
    items: list[ClearanceItemSchema]  # 対比表項目（JSONサマリー）
    total_patents: int  # 分析した特許の総数
    high_risk_count: int  # 高一致性特許の数
    meta: Optional[dict] = None  # 付加情報
```

**レスポンス例**:

```json
{
  "items": [
    {
      "patent_number": "JP2021-123456",
      "patent_title": "高強度樹脂組成物",
      "infringement_score": 85,
      "summary": "本発明と類似の構成要素を含む",
      "google_patents_url": "https://patents.google.com/patent/JP2021123456",
      "comparison_tables": [
        {
          "comparison_id": "01935c8f-1234-7890-abcd-ef1234567890",
          "patent_number": "JP2021-123456",
          "patent_title": "高強度樹脂組成物",
          "claim_details": [
            {
              "claim_item": "請求項1",
              "claim_content": "ポリエチレン樹脂と、炭素繊維と、を含む高強度樹脂組成物。",
              "product_match": "○",
              "rationale": "発明製品もポリエチレン樹脂と炭素繊維を含むため、一致する。"
            }
          ],
          "overall_judgment": "侵害"
        }
      ]
    }
  ],
  "total_patents": 5,
  "high_risk_count": 2
}
```

**Note**: このスキーマ変更は `mcp-server/app/api/presentation/response/mcp/patent/clearance_response.py` で既に実装済みです。

---

### 4.2 AI Agent Server API（更新）

#### 4.2.1 特許クリアランス実行

**Endpoint**: `POST /patent-clearance/execute`

**Request Body**:

```python
class PatentClearanceRequest(BaseModel):
    task_id: str
    thread_id: str
    user_id: str
    invention_claims: str
    target_patent_numbers: list[str]
    temperature: float = 0.1
```

**Response**:

```python
class PatentClearanceResponse(BaseModel):
    status: str  # "completed" | "error"
    message: str
    task_id: str
    thread_id: str
    # 新スキーマ対応
    analysis_results: dict | None = None  # MCP Server の items をそのまま返す
    total_patents: int | None = None
    high_risk_count: int | None = None
    # 後方互換性
    csv_content: str | None = None  # オプション（JSON → CSV 変換）
    error_message: str | None = None
```

**実装変更点**:

`ai-agent-server/services/patent_clearance_service.py`:

```python
async def execute_clearance_analysis(
    task_id: str,
    invention_claims: str,
    target_patent_numbers: list[str]
) -> Dict[str, Any]:
    """特許クリアランス分析を実行する"""
    task = get_task(task_id)
    if not task:
        raise ValueError(f"Task not found: {task_id}")

    try:
        # MCP Serverを呼び出し
        result = await call_mcp_clearance(invention_claims, target_patent_numbers)

        # 新スキーマ対応: items を analysis_results として保存
        items = result.get("items", [])
        total_patents = result.get("total_patents", 0)
        high_risk_count = result.get("high_risk_count", 0)

        # オプション: JSON → CSV 変換（後方互換性のため）
        csv_content = None  # 必要に応じて generate_csv_from_items(items) を実装

        # タスクを更新
        update_task_result(
            task_id=task_id,
            analysis_results={"items": items},  # JSON データ
            total_patents=total_patents,
            high_risk_count=high_risk_count,
            csv_content=csv_content,  # オプション
        )
        update_task_status(task_id, "COMPLETED")

        logger.info(
            f"Patent clearance analysis completed: {task_id}, "
            f"total_patents={total_patents}, high_risk_count={high_risk_count}"
        )

        return {
            "status": "completed",
            "task_id": task_id,
            "analysis_results": {"items": items},
            "total_patents": total_patents,
            "high_risk_count": high_risk_count,
            "csv_content": csv_content,
        }

    except Exception as e:
        # エラー処理（既存と同様）
        ...
```

---

### 4.3 System Server API（拡張）

#### 4.3.1 統合メッセージ API（既存、変更なし）

**Endpoint**: `POST /api/threads/:threadId/messages`

**Request Body**:

```typescript
interface SendMessageRequest {
  content: string;
  agentType: AIAgentType; // "PATENT_CLEARANCE"
  agentOptions?: {
    inventionClaims?: string;
    targetPatentNumbers?: string[];
    csvFileName?: string;
  };
}
```

**Response**:

```typescript
interface SendMessageResponse {
  userMessage: MessageRes;
  aiMessage?: MessageRes;
  taskId?: string;
  status: "completed" | "processing" | "error";
}
```

#### 4.3.2 詳細情報一覧取得（新規）

**Endpoint**: `GET /api/patent-clearance/:taskId/details`

**Response**:

```typescript
interface GetPatentClearanceDetailsResponse {
  status: string;
  details: PatentClearanceTaskDetail[];
}

interface PatentClearanceTaskDetail {
  patentClearanceTaskDetailId: string;
  patentClearanceTaskId: string;
  comparisonId: string;
  patentNumber: string;
  patentTitle: string;
  infringementScore: number;
  summary: string;
  googlePatentsUrl?: string;
  claimDetails: ClaimDetail[];
  overallJudgment: string;
  createdAt: Date;
  updatedAt: Date;
}

interface ClaimDetail {
  claim_item: string;
  claim_content: string;
  product_match: string;
  rationale: string;
}
```

**実装**:

`system-server/src/api/routes/patentClearance.ts`:

```typescript
// GET /api/patent-clearance/:taskId/details
app.get("/api/patent-clearance/:taskId/details", async (c) => {
  try {
    const taskId = c.req.param("taskId");
    const details = await getPatentClearanceDetailsByTaskId(taskId);

    return c.json({
      status: "success",
      details,
    });
  } catch (error) {
    console.error("詳細情報取得エラー:", error);
    return c.json(
      {
        status: "error",
        message: "詳細情報の取得に失敗しました",
      },
      500
    );
  }
});
```

#### 4.3.3 特定詳細情報取得（新規）

**Endpoint**: `GET /api/patent-clearance/details/:detailId`

**Response**:

```typescript
interface GetPatentClearanceDetailResponse {
  status: string;
  detail: PatentClearanceTaskDetail;
}
```

**実装**:

```typescript
// GET /api/patent-clearance/details/:detailId
app.get("/api/patent-clearance/details/:detailId", async (c) => {
  try {
    const detailId = c.req.param("detailId");
    const detail = await getPatentClearanceDetailById(detailId);

    if (!detail) {
      return c.json(
        {
          status: "error",
          message: "詳細情報が見つかりませんでした",
        },
        404
      );
    }

    return c.json({
      status: "success",
      detail,
    });
  } catch (error) {
    console.error("詳細情報取得エラー:", error);
    return c.json(
      {
        status: "error",
        message: "詳細情報の取得に失敗しました",
      },
      500
    );
  }
});
```

---

### 4.4 System Server サービス層（更新）

#### 4.4.1 特許クリアランス実行処理の更新

**ファイル**: `system-server/src/services/patentClearance.ts`

**主な変更点**:

1. `analysisResults` に MCP Server の `items` を保存
2. `PatentClearanceTaskDetail` を保存（各 `comparison_table` ごと）

**実装例**:

```typescript
export const executePatentClearance = async (
  threadId: string,
  userId: string,
  inventionClaims: string,
  targetPatentNumbers: string[]
): Promise<PatentClearanceResult> => {
  try {
    const taskId = `patent_clearance_${Date.now()}`;

    // PatentClearanceTaskをDBに作成
    const task = await globalPrisma.patentClearanceTask.create({
      data: {
        threadId,
        userId,
        taskId,
        inventionClaims,
        targetPatentNumbers,
        status: PatentClearanceStatus.PROCESSING,
      },
    });

    console.log(
      `特許クリアランス分析開始: threadId=${threadId}, taskId=${taskId}`
    );

    // AI Agent Serverを呼び出し
    const response = await fetch(
      `${AI_AGENT_SERVER_URL}/patent-clearance/execute`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          task_id: taskId,
          thread_id: threadId,
          user_id: userId,
          invention_claims: inventionClaims,
          target_patent_numbers: targetPatentNumbers,
          temperature: 0.1,
        }),
      }
    );

    if (!response.ok) {
      const errorText = await response.text();
      throw new Error(`AI Agent Server API call failed: ${response.status}`);
    }

    const result: PatentClearanceResult = await response.json();

    // 結果をDBに保存
    if (result.status === "completed") {
      const analysisResults = result.analysis_results || { items: [] };

      // PatentClearanceTask を更新
      await globalPrisma.patentClearanceTask.update({
        where: { patentClearanceTaskId: task.patentClearanceTaskId },
        data: {
          status: PatentClearanceStatus.COMPLETED,
          analysisResults: analysisResults, // JSON データ
          totalPatents: result.totalPatents || null,
          highRiskCount: result.highRiskCount || null,
          csvContent: result.csvContent || null, // オプション（後方互換性）
        },
      });

      // PatentClearanceTaskDetail を保存
      const items = analysisResults.items || [];
      for (const item of items) {
        for (const comparisonTable of item.comparison_tables || []) {
          await globalPrisma.patentClearanceTaskDetail.create({
            data: {
              patentClearanceTaskId: task.patentClearanceTaskId,
              comparisonId: comparisonTable.comparison_id,
              patentNumber: comparisonTable.patent_number,
              patentTitle: comparisonTable.patent_title,
              infringementScore: item.infringement_score,
              summary: item.summary,
              googlePatentsUrl: item.google_patents_url || null,
              claimDetails: comparisonTable.claim_details, // JSON
              overallJudgment: comparisonTable.overall_judgment,
            },
          });
        }
      }

      console.log(`特許クリアランス分析完了: taskId=${taskId}`);
    } else {
      // エラーの場合
      await globalPrisma.patentClearanceTask.update({
        where: { patentClearanceTaskId: task.patentClearanceTaskId },
        data: {
          status: PatentClearanceStatus.ERROR,
          errorMessage: result.errorMessage || "Unknown error",
        },
      });
    }

    return result;
  } catch (error) {
    console.error("特許クリアランス分析に失敗しました:", error);
    throw error;
  }
};

/**
 * タスクIDから詳細情報一覧を取得
 */
export const getPatentClearanceDetailsByTaskId = async (taskId: string) => {
  try {
    // まずタスクを取得
    const task = await globalPrisma.patentClearanceTask.findUnique({
      where: { taskId },
    });

    if (!task) {
      throw new Error("タスクが見つかりませんでした");
    }

    // 詳細情報を取得
    const details = await globalPrisma.patentClearanceTaskDetail.findMany({
      where: { patentClearanceTaskId: task.patentClearanceTaskId },
      orderBy: { createdAt: "asc" },
    });

    return details;
  } catch (error) {
    console.error("詳細情報取得エラー:", error);
    throw new Error("詳細情報の取得に失敗しました");
  }
};

/**
 * 詳細情報IDから特定の詳細情報を取得
 */
export const getPatentClearanceDetailById = async (detailId: string) => {
  try {
    const detail = await globalPrisma.patentClearanceTaskDetail.findUnique({
      where: { patentClearanceTaskDetailId: detailId },
    });

    return detail;
  } catch (error) {
    console.error("詳細情報取得エラー:", error);
    throw new Error("詳細情報の取得に失敗しました");
  }
};
```

---

## 5. Frontend 設計

### 5.1 既存コンポーネント更新

#### 5.1.1 PatentClearanceResultTable（更新）

**ファイル**: `frontend/src/components/pages/talk-room/parts/patent-clearance-result-table/index.tsx`

**主な変更点**:

1. **CSV パース → JSON データ直接表示**: `analysisResults.items` を直接表示
2. **詳細ページへのリンク追加**: 各行に「詳細」ボタンを追加
3. **CSV ダウンロード機能**: JSON データを CSV に変換してダウンロード

**Props の変更**:

```typescript
interface PatentClearanceResultTableProps {
  // 旧: csvContent: string;
  analysisResults: AnalysisResults; // 新: JSON データ
  totalPatents: number;
  highRiskCount: number;
  csvFileName?: string;
}

interface AnalysisResults {
  items: ClearanceItem[];
}

interface ClearanceItem {
  patent_number: string;
  patent_title: string;
  infringement_score: number;
  summary: string;
  google_patents_url: string;
  comparison_tables: ComparisonTable[];
}
```

**実装例**:

```typescript
export const PatentClearanceResultTable: React.FC<
  PatentClearanceResultTableProps
> = ({ analysisResults, totalPatents, highRiskCount, csvFileName }) => {
  const [currentPage, setCurrentPage] = useState(1);
  const itemsPerPage = 10;

  // JSON データをテーブル行に変換
  const tableData = useMemo((): ClearanceTableRow[] => {
    try {
      const items = analysisResults.items || [];

      return items.map((item) => ({
        patentNumber: item.patent_number,
        patentTitle: item.patent_title,
        infringementScore: item.infringement_score,
        summary: item.summary,
        googlePatentsUrl: item.google_patents_url,
        // 詳細ページ用の情報
        comparisonTables: item.comparison_tables || [],
      }));
    } catch (error) {
      console.error("JSON データパースエラー:", error);
      return [];
    }
  }, [analysisResults]);

  // CSV ダウンロード（JSON → CSV 変換）
  const handleDownload = () => {
    try {
      const csvData = convertAnalysisResultsToCSV(analysisResults);
      downloadCSV(csvData, csvFileName || "patent_clearance_result.csv");
    } catch (error) {
      console.error("CSV ダウンロードエラー:", error);
      alert("CSV のダウンロードに失敗しました");
    }
  };

  return (
    <div className="mt-4 bg-white rounded-lg shadow-md">
      {/* ヘッダー（既存と同様） */}
      {/* ... */}

      {/* テーブル */}
      <div className="overflow-x-auto">
        <table className="w-full">
          <thead>
            <tr className="bg-gray-50 border-b border-gray-200">
              <th>特許番号</th>
              <th>特許名</th>
              <th>一致可能性</th>
              <th>要約</th>
              <th>リンク</th>
              <th>詳細</th> {/* 新規追加 */}
            </tr>
          </thead>
          <tbody>
            {tableData.map((row, index) => (
              <tr key={`${row.patentNumber}-${index}`}>
                <td>{row.patentNumber}</td>
                <td>{row.patentTitle}</td>
                <td>
                  <InfringementScoreBadge score={row.infringementScore} />
                </td>
                <td>{row.summary}</td>
                <td>
                  {row.googlePatentsUrl && (
                    <a
                      href={row.googlePatentsUrl}
                      target="_blank"
                      rel="noopener noreferrer"
                    >
                      <ExternalLinkIcon />
                    </a>
                  )}
                </td>
                <td>
                  {/* 詳細ページへのリンク（新規追加） */}
                  {row.comparisonTables.length > 0 && (
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => {
                        const detailId = row.comparisonTables[0].comparison_id;
                        window.open(
                          `/patent-clearance-detail/${detailId}`,
                          "_blank"
                        );
                      }}
                    >
                      詳細
                    </Button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* ページネーション（既存と同様） */}
    </div>
  );
};
```

**CSV 変換ユーティリティ**:

```typescript
/**
 * JSON データを CSV に変換
 */
const convertAnalysisResultsToCSV = (
  analysisResults: AnalysisResults
): string => {
  const items = analysisResults.items || [];

  // CSVヘッダー
  const header = [
    "特許番号",
    "特許名",
    "一致可能性",
    "要約",
    "Google Patents URL",
  ];

  // CSVデータ行
  const rows = items.map((item) => [
    item.patent_number,
    item.patent_title,
    item.infringement_score.toString(),
    item.summary,
    item.google_patents_url,
  ]);

  // CSV文字列生成
  const csvContent = [header, ...rows]
    .map((row) => row.map((cell) => `"${cell}"`).join(","))
    .join("\n");

  return csvContent;
};

/**
 * CSV ダウンロード
 */
const downloadCSV = (csvContent: string, filename: string) => {
  const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = filename;
  link.click();
};
```

---

### 5.2 新規コンポーネント

#### 5.2.1 PatentClearanceDetailPage

**ファイル**: `frontend/src/components/pages/patent-clearance-detail/[detailId]/index.tsx`

**目的**: 特許クリアランスの詳細対比表ページを表示

**URL**: `/patent-clearance-detail/:detailId`

**実装例**:

```typescript
import React, { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { Button } from "@/components/shared/ui-elements/button";
import { DownloadIcon, ArrowLeftIcon } from "@radix-ui/react-icons";

interface ClaimDetail {
  claim_item: string;
  claim_content: string;
  product_match: string; // "○" / "x" / "-"
  rationale: string;
}

interface PatentClearanceTaskDetail {
  patentClearanceTaskDetailId: string;
  comparisonId: string;
  patentNumber: string;
  patentTitle: string;
  infringementScore: number;
  summary: string;
  googlePatentsUrl?: string;
  claimDetails: ClaimDetail[];
  overallJudgment: string; // "一致" / "不一致"
  createdAt: Date;
  updatedAt: Date;
}

export const PatentClearanceDetailPage: React.FC = () => {
  const { detailId } = useParams<{ detailId: string }>();
  const navigate = useNavigate();
  const [detail, setDetail] = useState<PatentClearanceTaskDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchDetail = async () => {
      try {
        setLoading(true);
        const response = await fetch(
          `/api/patent-clearance/details/${detailId}`
        );

        if (!response.ok) {
          throw new Error("詳細情報の取得に失敗しました");
        }

        const data = await response.json();
        setDetail(data.detail);
      } catch (err) {
        console.error("詳細情報取得エラー:", err);
        setError(
          err instanceof Error ? err.message : "詳細情報の取得に失敗しました"
        );
      } finally {
        setLoading(false);
      }
    };

    if (detailId) {
      fetchDetail();
    }
  }, [detailId]);

  // CSV ダウンロード
  const handleDownloadCSV = () => {
    if (!detail) return;

    try {
      const csvContent = convertDetailToCSV(detail);
      downloadCSV(
        csvContent,
        `patent_clearance_detail_${detail.patentNumber}.csv`
      );
    } catch (error) {
      console.error("CSV ダウンロードエラー:", error);
      alert("CSV のダウンロードに失敗しました");
    }
  };

  // 戻るボタン
  const handleBack = () => {
    navigate(-1);
  };

  // ローディング・エラー状態
  if (loading) {
    return <div className="p-4">読み込み中...</div>;
  }

  if (error) {
    return (
      <div className="p-4">
        <p className="text-red-600">{error}</p>
        <Button onClick={handleBack} className="mt-4">
          戻る
        </Button>
      </div>
    );
  }

  if (!detail) {
    return (
      <div className="p-4">
        <p>詳細情報が見つかりませんでした</p>
        <Button onClick={handleBack} className="mt-4">
          戻る
        </Button>
      </div>
    );
  }

  // ハイライト色を取得
  const getProductMatchColor = (match: string): string => {
    if (match === "○") return "bg-red-100 text-red-800"; // 赤（一致）
    return "bg-gray-100 text-gray-800"; // グレー（不一致・該当なし）
  };

  const getJudgmentColor = (judgment: string): string => {
    if (judgment === "一致") return "bg-red-100 text-red-800"; // 赤（一致）
    return "bg-gray-100 text-gray-800"; // グレー（不一致）
  };

  return (
    <div className="min-h-screen bg-gray-50 p-6">
      {/* ヘッダー */}
      <div className="max-w-7xl mx-auto bg-white rounded-lg shadow-md p-6 mb-6">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-4">
            <Button
              onClick={handleBack}
              variant="ghost"
              size="sm"
              className="flex items-center gap-2"
            >
              <ArrowLeftIcon className="h-4 w-4" />
              戻る
            </Button>
            <h1 className="text-2xl font-bold text-gray-900">
              ⚖️ 特許クリアランス詳細対比表
            </h1>
          </div>
          <Button
            onClick={handleDownloadCSV}
            variant="outline"
            size="sm"
            className="flex items-center gap-2"
          >
            <DownloadIcon className="h-4 w-4" />
            CSV ダウンロード
          </Button>
        </div>

        {/* 特許情報サマリー */}
        <div className="border-t border-gray-200 pt-4 mt-4">
          <div className="grid grid-cols-2 gap-4 text-sm">
            <div>
              <span className="font-medium text-gray-700">特許番号:</span>
              <span className="ml-2 text-gray-900">{detail.patentNumber}</span>
            </div>
            <div>
              <span className="font-medium text-gray-700">特許名:</span>
              <span className="ml-2 text-gray-900">{detail.patentTitle}</span>
            </div>
            <div>
              <span className="font-medium text-gray-700">一致可能性:</span>
              <span className="ml-2 text-gray-900">
                {detail.infringementScore}
              </span>
            </div>
            <div>
              <span className="font-medium text-gray-700">全体の判定:</span>
              <span
                className={`ml-2 px-2 py-1 rounded ${getJudgmentColor(
                  detail.overallJudgment
                )}`}
              >
                {detail.overallJudgment}
              </span>
            </div>
          </div>
          <div className="mt-4">
            <span className="font-medium text-gray-700">要約:</span>
            <p className="ml-2 text-gray-900 mt-1">{detail.summary}</p>
          </div>
        </div>
      </div>

      {/* 詳細対比表テーブル */}
      <div className="max-w-7xl mx-auto bg-white rounded-lg shadow-md overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="bg-gray-50 border-b border-gray-200">
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-700 uppercase tracking-wider w-32">
                  請求項
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-700 uppercase tracking-wider">
                  請求項内容
                </th>
                <th className="px-4 py-3 text-center text-xs font-medium text-gray-700 uppercase tracking-wider w-24">
                  対比
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-700 uppercase tracking-wider">
                  判定の根拠
                </th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {detail.claimDetails.map((claim, index) => (
                <tr key={index} className="hover:bg-gray-50">
                  <td className="px-4 py-3 text-sm font-medium text-gray-900">
                    {claim.claim_item}
                  </td>
                  <td className="px-4 py-3 text-sm text-gray-900">
                    <div className="whitespace-pre-wrap">
                      {claim.claim_content}
                    </div>
                  </td>
                  <td className="px-4 py-3 text-center">
                    <span
                      className={`inline-flex items-center px-3 py-1 rounded-full text-sm font-medium ${getProductMatchColor(
                        claim.product_match
                      )}`}
                    >
                      {claim.product_match}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-sm text-gray-600">
                    <div className="whitespace-pre-wrap">{claim.rationale}</div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* フッター情報 */}
      <div className="max-w-7xl mx-auto mt-4 text-sm text-gray-600">
        <p>
          対比: <span className="font-medium">○ = 一致</span>,{" "}
          <span className="font-medium">x = 不一致</span>,{" "}
          <span className="font-medium">- = 該当なし</span>
        </p>
      </div>
    </div>
  );
};

/**
 * 詳細情報を CSV に変換
 */
const convertDetailToCSV = (detail: PatentClearanceTaskDetail): string => {
  // CSVヘッダー
  const header = ["請求項", "請求項内容", "開発製品との対比", "判定の根拠"];

  // CSVデータ行
  const rows = detail.claimDetails.map((claim) => [
    claim.claim_item,
    claim.claim_content,
    claim.product_match,
    claim.rationale,
  ]);

  // CSV文字列生成
  const csvContent = [header, ...rows]
    .map((row) => row.map((cell) => `"${cell}"`).join(","))
    .join("\n");

  return csvContent;
};

/**
 * CSV ダウンロード
 */
const downloadCSV = (csvContent: string, filename: string) => {
  const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = filename;
  link.click();
};
```

---

## 6. 処理フロー

### 6.1 特許クリアランス実行フロー（詳細）

```mermaid
sequenceDiagram
    actor User
    participant Frontend
    participant SystemServer as System Server
    participant AIServer as AI Agent Server
    participant MCPServer as MCP Server
    participant DB as PostgreSQL

    Note over User,DB: 特許クリアランス実行フロー（Ver.2.0）

    User->>Frontend: 1. 構成表入力、特許番号CSVアップロード
    Frontend->>SystemServer: 2. POST /api/threads/:threadId/messages<br/>{agentType: PATENT_CLEARANCE, inventionClaims, targetPatentNumbers}

    SystemServer->>DB: 3. ユーザーメッセージを保存
    SystemServer->>AIServer: 4. POST /patent-clearance/execute

    AIServer->>DB: 5. PatentClearanceTask作成（PROCESSING）
    AIServer->>MCPServer: 6. POST /api/v1/mcp/patent/clearance

    MCPServer->>MCPServer: 7. 各特許を分析<br/>（Azure OpenAI利用）
    MCPServer->>MCPServer: 8. JSONサマリー生成<br/>(items, comparison_tables, claim_details)

    MCPServer-->>AIServer: 9. レスポンス返却<br/>{items, total_patents, high_risk_count}

    AIServer->>AIServer: 10. analysis_results を作成<br/>{"items": [...]}

    AIServer-->>SystemServer: 11. 結果返却<br/>{status: completed, analysis_results, ...}

    SystemServer->>DB: 12. PatentClearanceTask更新<br/>(analysisResults, COMPLETED)

    loop 各 comparison_table
        SystemServer->>DB: 13. PatentClearanceTaskDetail作成<br/>(comparisonId, claimDetails, overallJudgment)
    end

    SystemServer->>DB: 14. AIメッセージ保存
    SystemServer-->>Frontend: 15. AIメッセージ表示<br/>analysisResults送信

    Frontend->>Frontend: 16. analysisResults.items を表示<br/>（詳細リンク付き）

    Frontend-->>User: 17. サマリー表表示<br/>（特許番号、スコア、詳細ボタン）
```

---

### 6.2 詳細ページ表示フロー

```mermaid
sequenceDiagram
    actor User
    participant Frontend
    participant SystemServer as System Server
    participant DB as PostgreSQL

    Note over User,DB: 詳細ページ表示フロー

    User->>Frontend: 1. サマリー表で「詳細」ボタンをクリック

    Frontend->>Frontend: 2. 新しいタブで<br/>/patent-clearance-detail/:detailId を開く

    Frontend->>SystemServer: 3. GET /api/patent-clearance/details/:detailId

    SystemServer->>DB: 4. PatentClearanceTaskDetail取得<br/>(detailId)

    DB-->>SystemServer: 5. 詳細情報返却<br/>(claimDetails, overallJudgment)

    SystemServer-->>Frontend: 6. レスポンス返却<br/>{status: success, detail}

    Frontend->>Frontend: 7. 詳細対比表テーブル表示<br/>（請求項、内容、対比、根拠）

    Frontend-->>User: 8. 詳細ページ表示<br/>（ハイライト付き）
```

---

## 7. エラーハンドリング

### 7.1 MCP Server レスポンス形式エラー

**エラーコード**: `MCP_RESPONSE_FORMAT_ERROR`

**原因**: MCP Server のレスポンスに `items` が含まれていない、または形式が不正

**対応**:

```typescript
// AI Agent Server: patent_clearance_service.py
result = await call_mcp_clearance(invention_claims, target_patent_numbers)

if not result or "items" not in result:
    raise Exception("MCP Server のレスポンス形式が不正です")

items = result.get("items", [])
if not isinstance(items, list):
    raise Exception("items が配列形式ではありません")
```

**ユーザーへの通知**:

```
「特許クリアランス分析中にエラーが発生しました。
MCP Server のレスポンス形式が不正です。システム管理者にお問い合わせください。」
```

---

### 7.2 詳細情報取得エラー

**エラーコード**: `DETAIL_NOT_FOUND`

**原因**: 指定された `detailId` の詳細情報が存在しない

**対応**:

```typescript
// System Server: patentClearance.ts
export const getPatentClearanceDetailById = async (detailId: string) => {
  const detail = await globalPrisma.patentClearanceTaskDetail.findUnique({
    where: { patentClearanceTaskDetailId: detailId },
  });

  if (!detail) {
    throw new Error("詳細情報が見つかりませんでした");
  }

  return detail;
};
```

**ユーザーへの通知**:

```
「詳細情報が見つかりませんでした。
サマリー表から再度お試しください。」
```

---

### 7.3 JSON → CSV 変換エラー

**エラーコード**: `CSV_CONVERSION_ERROR`

**原因**: JSON データが不正で CSV に変換できない

**対応**:

```typescript
// Frontend: csvParser.ts
const convertAnalysisResultsToCSV = (
  analysisResults: AnalysisResults
): string => {
  try {
    const items = analysisResults.items || [];

    if (!Array.isArray(items)) {
      throw new Error("items が配列形式ではありません");
    }

    // CSV生成処理
    // ...

    return csvContent;
  } catch (error) {
    console.error("CSV 変換エラー:", error);
    throw new Error("CSV への変換に失敗しました");
  }
};
```

**ユーザーへの通知**:

```
「CSV のダウンロードに失敗しました。
データ形式に問題がある可能性があります。」
```

---

### 7.4 PatentClearanceTaskDetail 保存エラー

**エラーコード**: `DETAIL_SAVE_ERROR`

**原因**: `comparison_tables` が空、または `comparison_id` が重複

**対応**:

```typescript
// System Server: patentClearance.ts
const items = analysisResults.items || [];

for (const item of items) {
  const comparisonTables = item.comparison_tables || [];

  if (comparisonTables.length === 0) {
    console.warn(
      `特許 ${item.patent_number} に comparison_tables がありません`
    );
    continue;
  }

  for (const comparisonTable of comparisonTables) {
    try {
      await globalPrisma.patentClearanceTaskDetail.create({
        data: {
          patentClearanceTaskId: task.patentClearanceTaskId,
          comparisonId: comparisonTable.comparison_id,
          // ...
        },
      });
    } catch (error) {
      // 重複エラーの場合はスキップ
      if (error.code === "P2002") {
        console.warn(
          `comparisonId ${comparisonTable.comparison_id} が既に存在します`
        );
        continue;
      }

      // その他のエラー
      throw error;
    }
  }
}
```

**ユーザーへの通知**:

```
「一部の詳細情報の保存に失敗しました。
サマリー表は正しく表示されますが、詳細ページが利用できない場合があります。」
```

---

## 8. 実装タスク

### Phase 1: データベース設計・マイグレーション

**優先度**: 最高

- [ ] `PatentClearanceTaskDetail` モデルを Prisma スキーマに追加
  - `system-server/src/vendors/prisma/schema.prisma` 更新
- [ ] `PatentClearanceTask` モデルに Relation 追加
  - `patentClearanceTaskDetails PatentClearanceTaskDetail[]`
- [ ] `User` モデルに Relation 追加（既に存在する場合はスキップ）
- [ ] マイグレーションファイル作成
  - `npx prisma migrate dev --name add-patent-clearance-task-detail`
- [ ] マイグレーション実行・確認

**成果物**:

- `system-server/src/vendors/prisma/schema.prisma` (更新)
- マイグレーションファイル

---

### Phase 2: AI Agent Server 実装

**優先度**: 最高

#### 2.1 サービス層更新

- [ ] `ai-agent-server/services/patent_clearance_service.py` 更新
  - `execute_clearance_analysis()` 関数を更新
    - MCP Server のレスポンス構造変更に対応（`items` を受け取り）
    - `analysis_results` を作成（`{"items": items}`）
    - System Server に `analysis_results` を送信
  - `update_task_result()` 関数のシグネチャ変更
    - `analysis_results` パラメータ追加
    - `csv_content` をオプションに変更

**実装例**:

```python
def update_task_result(
    task_id: str,
    analysis_results: dict,  # 新規追加
    total_patents: int,
    high_risk_count: int,
    csv_content: str = None  # オプション
) -> None:
    """タスクの結果を更新"""
    if task_id in _task_store:
        _task_store[task_id]["analysis_results"] = analysis_results
        _task_store[task_id]["csv_content"] = csv_content
        _task_store[task_id]["total_patents"] = total_patents
        _task_store[task_id]["high_risk_count"] = high_risk_count
```

#### 2.2 レスポンススキーマ更新

- [ ] `ai-agent-server/scheme/res/patent_clearance_response.py` 更新
  - `PatentClearanceResponse` に `analysis_results` フィールド追加

**実装例**:

```python
class PatentClearanceResponse(BaseModel):
    status: str
    message: str
    task_id: str
    thread_id: str
    # 新スキーマ対応
    analysis_results: dict | None = None
    total_patents: int | None = None
    high_risk_count: int | None = None
    # 後方互換性
    csv_content: str | None = None
    error_message: str | None = None
```

#### 2.3 テスト

- [ ] ユニットテスト作成・更新
  - `tests/services/test_patent_clearance_service.py`
  - MCP Server のレスポンスモックを新スキーマに更新

**成果物**:

- `ai-agent-server/services/patent_clearance_service.py` (更新)
- `ai-agent-server/scheme/res/patent_clearance_response.py` (更新)
- ユニットテスト

---

### Phase 3: System Server 実装

**優先度**: 高

#### 3.1 サービス層更新

- [ ] `system-server/src/services/patentClearance.ts` 更新
  - `executePatentClearance()` 関数を更新
    - AI Agent Server から `analysis_results` を受け取り
    - `PatentClearanceTask.analysisResults` に保存
    - `PatentClearanceTaskDetail` を保存（各 `comparison_table` ごと）
  - 新関数追加
    - `getPatentClearanceDetailsByTaskId(taskId: string)`
    - `getPatentClearanceDetailById(detailId: string)`

**実装例** (既に「4.4.1 特許クリアランス実行処理の更新」に記載):

```typescript
// executePatentClearance() の更新
// getPatentClearanceDetailsByTaskId() の追加
// getPatentClearanceDetailById() の追加
```

#### 3.2 API エンドポイント追加

- [ ] `system-server/src/api/routes/patentClearance.ts` 作成（または更新）
  - `GET /api/patent-clearance/:taskId/details`
  - `GET /api/patent-clearance/details/:detailId`

#### 3.3 型定義追加

- [ ] `system-server/src/types/entity/PatentClearanceTaskDetail.ts` 作成

**実装例**:

```typescript
/**
 * 特許クリアランスタスク詳細エンティティ
 */
export interface PatentClearanceTaskDetail {
  patentClearanceTaskDetailId: string;
  patentClearanceTaskId: string;
  comparisonId: string;
  patentNumber: string;
  patentTitle: string;
  infringementScore: number;
  summary: string;
  googlePatentsUrl?: string;
  claimDetails: ClaimDetail[];
  overallJudgment: string;
  createdAt: Date;
  updatedAt: Date;
}

export interface ClaimDetail {
  claim_item: string;
  claim_content: string;
  product_match: string;
  rationale: string;
}

/**
 * 詳細情報一覧取得APIレスポンス
 */
export interface GetPatentClearanceDetailsResponse {
  status: string;
  details: PatentClearanceTaskDetail[];
}

/**
 * 詳細情報取得APIレスポンス
 */
export interface GetPatentClearanceDetailResponse {
  status: string;
  detail: PatentClearanceTaskDetail;
}
```

- [ ] `system-server/src/types/entity/PatentClearanceTask.ts` 更新
  - `analysisResults` の型を明確化

**実装例**:

```typescript
export interface PatentClearanceTask {
  // ... 既存フィールド ...
  analysisResults?: AnalysisResults; // 型を明確化
}

export interface AnalysisResults {
  items: ClearanceItem[];
}

export interface ClearanceItem {
  patent_number: string;
  patent_title: string;
  infringement_score: number;
  summary: string;
  google_patents_url: string;
  comparison_tables: ComparisonTable[];
}

export interface ComparisonTable {
  comparison_id: string;
  patent_number: string;
  patent_title: string;
  claim_details: ClaimDetail[];
  overall_judgment: string;
}
```

#### 3.4 テスト

- [ ] 統合テスト作成
  - `system-server/src/tests/integration/patentClearance.test.ts`
  - 詳細情報保存テスト
  - 詳細情報取得テスト

**成果物**:

- `system-server/src/services/patentClearance.ts` (更新)
- `system-server/src/api/routes/patentClearance.ts` (新規または更新)
- `system-server/src/types/entity/PatentClearanceTaskDetail.ts` (新規)
- `system-server/src/types/entity/PatentClearanceTask.ts` (更新)
- 統合テスト

---

### Phase 4: Frontend 実装

**優先度**: 高

#### 4.1 既存コンポーネント更新

- [ ] `frontend/src/components/pages/talk-room/parts/patent-clearance-result-table/index.tsx` 更新
  - Props を変更（`csvContent` → `analysisResults`）
  - JSON データを直接表示（CSV パース処理を削除）
  - 詳細ページへのリンクボタン追加
  - CSV ダウンロード機能更新（JSON → CSV 変換）

#### 4.2 ユーティリティ関数追加

- [ ] `frontend/src/utils/csvConverter.ts` 作成
  - `convertAnalysisResultsToCSV(analysisResults: AnalysisResults): string`
  - `convertDetailToCSV(detail: PatentClearanceTaskDetail): string`
  - `downloadCSV(csvContent: string, filename: string): void`

**実装例**:

```typescript
/**
 * JSON データを CSV に変換
 */
export const convertAnalysisResultsToCSV = (
  analysisResults: AnalysisResults
): string => {
  // 既に「5.1.1 PatentClearanceResultTable」に記載
};

export const convertDetailToCSV = (
  detail: PatentClearanceTaskDetail
): string => {
  // 既に「5.2.1 PatentClearanceDetailPage」に記載
};

export const downloadCSV = (csvContent: string, filename: string): void => {
  // 既に「5.2.1 PatentClearanceDetailPage」に記載
};
```

#### 4.3 新規ページコンポーネント追加

- [ ] `frontend/src/components/pages/patent-clearance-detail/[detailId]/index.tsx` 作成

  - 詳細対比表ページコンポーネント
  - 詳細情報取得 API 呼び出し
  - テーブル表示（請求項、内容、対比、根拠）
  - ハイライト表示（○=赤、x/-=-グレー）
  - CSV ダウンロードボタン
  - 戻るボタン

- [ ] ルーティング追加
  - `frontend/src/App.tsx` または `router.tsx` に追加

**実装例**:

```typescript
import { PatentClearanceDetailPage } from "@/components/pages/patent-clearance-detail/[detailId]";

// ルーター設定
<Route
  path="/patent-clearance-detail/:detailId"
  element={<PatentClearanceDetailPage />}
/>;
```

#### 4.4 型定義追加

- [ ] `frontend/src/types/entity/PatentClearanceTaskDetail.ts` 作成

**実装例** (既に「4.3.3 型定義追加」に記載):

```typescript
export interface PatentClearanceTaskDetail {
  // ...
}

export interface ClaimDetail {
  // ...
}
```

- [ ] `frontend/src/types/entity/PatentClearanceTask.ts` 更新
  - `analysisResults` の型を明確化

#### 4.5 テスト

- [ ] コンポーネントテスト作成
  - `PatentClearanceResultTable` のテスト
  - `PatentClearanceDetailPage` のテスト

**成果物**:

- `frontend/src/components/pages/talk-room/parts/patent-clearance-result-table/index.tsx` (更新)
- `frontend/src/utils/csvConverter.ts` (新規)
- `frontend/src/components/pages/patent-clearance-detail/[detailId]/index.tsx` (新規)
- `frontend/src/types/entity/PatentClearanceTaskDetail.ts` (新規)
- `frontend/src/types/entity/PatentClearanceTask.ts` (更新)
- ルーティング設定 (更新)
- コンポーネントテスト

---

### Phase 5: ドキュメント更新

**優先度**: 中

#### 5.1 MCP Server ドキュメント更新

- [ ] `docs/mcp-server/tools/patent_clearance.md` 更新
  - レスポンススキーマを CSV → JSON サマリー形式に変更
  - `items`, `comparison_tables`, `claim_details` の説明追加
  - サンプルレスポンスを JSON 形式に更新

**更新例**:

````markdown
## レスポンス

```json
{
  "items": [
    {
      "patent_number": "JP2021-123456",
      "patent_title": "高強度樹脂組成物",
      "infringement_score": 85,
      "summary": "本発明と類似の構成要素を含む",
      "google_patents_url": "https://patents.google.com/patent/JP2021123456",
      "comparison_tables": [
        {
          "comparison_id": "01935c8f-1234-7890-abcd-ef1234567890",
          "patent_number": "JP2021-123456",
          "patent_title": "高強度樹脂組成物",
          "claim_details": [
            {
              "claim_item": "請求項1",
              "claim_content": "ポリエチレン樹脂と、炭素繊維と、を含む高強度樹脂組成物。",
              "product_match": "○",
              "rationale": "発明製品もポリエチレン樹脂と炭素繊維を含むため、一致する。"
            }
          ],
          "overall_judgment": "侵害"
        }
      ]
    }
  ],
  "total_patents": 5,
  "high_risk_count": 2
}
```
````

````

#### 5.2 CLAUDE.md 更新

- [ ] `CLAUDE.md` 更新
  - 特許クリアランス機能の説明を更新
  - 詳細ページ機能の追加
  - データモデルに `PatentClearanceTaskDetail` を追加

**更新例**:

```markdown
### Patent Clearance Module

特許クリアランス（対比表チェック）を行う機能:

**主な機能**:

1. **構成表入力**: 発明製品の説明テキストを入力
2. **特許番号 CSV アップロード**: クリアランス対象特許番号リストを CSV でアップロード（必須）
3. **一致可能性分析**: MCP Server を利用して各特許の一致可能性（0-100）を算出
4. **対比表表示**: 分析結果をテーブル形式で表示（特許番号、特許名、一致可能性、要約、リンク、詳細ボタン）
5. **詳細対比表ページ**: 各特許の請求項ごとの詳細な対比情報を表示（Ver.2.0 で追加）

**データ構造** (Ver.2.0):

- MCP Server は JSON サマリー形式で返却（`items`, `comparison_tables`, `claim_details`）
- System Server は `PatentClearanceTask` と `PatentClearanceTaskDetail` に保存
- Frontend は JSON データを直接表示、CSV ダウンロード機能を提供

**Implementation spans**:

- **Database**:
  - `PatentClearanceTask` モデル - タスク状態管理
  - `PatentClearanceTaskDetail` モデル - 詳細対比表管理（Ver.2.0 で追加）
  - `PatentClearanceStatus` enum - ステータス管理

- **Documentation**:
  - `/docs/spec-driven-dev/patent/patent-clearance.md` - 基本設計書
  - `/docs/spec-driven-dev/patent/patent-clearance-detail.md` - 詳細機能設計書（Ver.2.0）
  - `/docs/requirements/patent/patent-clearance-detail.md` - 詳細機能要件定義（Ver.2.0）
````

#### 5.3 設計書の最終確認

- [ ] `docs/spec-driven-dev/patent/patent-clearance-detail.md` の最終確認
  - 誤字脱字チェック
  - シーケンス図・フロー図の確認
  - コードサンプルの確認

**成果物**:

- `docs/mcp-server/tools/patent_clearance.md` (更新)
- `CLAUDE.md` (更新)
- `docs/spec-driven-dev/patent/patent-clearance-detail.md` (最終確認)

---

## 9. まとめ

本設計書では、特許クリアランス機能の詳細情報表示機能（Ver.2.0）の設計を定義しました。

### 9.1 主要な設計ポイント

1. **MCP Server のスキーマ変更対応**: CSV 形式 → JSON サマリー形式への移行
2. **データモデル拡張**: `PatentClearanceTaskDetail` エンティティの追加
3. **詳細ページの追加**: 請求項ごとの詳細な対比情報を表示
4. **後方互換性**: `csvContent` フィールドを維持（オプション）
5. **堅牢性**: エラーハンドリングとバリデーション
6. **拡張性**: 将来の機能拡張を考慮した設計

### 9.2 実装の優先順位

1. **Phase 1**: データベース設計・マイグレーション (最高優先度)
2. **Phase 2**: AI Agent Server 実装 (最高優先度)
3. **Phase 3**: System Server 実装 (高優先度)
4. **Phase 4**: Frontend 実装 (高優先度)
5. **Phase 5**: ドキュメント更新 (中優先度)

### 9.3 成功基準

- ✅ MCP Server の新スキーマ（`items`, `comparison_tables`, `claim_details`）を正しく受け取れる
- ✅ `PatentClearanceTask` と `PatentClearanceTaskDetail` を DB に保存できる
- ✅ サマリー表を JSON データから表示できる
- ✅ 各行に詳細ページへのリンクが表示される
- ✅ 詳細ページで請求項ごとの詳細情報が表示される
- ✅ ハイライト表示が正しく動作する（○=赤、x/-=-グレー、一致=赤、不一致=グレー）
- ✅ CSV ダウンロード機能が動作する（JSON → CSV 変換）
- ✅ エラーが適切にハンドリングされ、ユーザーに通知される
- ✅ 既存の特許クリアランス機能と共存できる

この設計に基づいて段階的に実装を進めることで、高品質な特許クリアランス詳細機能を実現します。

---

## 10. 付録

### 10.1 参考資料

- **要件書**: `docs/requirements/patent/patent-clearance-detail.md`
- **基本設計書**: `docs/spec-driven-dev/patent/patent-clearance.md`
- **MCP Server ツールドキュメント**: `docs/mcp-server/tools/patent_clearance.md`
- **MCP Server レスポンススキーマ**: `mcp-server/app/api/presentation/response/mcp/patent/clearance_response.py`
- **System Server 実装**: `system-server/src/services/patentClearance.ts`
- **Frontend コンポーネント**: `frontend/src/components/pages/talk-room/parts/patent-clearance-result-table/index.tsx`

### 10.2 用語集

| 用語                          | 説明                                                                                 |
| ----------------------------- | ------------------------------------------------------------------------------------ |
| **特許クリアランス**          | 発明製品が既存特許を侵害していないかを調査・確認する作業                             |
| **対比表**                    | 発明製品の構成要素と既存特許の請求項を比較した表                                     |
| **一致可能性**                | 特許侵害のリスクを示すスコア（0-100、70 以上が高リスク）                             |
| **構成表**                    | 発明製品の構成要素や請求項を記載したテキスト                                         |
| **JSON サマリー**             | MCP Server が返却する JSON 形式の対比表データ（`items`, `comparison_tables` を含む） |
| **PatentClearanceTaskDetail** | 特許クリアランスの詳細対比表を管理するエンティティ                                   |
| **comparison_id**             | 対比表の一意識別子（UUID）                                                           |
| **claim_details**             | 請求項ごとの詳細情報（請求項番号、内容、対比、根拠）                                 |
| **overall_judgment**          | 全体の判定結果（"一致" / "不一致"）                                                  |
| **product_match**             | 開発製品との対比（"○" = 一致、"x" = 不一致、"-" = 該当なし）                         |

### 10.3 改訂履歴

| バージョン | 日付       | 変更内容                                                                                      | 担当者      |
| ---------- | ---------- | --------------------------------------------------------------------------------------------- | ----------- |
| 1.0        | 2025-10-17 | 初版作成（特許クリアランス基本機能）                                                          | Claude Code |
| 2.0        | 2025-10-23 | 詳細機能追加（MCP Server スキーマ変更対応、詳細ページ追加、`PatentClearanceTaskDetail` 追加） | Claude Code |

---

以上
