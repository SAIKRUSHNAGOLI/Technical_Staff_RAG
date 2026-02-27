# 特許ワード検索 AI Agent 機能 設計書 Ver.2

- 作成日: 2025-10-29
- 対応要件定義書: `docs/requirements/patent/patent-word-search.ver.2.md`

## 1. 概要

### 1.1 目的

BigQuery に格納された特許データベースから、ユーザーが直接指定したキーワードでワード検索を行い、さらに**出願年**と**特許ステータス**でフィルタリングできる機能を提供します。
ユーザーは UI 上でカラムごとにキーワードを入力し、フィルタリング条件を設定して、即座に検索を実行できます。

### 1.2 主な機能

Ver.1 の機能に加えて、以下のフィルタリング機能を追加します:

**Ver.1 の機能（継承）**:
- **カラム別キーワード直接入力**: UI 上で各カラム（構成要素、実施例、タイトル、請求項、使用用途）にキーワードを直接入力
- **1キーワード1Input方式**: 各カラムに対して複数のInputフィールドを動的に追加可能（カンマ区切り廃止）
- **Input動的追加/削除**: 「+」ボタンでInputフィールド追加、「×」ボタンで削除
- **マッチモード選択**: AND / OR 検索の選択
- **BigQuery 検索**: 複数カラム・複数キーワードでの柔軟な検索
- **カラム別キーワード指定**: キーワードごとに異なるカラムを指定できる高度な検索
- **結果表示**: テーブル形式での検索結果表示

**Ver.2 の新機能**:
- **出願年フィルタリング**: 出願年（`claim_date`）のレンジを選択するスライダーUI
- **特許ステータスフィルタリング**: 特許のステータス（`stage`）を選択するプルダウンメニューUI（無効/審査中/審査請求前/有効）

### 1.3 検索対象

**BigQuery テーブル**: `main-design-387806.usage_analysis.bi_data_ver3`

**キーワード検索対象カラム**（Ver.1から継承）:

- `material_text` (構成要素)
- `example_name` (実施例)
- `title` (タイトル)
- `claim_text` (請求項)
- `usage_text` (使用用途)

**フィルタリング条件カラム**（Ver.2で追加）:

- `claim_date` (出願年) - YYYY/MM/DD形式、BETWEEN句またはBETWEEN句で範囲検索
- `stage` (特許のステータス) - 無効/審査中/審査請求前/有効、**LIKE検索で部分一致**
  - BigQueryの`stage`カラムには「有効（特許権存続中）」のようなバリエーションが含まれる場合があるため、LIKE検索を使用
  - 例: `stage LIKE '%有効%'` で「有効」「有効（特許権存続中）」などにマッチ

**表示用カラム**（検索には使用しないが取得して表示）:

- `publication_number` (特許の公開番号)
- `gpatent_id` (Google Patents の ID)
- `patent_url` (Google Patents の URL)

---

## 2. アーキテクチャ設計

### 2.1 システム構成

```
┌─────────────┐
│   Frontend  │ (React/Vite)
│             │ - AI Agent選択UI
│             │ - カラム別入力フォームUI
│             │ - フィルタリングUI (出願年スライダー、ステータス選択)
│             │ - 検索結果テーブル
└──────┬──────┘
       │ REST API
       ↓
┌─────────────┐
│   System    │ (Node.js/Hono)
│   Server    │ - API Gateway
│             │ - パラメータバリデーション（フィルタリング条件含む）
│             │ - タスク管理
└──────┬──────┘
       │ REST API
       ↓
┌─────────────┐
│ AI Agent    │ (Python/FastAPI)
│   Server    │ - BigQuery検索実行（フィルタリング条件追加）
│             │ (ヒアリングAI削除)
└──────┬──────┘
       │
       ↓
┌─────────────┐
│  BigQuery   │
│             │ - 特許データベース
│             │ - bi_data_ver3
│             │ - WHERE句でフィルタリング
└─────────────┘
```

### 2.2 設計原則

