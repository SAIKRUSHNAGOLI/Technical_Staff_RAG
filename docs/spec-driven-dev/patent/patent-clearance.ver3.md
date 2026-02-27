# 特許クリアランス AI Agent 機能 設計書（ver3.0）

## 変更履歴

| バージョン | 日付       | 変更内容                                                                    |
| ---------- | ---------- | --------------------------------------------------------------------------- |
| 3.0        | 2025-12-01 | MCP ツールスキーマ変更対応（JSON 形式完全移行、構成要件ごとの詳細評価追加） |
| 2.0        | 2025-10-27 | MCP Server の patent-db 統合を追加                                          |
| 1.1        | 2025-10-17 | 特許番号リスト入力を CSV ファイルアップロード必須に変更                     |
| 1.0        | 2025-10-17 | 初版作成                                                                    |

---

## 1. 概要

### 1.1 目的

発明製品の説明と対象特許を比較し、特許一致可能性を分析する AI Agent 機能を提供します。
AI Agent は MCP Server の`patent_clearance`ツールを利用して、**JSON 形式の対比表**を生成し、詳細な一致可能性評価を行います。

### 1.2 MCP ツールスキーマ変更（ver3.0）

**主な変更点**:

1. **CSV 形式廃止 → JSON 形式完全移行**

   - 旧: `csv_content` (Base64 エンコードされた CSV)
   - 新: `items` 配列（JSON 形式、構造化データ）

2. **構成要件ごとの詳細評価（`claim_item_details`）追加**

   - 請求項の各構成要件について、個別にスコアリング
   - 一致した製品特徴の明示
   - 技術的判定根拠の詳細化

3. **新規フィールド追加**

   - `patent_code`: 特許コード（例: "JP2021123456A"）
   - `google_patents_url`: Google Patents URL（自動生成）
   - `comparison_id`: 対比表の一意な ID（UUID）
   - `claim_number`: 請求項番号（文字列）
   - `match_score`: 一致度スコア（0-100）

4. **`product_match` の表記変更**
   - 旧: "○" / "x" / "-"
   - 新: "○" / "△" / "✕"（△ が追加、部分一致を表す）

### 1.3 主な機能

- **特許クリアランス分析**: 発明製品の説明テキストと対象特許番号リストを比較
- **一致可能性評価**: 各特許の一致可能性（0-100）を算出
- **対比表 JSON 生成**: 分析結果を JSON 形式で出力（階層構造）
- **構成要件ごとの詳細評価**: 各構成要件の一致度を個別に評価
- **テーブル表示**: 結果を見やすいテーブル形式でフロントエンドに表示
- **詳細ページ**: 対比表の詳細情報を別ページで表示

---

## 2. データモデル設計（ver3.0 対応）

### 2.1 PatentClearanceTask (PostgreSQL)

既にデータベーススキーマは新スキーマに対応済みです。

**変更点**:

- ✅ `analysisResults` フィールドを追加（JSON 形式、items 配列を格納）
- ✅ `PatentClearanceTaskDetail` モデルを新規追加（対比表の詳細情報を格納）
- ✅ `comparisonId` にユニーク制約を追加（対比表 ID をキーとして使用）

### 2.2 対比表 JSON 構造（ver3.0）

#### 2.2.1 AnalysisResults 全体構造

```typescript
interface AnalysisResults {
  items: PatentAnalysisItem[];
  total_patents: number;
  high_risk_count: number;
  meta: {
    tool: "patent_clearance";
    generated_at: string; // ISO 8601形式
    version: "v1";
  };
}
```

#### 2.2.2 PatentAnalysisItem

```typescript
interface PatentAnalysisItem {
  patent_number: string; // 例: "JP2021-123456"
  patent_code: string; // 例: "JP2021123456A"
  patent_title: string;
  infringement_score: number; // 0-100（一致可能性）
  summary: string; // 一致可能性の要約
  google_patents_url: string; // 例: "https://patents.google.com/patent/JP2021123456A"
  comparison_tables: ComparisonTable[]; // 通常は1要素
  claims: Claim[]; // 請求項詳細情報
}
```