- **直接入力方式の採用**: ヒアリングAIを廃止し、UI上で直接キーワード入力
- **シンプルなワークフロー**: UI入力（キーワード + フィルタリング条件） → 検索実行 → 結果表示の3ステップ
- **関数型プログラミング**: サービス層は関数型で実装
- **SSE 通信**: 進捗通知は Server-Sent Events を使用
- **非同期処理**: バックグラウンドタスクで検索を実行

---

## 3. システムフロー

### 3.1 全体フロー

```
[User] → [Frontend (入力フォーム + フィルタリングUI)] → [System Server] → [AI Agent Server] → [BigQuery]
                                                              ↓
                                                      [PostgreSQL]
                                                      (タスク状態管理)
```

### 3.2 詳細シーケンス

#### フロー全体

```md
1. User: UI 上で「特許ワード検索」AI Agent を選択
2. User: カラム別入力フォームでキーワードを入力（1キーワード1Input方式）
   - 構成要素:
     - Input 1: ポリマー
     - Input 2: 樹脂 (「+」ボタンで追加)
   - 請求項:
     - Input 1: アルコール
   - 使用用途:
     - Input 1: 耐熱性
     - Input 2: 高温 (「+」ボタンで追加)
   - マッチモード: OR
3. User: フィルタリング条件を設定（Ver.2の新機能）
   - 出願年: 2018年 〜 2023年（スライダーで選択）
   - 特許ステータス: 有効（プルダウンで選択）
4. User: 検索ボタンをクリック
5. Frontend: 入力バリデーション
   - 最低1つのキーワードが入力されているか確認
   - 出願年のFrom ≤ To を確認
   - エラーがあればエラーメッセージ表示
6. Frontend → System Server: POST /threads/:threadId/messages
   {
     content: "検索を実行します",
     agentType: "PATENT_WORD_SEARCH",
     agentOptions: {
       keywordColumnMappings: [
         { keyword: "ポリマー", targetColumns: ["material_text"] },
         { keyword: "樹脂", targetColumns: ["material_text"] },
         { keyword: "アルコール", targetColumns: ["claim_text"] },
         { keyword: "耐熱性", targetColumns: ["usage_text"] },
         { keyword: "高温", targetColumns: ["usage_text"] }
       ],
       keywordMatchMode: "OR",
       claimDateFrom: "2018-01-01",
       claimDateTo: "2023-12-31",
       stage: "有効"
     }
   }
7. System Server:
   - パラメータバリデーション（フィルタリング条件含む）
   - タスク作成（PatentWordSearchTask）
   - AI Agent Server に検索リクエスト送信: POST /patent-word-search/search
8. AI Agent Server:
   - BigQuery 検索実行（フィルタリング条件を追加）
   - 検索ロジック: `search_keywords_with_column_mapping()` + フィルタリング
9. AI Agent Server → System Server: SSE で進捗通知 (phase: "SEARCHING")
10. BigQuery: 検索実行（WHERE句でキーワード検索 + フィルタリング）
11. AI Agent Server:
    - 検索結果を取得
    - タスクを完了状態に更新
12. AI Agent Server → System Server: 検索結果送信 (phase: "COMPLETED")
13. System Server → Frontend: 検索結果返却
14. Frontend: テーブル形式で検索結果を表示
15. User: 結果確認
    - 必要に応じて検索条件を変更して再検索
```

---

## 4. UI設計

### 4.1 カラム別入力フォーム（Ver.1から継承）

特許ワード検索では、**1キーワード1Input方式**を採用します。従来のカンマ区切り入力を廃止し、各カラムに対して複数のInputフィールドを動的に追加できるUIを提供します。

*(Ver.1の設計を継承 - 詳細は `patent-word-search.md` の Section 4 を参照)*

### 4.2 フィルタリング条件UI（Ver.2の新機能）

#### 4.2.1 State管理

**TypeScript型定義**:

```typescript
// フィルタリング条件
interface FilteringOptions {
  claimDateFrom: string | null;  // 出願年From (YYYY-MM-DD形式)
  claimDateTo: string | null;    // 出願年To (YYYY-MM-DD形式)
  stage: string | null;          // 特許ステータス
}

// 初期State
const initialFilteringState: FilteringOptions = {
  claimDateFrom: null,
  claimDateTo: null,
  stage: null,
};

// 特許ステータスの選択肢
const STAGE_OPTIONS = [
  { value: "無効", label: "無効" },
  { value: "審査中", label: "審査中" },
  { value: "審査請求前", label: "審査請求前" },
  { value: "有効", label: "有効" },
];
```

#### 4.2.2 Reactコンポーネント設計

```typescript
// フィルタリングパネルコンポーネント
function FilteringOptionsPanel({
  filteringOptions,
  onChange
}: {
  filteringOptions: FilteringOptions;
  onChange: (options: FilteringOptions) => void;
}) {
  // 出願年From変更ハンドラー
  const handleClaimDateFromChange = (date: string | null) => {
    onChange({
      ...filteringOptions,
      claimDateFrom: date,
    });
  };

  // 出願年To変更ハンドラー
  const handleClaimDateToChange = (date: string | null) => {
    onChange({
      ...filteringOptions,
      claimDateTo: date,
    });
  };

  // 特許ステータス変更ハンドラー
  const handleStageChange = (stage: string | null) => {
    onChange({
      ...filteringOptions,
      stage,
    });
  };

  return (
    <div>
      <h3>フィルタリング条件（オプション）</h3>

      {/* 出願年レンジ選択 */}
      <div>
        <label>出願年</label>
        <div>
          <input
            type="date"
            value={filteringOptions.claimDateFrom || ""}
            onChange={(e) => handleClaimDateFromChange(e.target.value || null)}
            placeholder="開始日"
          />
          <span> 〜 </span>
          <input
            type="date"
            value={filteringOptions.claimDateTo || ""}
            onChange={(e) => handleClaimDateToChange(e.target.value || null)}
            placeholder="終了日"
          />
        </div>
      </div>

      {/* 特許ステータス選択 */}
      <div>
        <label>特許ステータス</label>
        <select
          value={filteringOptions.stage || ""}
          onChange={(e) => handleStageChange(e.target.value || null)}
        >
          <option value="">すべて</option>
          {STAGE_OPTIONS.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
      </div>
    </div>
  );
}
```

#### 4.2.3 UI例

```
┌─────────────────────────────────────────────────┐
│ 特許ワード検索                                    │
├─────────────────────────────────────────────────┤
│ 【キーワード検索】                               │
│ 構成要素:                                        │
│   [ポリマー             ] [×]  [+ 追加]         │
│   [樹脂                ] [×]                    │
│                                                  │
│ 実施例:                                          │
│   [                    ]       [+ 追加]         │
│                                                  │
│ タイトル:                                        │
│   [                    ]       [+ 追加]         │
│                                                  │
│ 請求項:                                          │
│   [アルコール           ] [×]  [+ 追加]         │
│                                                  │
│ 使用用途:                                        │
│   [耐熱性              ] [×]  [+ 追加]         │
│   [高温                ] [×]                    │
│                                                  │
│ マッチモード: ○ AND  ◉ OR                       │
│                                                  │
│ 【フィルタリング条件（オプション）】              │
│ 出願年:                                          │
│   [2018-01-01] 〜 [2023-12-31]                  │
│                                                  │
│ 特許ステータス:                                  │
│   [有効 ▼] (すべて/無効/審査中/審査請求前/有効) │
│                                                  │
│ [検索実行]                                       │
└─────────────────────────────────────────────────┘
```

#### 4.2.4 バリデーション

- **最低1つのキーワード入力**：送信時に全てのInputが空の場合はエラー
- **空文字列除外**：送信時に空のInputフィールドは`KeywordColumnMapping`から除外
- **出願年の妥当性チェック**：`claimDateFrom` ≤ `claimDateTo`であることを確認
- **検索実行中の制御**：検索ボタンを無効化、ローディングインジケーター表示