**ソート順**: `infringement_score` 降順（高リスク順）→ 同じスコアの場合は `patent_code` 昇順

#### 2.2.3 ComparisonTable

```typescript
interface ComparisonTable {
  comparison_id: string; // UUID（例: "01jbh4h25kzqmw7s3rtd9n8tgj"）
  patent_number: string;
  patent_title: string;
  overall_judgment: string; // 総合判定（例: "侵害"、"侵害の可能性あり"、"侵害なし"）
  claim_details: ClaimDetail[]; // 請求項ごとの詳細分析
}
```

#### 2.2.4 ClaimDetail

```typescript
interface ClaimDetail {
  claim_item: string; // 例: "請求項1"
  claim_number: string; // 例: "1"
  claim_content: string; // 請求項の内容
  product_match: string; // ○ / △ / ✕
  match_score: number; // 0-100（100=完全一致、1-99=部分一致、0=類似性なし）
  rationale: string; // 判定根拠
  claim_item_details: ClaimItemDetail[]; // ← ver3.0で追加（構成要件ごとの詳細評価）
}
```

**product_match の意味**:

- **○**: 完全一致（`match_score` = 100）- 開発製品が請求項の構成要素を完全に充足
- **△**: 部分一致（`match_score` = 1-99）- 開発製品が請求項の構成要素を部分的に充足
- **✕**: 類似性なし（`match_score` = 0）- 開発製品が請求項の構成要素を充足しない

#### 2.2.5 ClaimItemDetail（ver3.0 新規追加）

```typescript
interface ClaimItemDetail {
  item_number: string; // 構成要件番号（例: "1", "2", "3"）
  item_description: string; // 構成要件の説明
  match_score: number; // 0-100（一致度スコア）
  matched_features: string; // 一致した開発製品の具体的な特徴（該当しない場合は"-"）
  rationale: string; // 判定根拠（技術的な比較を詳細に説明）
}
```

**match_score の意味**:

- **100**: ○ 完全一致 - 開発製品が構成要件を完全に充足
- **1-99**: △ 部分一致 - 開発製品が構成要件を部分的に充足
- **0**: ✕ 類似性なし - 開発製品が構成要件を充足しない

---

## 3. 更新計画

### 3.1 System Server の更新

#### 3.1.1 確認項目

System Server は既に新スキーマに対応済みですが、以下の点を確認してください：

**確認ファイル**:

- ✅ `src/services/patentClearance.ts` (Line 92-149): `analysisResults` と `PatentClearanceTaskDetail` の保存処理
- ✅ `src/types/entity/PatentClearanceTask.ts`: 型定義が新スキーマと一致しているか

**確認ポイント**:

1. `analysisResults.items` 配列が正しくパースされているか
2. `comparison_tables[0]` から `comparison_id` が正しく抽出されているか
3. `PatentClearanceTaskDetail` の各フィールドが正しく保存されているか
4. `claimDetails` が JSON 形式で正しく保存されているか

#### 3.1.2 型定義の更新（必要に応じて）

**ファイル**: `system-server/src/types/entity/PatentClearanceTask.ts`

現在の型定義を確認し、必要に応じて以下のフィールドを追加：

```typescript
export interface ClaimDetail {
  claim_item: string;
  claim_number: string; // 追加（確認）
  claim_content: string;
  product_match: string; // ○/△/✕
  match_score: number; // 追加（確認）
  rationale: string;
  claim_item_details?: ClaimItemDetail[]; // 追加（確認）
}

export interface ClaimItemDetail {
  item_number: string;
  item_description: string;
  match_score: number;
  matched_features: string;
  rationale: string;
}
```

#### 3.1.3 バリデーションスキーマの確認

**ファイル**: `system-server/src/validations/message.ts`

`sendMessageWithAgentSchema` の `agentOptions` に特許クリアランス関連のフィールドが定義されているか確認：

```typescript
agentOptions: z.object({
  // ... 他のフィールド ...
  inventionClaims: z.string().optional(),
  targetPatentNumbers: z.array(z.string()).optional(),
  csvFileName: z.string().optional(),
}).optional(),
```

### 3.2 AI Agent Server の更新

#### 3.2.1 確認項目

AI Agent Server は既に新スキーマに対応済みですが、以下の点を確認してください：

**確認ファイル**:

- ✅ `ai-agent-server/services/patent_clearance_service.py` (Line 340-373): MCP Server レスポンス処理
- ✅ `ai-agent-server/scheme/res/patent_clearance_response.py`: `analysis_results` フィールド

**確認ポイント**:

1. MCP Server の `items` 配列が正しく取得されているか
2. `total_patents`, `high_risk_count` が正しく取得されているか
3. `analysis_results` が正しくレスポンスに含まれているか

#### 3.2.2 リクエスト/レスポンススキーマ

**リクエストスキーマ**: 変更なし

**レスポンススキーマ**: 既に対応済み

```python
class PatentClearanceResponse(BaseModel):
    status: str
    message: str
    task_id: str
    thread_id: str
    analysis_results: Optional[Dict[str, Any]] = None  # ← 新スキーマ対応
    total_patents: Optional[int] = None
    high_risk_count: Optional[int] = None
    csv_content: Optional[str] = None  # ← 後方互換性のため維持（オプション）
    error_message: Optional[str] = None
```

### 3.3 Frontend の更新

#### 3.3.1 型定義の更新（優先度：高）

**ファイル**: `frontend/src/types/entity/PatentClearanceTask.ts`

**現在の型定義**:

```typescript
export interface ClaimDetail {
  claim_item: string;
  claim_content: string;
  product_match: string; // ○/x/-
  rationale: string;
}
```

**更新後の型定義**:

```typescript
export interface ClaimDetail {
  claim_item: string;
  claim_number: string; // 追加
  claim_content: string;
  product_match: string; // ○/△/✕（△を追加）
  match_score: number; // 追加
  rationale: string;
  claim_item_details?: ClaimItemDetail[]; // 追加
}

export interface ClaimItemDetail {
  item_number: string;
  item_description: string;
  match_score: number;
  matched_features: string;
  rationale: string;
}
```

**変更点**:

- ✅ `claim_number` フィールドを追加
- ✅ `match_score` フィールドを追加
- ✅ `claim_item_details` 配列フィールドを追加
- ✅ `ClaimItemDetail` インターフェースを新規定義
- ✅ `product_match` のコメントを更新（"△"を追加）

#### 3.3.2 表示コンポーネントの更新（優先度：高）

**ファイル**: `frontend/src/components/pages/patent-clearance-detail/index.tsx`

**更新内容**:

1. **構成要件ごとの詳細評価セクションを追加**

   各請求項の下に、構成要件ごとの詳細評価テーブルを追加：

   ```tsx
   {
     claim.claim_item_details && claim.claim_item_details.length > 0 && (
       <div className="mt-4 ml-8">
         <h4 className="text-sm font-semibold mb-2">構成要件ごとの詳細評価</h4>
         <Table>
           <TableHeader>
             <TableRow>
               <TableHead className="w-24">要件No.</TableHead>
               <TableHead className="w-96">構成要件</TableHead>
               <TableHead className="w-32 text-center">一致度</TableHead>
               <TableHead className="w-64">一致した製品特徴</TableHead>
               <TableHead>判定根拠</TableHead>
             </TableRow>
           </TableHeader>
           <TableBody>
             {claim.claim_item_details.map((detail, idx) => (
               <TableRow key={idx}>
                 <TableCell className="font-mono">
                   {detail.item_number}
                 </TableCell>
                 <TableCell>{detail.item_description}</TableCell>
                 <TableCell className="text-center">
                   <ScoreBadge score={detail.match_score} />
                 </TableCell>
                 <TableCell>{detail.matched_features}</TableCell>
                 <TableCell className="text-sm">{detail.rationale}</TableCell>
               </TableRow>
             ))}
           </TableBody>
         </Table>
       </div>
     );
   }
   ```