---

## 5. データモデル設計

### 5.1 PatentWordSearchTask モデル（拡張）

Ver.2では、`PatentWordSearchTask`モデルにフィルタリング条件フィールドを追加します。

**Prisma スキーマ**:

```prisma
model PatentWordSearchTask {
  patentWordSearchTaskId String @id @default(uuid(7)) // UUID v7を指定する。
  threadId String // スレッドを特定するための外部キー
  userId String // ユーザーを特定するための外部キー
  taskId String @unique // AI Agent Serverから送信されるタスクID

  // 検索パラメータ（新しいデータ構造）
  keywordColumnMappings Json? // キーワード・カラムマッピング: [{"keyword": "アルコール", "target_columns": ["claim_text"]}, ...]
  keywordMatchMode String @default("OR") // "AND" or "OR"

  // 検索パラメータ（後方互換性のため維持）
  keywords String[] // 検索キーワードリスト（keywordColumnMappingsから生成）
  targetColumns String[] // 検索対象カラム（全カラム指定の場合のみ使用）

  // フィルタリング条件（Ver.2で追加）
  claimDateFrom DateTime? // 出願年From
  claimDateTo DateTime? // 出願年To
  stage String? // 特許ステータス（無効/審査中/審査請求前/有効）

  // ステータス
  status PatentWordSearchStatus @default(SEARCHING) // タスクのステータス

  // 検索結果
  resultCount Int? // 検索結果件数
  results Json? // 検索結果データ (JSON形式)

  // エラー情報
  errorMessage String? // エラーメッセージ

  // タイムスタンプ
  createdAt DateTime @default(now())
  updatedAt DateTime @updatedAt @default(now())

  @@map("patent_word_search_task") // テーブル名を指定する。

  // Relation関係
  // (既存のリレーション定義を維持)
}
```

**Migration ファイル名**: `20XX-XX-XX-add-filtering-to-patent-word-search-task.sql`

**Migration 内容**:

```sql
-- AlterTable
ALTER TABLE "patent_word_search_task" ADD COLUMN "claimDateFrom" TIMESTAMP(3),
ADD COLUMN "claimDateTo" TIMESTAMP(3),
ADD COLUMN "stage" TEXT;
```

### 5.2 TypeScript型定義（System Server）

**ファイル**: `system-server/src/types/entity/PatentWordSearchTask.ts`

```typescript
export interface PatentWordSearchTask {
  patentWordSearchTaskId: string;
  threadId: string;
  userId: string;
  taskId: string;
  keywordColumnMappings?: Array<{
    keyword: string;
    targetColumns?: string[];
  }>;
  keywordMatchMode: string;
  keywords: string[];
  targetColumns: string[];
  claimDateFrom?: Date; // Ver.2で追加
  claimDateTo?: Date;   // Ver.2で追加
  stage?: string;       // Ver.2で追加
  status: PatentWordSearchStatus;
  resultCount?: number;
  results?: any;
  errorMessage?: string;
  createdAt: Date;
  updatedAt: Date;
}
```

---

## 6. API設計

### 6.1 統合API（System Server）

**エンドポイント**: `POST /threads/:threadId/messages`

#### リクエストスキーマ

**ファイル**: `system-server/src/validations/message.ts`

```typescript
export const sendMessageWithAgentSchema = z
  .object({
    content: z.string().min(1).max(10000),
    agentType: z.nativeEnum(AIAgentType),
    agentOptions: z
      .object({
        // ... 既存のフィールド
        keywordColumnMappings: z
          .array(
            z.object({
              keyword: z.string(),
              targetColumns: z.array(z.string()).optional(),
            })
          )
          .optional(),
        keywordMatchMode: z.enum(["AND", "OR"]).optional(),
        // Ver.2で追加: フィルタリング条件
        claimDateFrom: z.string().optional(), // YYYY-MM-DD形式
        claimDateTo: z.string().optional(),   // YYYY-MM-DD形式
        stage: z.string().optional(),         // 無効/審査中/審査請求前/有効
      })
      .optional(),
  })
  .refine(
    (data) => {
      // 出願年From ≤ 出願年To のチェック
      if (data.agentOptions?.claimDateFrom && data.agentOptions?.claimDateTo) {
        return new Date(data.agentOptions.claimDateFrom) <= new Date(data.agentOptions.claimDateTo);
      }
      return true;
    },
    {
      message: "出願年From は 出願年To 以前である必要があります",
      path: ["agentOptions", "claimDateFrom"],
    }
  );
```

#### リクエスト例

```json
{
  "content": "検索を実行します",
  "agentType": "PATENT_WORD_SEARCH",
  "agentOptions": {
    "keywordColumnMappings": [
      { "keyword": "ポリマー", "targetColumns": ["material_text"] },
      { "keyword": "アルコール", "targetColumns": ["claim_text"] }
    ],
    "keywordMatchMode": "OR",
    "claimDateFrom": "2018-01-01",
    "claimDateTo": "2023-12-31",
    "stage": "有効"
  }
}
```

### 6.2 AI Agent Server API

**エンドポイント**: `POST /patent-word-search/search`

#### リクエストスキーマ（Python）

**ファイル**: `ai-agent-server/scheme/req/patent_word_search_request.py`

```python
class PatentWordSearchDirectSearchRequest(BaseModel):
    """
    特許ワード検索直接検索リクエスト（ヒアリングなし）
    Ver.2: フィルタリング条件追加
    """
    task_id: str
    thread_id: str
    user_id: str
    keyword_column_mappings: List[KeywordColumnMapping]
    keyword_match_mode: str  # "AND" | "OR"

    # Ver.2で追加: フィルタリング条件
    claim_date_from: Optional[str] = None  # YYYY-MM-DD形式
    claim_date_to: Optional[str] = None    # YYYY-MM-DD形式
    stage: Optional[str] = None            # 無効/審査中/審査請求前/有効
```

---

## 7. BigQuery検索ロジック拡張

### 7.1 検索関数の拡張

**ファイル**: `ai-agent-server/scripts/big_query_search.py`

#### 関数シグネチャ

```python
def search_keywords_with_column_mapping(
    project_id: str,
    dataset_id: str,
    table_id: str,
    keyword_column_mappings: list[dict],
    keyword_match_mode: str = "OR",
    # Ver.2で追加: フィルタリング条件
    claim_date_from: str | None = None,
    claim_date_to: str | None = None,
    stage: str | None = None
) -> list[dict]:
```

#### WHERE句の構築

```python
# 既存のキーワード検索条件（Ver.1から継承）
keyword_match_operator = " AND " if keyword_match_mode.upper() == "AND" else " OR "
where_clause = keyword_match_operator.join(keyword_conditions)

# フィルタリング条件を追加（Ver.2）
filtering_conditions = []

# 出願年フィルタ
if claim_date_from and claim_date_to:
    filtering_conditions.append(
        f"claim_date BETWEEN '{claim_date_from}' AND '{claim_date_to}'"
    )
elif claim_date_from:
    filtering_conditions.append(f"claim_date >= '{claim_date_from}'")
elif claim_date_to:
    filtering_conditions.append(f"claim_date <= '{claim_date_to}'")

# 特許ステータスフィルタ（LIKE検索で部分一致）
if stage:
    safe_stage = stage.replace("'", "\\'")
    # LIKE検索を使用（「有効（特許権存続中）」のようなバリエーションに対応）
    filtering_conditions.append(f"stage LIKE '%{safe_stage}%'")

# WHERE句を統合
if filtering_conditions:
    where_clause = f"({where_clause}) AND ({' AND '.join(filtering_conditions)})"
```

#### 完全な実装例