2. **ScoreBadge コンポーネントの作成**

   一致度スコアを視覚的に表示するバッジコンポーネント：

   ```tsx
   const ScoreBadge = ({ score }: { score: number }) => {
     const getColor = (score: number) => {
       if (score === 100) return "bg-red-100 text-red-800"; // 完全一致（高リスク）
       if (score >= 50) return "bg-yellow-100 text-yellow-800"; // 部分一致
       return "bg-green-100 text-green-800"; // 類似性なし（低リスク）
     };

     const getLabel = (score: number) => {
       if (score === 100) return "○";
       if (score > 0) return "△";
       return "✕";
     };

     return (
       <Badge className={getColor(score)}>
         {getLabel(score)} {score}点
       </Badge>
     );
   };
   ```

3. **"△"（部分一致）の表示対応**

   `product_match` の表示ロジックを更新：

   ```tsx
   const getProductMatchBadge = (match: string) => {
     switch (match) {
       case "○":
         return <Badge className="bg-red-100 text-red-800">○ 完全一致</Badge>;
       case "△":
         return (
           <Badge className="bg-yellow-100 text-yellow-800">△ 部分一致</Badge>
         );
       case "✕":
         return (
           <Badge className="bg-green-100 text-green-800">✕ 類似性なし</Badge>
         );
       default:
         return <Badge className="bg-gray-100 text-gray-800">{match}</Badge>;
     }
   };
   ```

#### 3.3.3 結果テーブルコンポーネントの更新

**ファイル**: `frontend/src/components/pages/talk-room/parts/patent-clearance-result-table/index.tsx`

**確認ポイント**:

- ✅ `analysisResults.items` 配列を正しくパースしているか
- ✅ `comparison_tables[0].comparison_id` を正しく抽出しているか
- ✅ 詳細ページへのリンクに `comparisonId` を渡しているか

### 3.4 実装タスクの優先順位

#### Phase 1: Frontend 型定義の更新（優先度：最高）

- [ ] `ClaimDetail` インターフェースに新規フィールド追加
- [ ] `ClaimItemDetail` インターフェースを新規定義
- [ ] ビルドエラーがないか確認

**成果物**: 更新された型定義ファイル

#### Phase 2: Frontend UI コンポーネントの更新（優先度：高）

- [ ] 詳細ページに「構成要件ごとの詳細評価」セクションを追加
- [ ] `ScoreBadge` コンポーネントを作成
- [ ] "△"（部分一致）の表示対応
- [ ] 結果テーブルコンポーネントの確認・更新

**成果物**: 更新された UI コンポーネント

#### Phase 3: System Server/AI Agent Server の確認（優先度：中）

- [ ] System Server の型定義を確認
- [ ] System Server のバリデーションスキーマを確認
- [ ] AI Agent Server のレスポンス処理を確認

**成果物**: 確認レポート、必要に応じて修正

#### Phase 4: テスト・ドキュメント（優先度：中）

- [ ] E2E テスト（新しい UI コンポーネントの動作確認）
- [ ] `CLAUDE.md` の更新
- [ ] 本設計書の最終レビュー

**成果物**: テストレポート、更新されたドキュメント

---

## 4. サンプルデータ

### 4.1 MCP Server レスポンス例（JSON 形式）

```json
{
  "items": [
    {
      "patent_number": "JP2021-123456",
      "patent_code": "JP2021123456A",
      "patent_title": "高効率エネルギー変換装置",
      "infringement_score": 85,
      "summary": "請求項の構成要素が高度に一致しており一致可能性が極めて高い...",
      "google_patents_url": "https://patents.google.com/patent/JP2021123456A",
      "comparison_tables": [
        {
          "comparison_id": "01jbh4h25kzqmw7s3rtd9n8tgj",
          "patent_number": "JP2021-123456",
          "patent_title": "高効率エネルギー変換装置",
          "overall_judgment": "侵害",
          "claim_details": [
            {
              "claim_item": "請求項1",
              "claim_number": "1",
              "claim_content": "受光部、蓄電部、出力部を備える装置",
              "product_match": "○",
              "match_score": 85,
              "rationale": "発明製品の受光部、蓄電部、出力部の構成が請求項1の構成要素と完全に一致している。",
              "claim_item_details": [
                {
                  "item_number": "1",
                  "item_description": "受光部を備えること",
                  "match_score": 100,
                  "matched_features": "発明製品の太陽光受光部",
                  "rationale": "発明製品は太陽光を受光する受光部を明記しており完全一致"
                },
                {
                  "item_number": "2",
                  "item_description": "蓄電部を備えること",
                  "match_score": 90,
                  "matched_features": "発明製品の蓄電部（リチウムイオン電池）",
                  "rationale": "蓄電部は一致するが、電池の種類の限定が異なる"
                },
                {
                  "item_number": "3",
                  "item_description": "出力部を備えること",
                  "match_score": 100,
                  "matched_features": "発明製品の電力出力部",
                  "rationale": "出力部の機能が完全に一致"
                }
              ]
            },
            {
              "claim_item": "請求項2",
              "claim_number": "2",
              "claim_content": "請求項1において制御部を備える装置",
              "product_match": "✕",
              "match_score": 0,
              "rationale": "請求項2の制御部に関する記載が発明製品には含まれていない。",
              "claim_item_details": []
            }
          ]
        }
      ],
      "claims": []
    }
  ],
  "total_patents": 5,
  "high_risk_count": 2,
  "meta": {
    "tool": "patent_clearance",
    "generated_at": "2025-11-26T10:00:00.000000+00:00",
    "version": "v1"
  }
}
```

---

## 5. まとめ

### 5.1 主要な変更点（ver3.0）

1. **CSV 形式廃止 → JSON 形式完全移行**

   - データの階層構造が明確化
   - パース処理が簡素化

2. **構成要件ごとの詳細評価（`claim_item_details`）追加**

   - より詳細な一致可能性分析
   - 一致度スコアの可視化

3. **新規フィールド追加**

   - `patent_code`: 特許コード
   - `google_patents_url`: Google Patents URL
   - `comparison_id`: 対比表 ID（UUID）
   - `claim_number`: 請求項番号
   - `match_score`: 一致度スコア

4. **"△"（部分一致）の追加**
   - より細かな一致度の表現

### 5.2 実装の優先順位

1. **Phase 1**: Frontend 型定義の更新（最高優先度）
2. **Phase 2**: Frontend UI コンポーネントの更新（高優先度）
3. **Phase 3**: System Server/AI Agent Server の確認（中優先度）
4. **Phase 4**: テスト・ドキュメント（中優先度）

### 5.3 成功基準

- ✅ `ClaimDetail` と `ClaimItemDetail` の型定義が正しく定義されている
- ✅ 詳細ページに「構成要件ごとの詳細評価」セクションが表示される
- ✅ 一致度スコアがバッジで視覚的に表示される
- ✅ "△"（部分一致）が正しく表示される
- ✅ ビルドエラーがない
- ✅ E2E テストが通る

---

## 6. 参考資料

- **MCP ツール仕様書**: `docs/dev/mcp-server/tools/patent_clearance.md`
- **既存設計書**: `docs/spec-driven-dev/patent/patent-clearance.md`
- **要件書**: `docs/requirements/patent/patent-clearance.md`