```python
def search_keywords_with_column_mapping(
    project_id: str,
    dataset_id: str,
    table_id: str,
    keyword_column_mappings: list[dict],
    keyword_match_mode: str = "OR",
    claim_date_from: str | None = None,
    claim_date_to: str | None = None,
    stage: str | None = None
) -> list[dict]:
    """
    キーワードごとに異なるカラムを指定して検索し、
    さらに出願年と特許ステータスでフィルタリングする（Ver.2）。
    """
    client = bigquery.Client(project=project_id)

    if not keyword_column_mappings:
        raise ValueError("少なくとも1つのキーワード・カラムマッピングを指定してください")

    full_table = f"`{project_id}.{dataset_id}.{table_id}`"

    # キーワード検索条件を生成（Ver.1から継承）
    keyword_conditions = []
    for mapping in keyword_column_mappings:
        keyword = mapping.get("keyword")
        target_columns = mapping.get("target_columns", DEFAULT_TARGET_COLUMNS)
        use_regex = mapping.get("use_regex", False)

        if not keyword:
            continue

        safe_keyword = keyword.replace("'", "\\'")

        column_conditions = []
        for col in target_columns:
            if use_regex:
                column_conditions.append(f"REGEXP_CONTAINS({col}, r'{safe_keyword}')")
            else:
                column_conditions.append(f"{col} LIKE '%{safe_keyword}%'")

        keyword_condition = "(" + " OR ".join(column_conditions) + ")"
        keyword_conditions.append(keyword_condition)

    if not keyword_conditions:
        raise ValueError("有効なキーワードが見つかりませんでした")

    # キーワード条件をANDまたはORで結合
    keyword_match_operator = " AND " if keyword_match_mode.upper() == "AND" else " OR "
    where_clause = keyword_match_operator.join(keyword_conditions)

    # フィルタリング条件を追加（Ver.2）
    filtering_conditions = []

    # 出願年フィルタ
    if claim_date_from and claim_date_to:
        filtering_conditions.append(
            f"claim_date BETWEEN '{claim_date_from}' AND '{claim_date_to}'"
        )
    elif claim_date_from:
        filtering_conditions.append(f"claim_date >= '{claim_date_from}'")
    elif claim_date_to:
        filtering_conditions.append(f"claim_date <= '{claim_date_to}'")

    # 特許ステータスフィルタ（LIKE検索で部分一致）
    if stage:
        safe_stage = stage.replace("'", "\\'")
        # LIKE検索を使用（「有効（特許権存続中）」のようなバリエーションに対応）
        filtering_conditions.append(f"stage LIKE '%{safe_stage}%'")

    # WHERE句を統合
    if filtering_conditions:
        where_clause = f"({where_clause}) AND ({' AND '.join(filtering_conditions)})"

    query = f"""
    SELECT *
    FROM {full_table}
    WHERE {where_clause}
    """

    # 実行
    query_job = client.query(query)
    result = query_job.result()

    # 結果を辞書形式で取得
    rows = [dict(row) for row in result]
    return rows
```

**使用例**:

```python
# 例: ポリマーを構成要素で検索、出願年2018〜2023、特許ステータス「有効」でフィルタリング
results = search_keywords_with_column_mapping(
    project_id=PROJECT_ID,
    dataset_id=DATASET,
    table_id=TABLE,
    keyword_column_mappings=[
        {"keyword": "ポリマー", "target_columns": ["material_text"]},
    ],
    keyword_match_mode="OR",
    claim_date_from="2018-01-01",
    claim_date_to="2023-12-31",
    stage="有効"  # LIKE検索で「有効」を含むレコードを検索
)
print(f"検索結果: {len(results)}件")
```

**生成されるSQLクエリ例**:

```sql
SELECT *
FROM `main-design-387806.usage_analysis.bi_data_ver3`
WHERE (material_text LIKE '%ポリマー%') AND (claim_date BETWEEN '2018-01-01' AND '2023-12-31' AND stage LIKE '%有効%')
```

### 7.2 定数の更新

**ファイル**: `ai-agent-server/scripts/big_query_search.py`

```python
# 検索対象カラムのリスト（キーワード検索）
DEFAULT_TARGET_COLUMNS = [
    "material_text",  # 構成要素
    "example_name",   # 実施例
    "title",          # タイトル
    "claim_text",     # 請求項
    "usage_text"      # 使用用途
]

# Ver.2で追加: フィルタリング対象カラム（キーワード検索には使用しない）
FILTERING_COLUMNS = [
    "claim_date",  # 出願年 (YYYY/MM/DD)
    "stage",       # 特許のステータス (無効 / 審査中 / 審査請求前 / 有効)
]

# 表示用カラム（検索には使用しないが取得する）
DISPLAY_COLUMNS = [
    "publication_number", # 特許の公開番号
    "gpatent_id",         # Google Patents の ID
    "patent_url",         # Google Patents の URL
]
```

---

## 8. サービス層実装

### 8.1 AI Agent Server サービス層

**ファイル**: `ai-agent-server/services/patent_word_search_service.py`

**変更箇所**:
- `execute_direct_search()`関数にフィルタリング条件引数を追加
- BigQuery検索呼び出し時にフィルタリング条件を渡す
- AIメッセージにフィルタリング条件を含める

### 8.2 System Server サービス層

**ファイル**: `system-server/src/services/patentWordSearch.ts`

**変更箇所**:
- `executePatentWordSearchDirect()`関数にフィルタリング条件引数を追加
- DB作成時にフィルタリング条件を保存
- AI Agent Server呼び出し時にフィルタリング条件を送信

---

## 9. エラーハンドリング

### 9.1 バリデーションエラー

#### Frontend バリデーション

```typescript
// 検索実行前のバリデーション
const validateSearchParams = (
  columnKeywords: ColumnKeywords,
  filteringOptions: FilteringOptions
): { isValid: boolean; errors: string[] } => {
  const errors: string[] = [];

  // キーワードチェック
  const hasKeyword = Object.values(columnKeywords).some(
    (keywords) => keywords.some((kw) => kw.trim() !== "")
  );

  if (!hasKeyword) {
    errors.push("最低1つのキーワードを入力してください");
  }

  // 出願年チェック
  if (filteringOptions.claimDateFrom && filteringOptions.claimDateTo) {
    const fromDate = new Date(filteringOptions.claimDateFrom);
    const toDate = new Date(filteringOptions.claimDateTo);

    if (fromDate > toDate) {
      errors.push("出願年From は 出願年To 以前である必要があります");
    }
  }

  return {
    isValid: errors.length === 0,
    errors,
  };
};
```

### 9.2 エラーメッセージ一覧

| エラー種別 | エラーメッセージ | 対処方法 |
|-----------|----------------|---------|
| キーワード未入力 | 最低1つのキーワードを入力してください | キーワードを1つ以上入力 |
| 出願年範囲エラー | 出願年From は 出願年To 以前である必要があります | 出願年範囲を正しく設定 |
| 特許ステータス不正 | 特許ステータスは「無効」「審査中」「審査請求前」「有効」のいずれかである必要があります | 正しいステータスを選択 |
| BigQuery検索失敗 | BigQuery検索に失敗しました: [詳細エラー] | システム管理者に連絡 |

---

## 10. 実装タスク

### Phase 1: データベース設計・マイグレーション（最優先）

**タスク**:

1. Prismaスキーマ更新 (`schema.prisma`)
2. Migrationファイル作成
3. TypeScript型定義更新

**成功基準**:
- ✅ Migrationが正常に実行される
- ✅ 既存データに影響がない
- ✅ TypeScript型定義が正しく生成される

### Phase 2: AI Agent Server実装（高優先度）

**タスク**:

1. BigQuery検索ロジック拡張 (`big_query_search.py`)
2. リクエストスキーマ更新 (`patent_word_search_request.py`)
3. サービス層更新 (`patent_word_search_service.py`)
4. APIルート更新 (`patent_word_search.py`)

**成功基準**:
- ✅ BigQuery検索でフィルタリング条件が正しく適用される
- ✅ テストケースが全て通る

### Phase 3: System Server実装（高優先度）

**タスク**:

1. バリデーションスキーマ更新 (`message.ts`)
2. サービス層更新 (`patentWordSearch.ts`)
3. 型定義更新 (`SendMessageWithAgentReq.ts`)
4. AgentDispatcher更新 (`agentDispatcher.ts`)

**成功基準**:
- ✅ バリデーションが正しく動作する
- ✅ フィルタリング条件がDBに正しく保存される

### Phase 4: Frontend実装（高優先度）

**タスク**:

1. フィルタリングUIコンポーネント作成
2. メインフォーム統合
3. バリデーション実装
4. API呼び出し更新
5. 検索結果表示更新

**成功基準**:
- ✅ フィルタリングUIが正しく表示される
- ✅ バリデーションが正しく動作する
- ✅ 検索結果にフィルタリング条件が反映される

### Phase 5: テスト（中優先度）

**タスク**:

1. 単体テスト作成・更新
2. 統合テスト作成・更新
3. 手動テスト

**成功基準**:
- ✅ 全てのテストが通る
- ✅ カバレッジ80%以上を維持

### Phase 6: ドキュメント・デプロイ（中優先度）

**タスク**:

1. ドキュメント更新
2. デプロイ準備
3. デプロイ実行

**成功基準**:
- ✅ ドキュメントが最新状態に更新されている
- ✅ デプロイが正常に完了する

---

## 11. 変更履歴

### Ver.2 (2025-10-29)

**追加機能**:
- 出願年（`claim_date`）レンジでのフィルタリング機能
- 特許ステータス（`stage`）でのフィルタリング機能
- フィルタリングUI（出願年スライダー、ステータスプルダウン）

**変更箇所**:
- **AI Agent Server**: BigQuery検索ロジック、リクエストスキーマ、サービス層
- **System Server**: バリデーションスキーマ、サービス層、Prismaスキーマ
- **Frontend**: フィルタリングUIコンポーネント、バリデーション強化

**後方互換性**:
- ✅ フィルタリング条件はオプションのため、既存のリクエストもそのまま動作
- ✅ 既存のタスクデータに影響なし（新フィールドはnull許容）

### Ver.1 (2025-10-23)

**主な機能**:
- ヒアリングAI廃止、カラム別キーワード直接入力方式
- 1キーワード1Input方式
- Input動的追加/削除
- AND/OR検索
- BigQuery検索

---

## 12. まとめ

### 12.1 設計のポイント

1. **後方互換性**: Ver.1の機能を維持しながら、フィルタリング機能を追加
2. **オプショナル設計**: フィルタリング条件はすべてオプションで、既存の検索フローに影響なし
3. **拡張性**: 今後さらにフィルタリング条件を追加しやすい設計
4. **ユーザビリティ**: 直感的なUIで出願年とステータスを選択可能
5. **データベース設計**: Prismaスキーマでフィルタリング条件を永続化

### 12.2 優先順位

1. **最高優先度**: Phase 1（データベース設計・マイグレーション）、Phase 4（Frontend UI）
2. **高優先度**: Phase 2（AI Agent Server）、Phase 3（System Server）
3. **中優先度**: Phase 5（テスト）、Phase 6（ドキュメント・デプロイ）

### 12.3 成功基準

- ✅ UI上で出願年レンジを選択できる
- ✅ UI上で特許ステータスを選択できる
- ✅ フィルタリング条件が検索結果に正しく反映される
- ✅ フィルタリング条件なしでも検索できる（後方互換性）
- ✅ 出願年範囲のバリデーションが正しく動作する
- ✅ BigQuery検索でフィルタリング条件が正しく適用される
- ✅ エラーが適切にハンドリングされ、ユーザーに通知される
- ✅ テストケースが全て通る（カバレッジ80%以上）
- ✅ ドキュメントが最新状態に更新されている

---

**設計書作成日**: 2025-10-29
**バージョン**: Ver.2
**作成者**: Claude Code
