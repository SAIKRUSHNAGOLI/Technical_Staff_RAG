# 特許ホワイトスペース探索 AI Agent 機能 設計書（ver2.0）

## 変更履歴

| バージョン | 日付 | 変更内容 |
|-----------|------|---------|
| 2.0 | 2025-12-01 | MCPツールスキーマ変更対応（whitespace_clearanceツールのJSON形式完全移行、構成要件ごとの詳細評価追加） |
| 1.0 | 2025-10-20 | 初版作成 |

---

## 1. 概要

### 1.1 目的

特許出願する際に、発明内容の新規性を確認するためのAI Agent機能を提供します。
AI AgentはMCP Serverの`whitespace_search`と`whitespace_clearance`ツールを利用して、類似特許を探索し、新規性評価を行います。

### 1.2 MCPツールスキーマ変更（ver2.0）

#### 1.2.1 whitespace_search（Phase 1）の変更

**変更なし**: `whitespace_search` ツールのスキーマは変更されていません。

#### 1.2.2 whitespace_clearance（Phase 2）の変更

**主な変更点**:

1. **JSON形式の対比表生成**
   - Phase 2の新規性評価結果が構造化されたJSON形式で返却されます

2. **構成要件ごとの詳細評価（`claim_item_details`）追加**
   - 請求項の各構成要件について、個別にスコアリング
   - 仮請求項との一致した特徴の明示
   - 技術的判定根拠の詳細化

3. **新規フィールド追加**
   - `patent_code`: 特許コード（例: "JP2021123456A"）
   - `google_patents_url`: Google Patents URL（自動生成）
   - `comparison_id`: 対比表の一意なID（UUID）
   - `claim_number`: 請求項番号（文字列）
   - `match_score`: 類似度スコア（0-100）

4. **`product_match` の表記変更**
   - 旧: boolean（true/false）
   - 新: "○" / "△" / "✕"（○=完全類似、△=部分類似、✕=相違）

5. **新規性スコアの解釈**
   - **重要**: `match_score`が**低い**ほど新規性が**高い**
   - 100点 = 完全類似（新規性なし）
   - 0点 = 相違（新規性あり）

### 1.3 主な機能

- **類似特許探索（Phase 1）**: 仮請求項から類似度の高い特許を最大1000件抽出
- **ユーザー承認フロー**: 類似特許リストを確認後、新規性評価の実行を承認
- **新規性評価（Phase 2）**: 仮請求項と既存特許を比較し、新規性スコア（0-100点）を算出
- **対比表JSON生成**: 請求項ごとの技術的差異点を可視化
- **構成要件ごとの詳細評価**: 各構成要件の新規性を個別に評価
- **詳細ページ表示**: 対比表の詳細を別ページで表示

### 1.4 ホワイトスペース探索の背景

- 特許出願をする時に必要な機能であり、発明内容が特許出願として可能かどうかを確認する機能
- つまり、新規性があるかどうかを確認する機能
- `high_novelty_count`が多い → ホワイトスペース領域として有望
- `low_novelty_count`が多い → 競合が多く、差別化が必要

---

## 2. データモデル設計（ver2.0対応）

### 2.1 PatentWhitespaceTask (PostgreSQL)

**変更なし**: データモデルは既に新スキーマに対応済みです。

### 2.2 新規性評価JSON構造（ver2.0）

#### 2.2.1 NoveltyAnalysis 全体構造

```typescript
interface NoveltyAnalysis {
  items: NoveltyAnalysisItem[];
  total_patents: number;
  high_novelty_count: number; // スコア70以上（ホワイトスペース領域）
  low_novelty_count: number;  // スコア30未満（競合リスク高）
  meta: {
    tool: "whitespace_clearance";
    generated_at: string; // ISO 8601形式
    version: "v1";
  };
}
```

#### 2.2.2 NoveltyAnalysisItem

```typescript
interface NoveltyAnalysisItem {
  patent_number: string; // 例: "JP2021-123456"
  patent_code: string; // 例: "JP2021123456A"
  patent_title: string;
  novelty_score: number; // 0-100（新規性スコア、高いほど新規性が高い）
  summary: string; // 新規性評価の要約
  google_patents_url: string; // 例: "https://patents.google.com/patent/JP2021123456A"
  comparison_tables: ComparisonTable[]; // 通常は1要素
  claims: Claim[]; // 請求項詳細情報
}
```

**ソート順**: `novelty_score` 降順（高新規性順）→ 同じスコアの場合は `patent_code` 昇順

#### 2.2.3 ComparisonTable

```typescript
interface ComparisonTable {
  comparison_id: string; // UUID（例: "01jbh4h25kzqmw7s3rtd9n8tgj"）
  patent_number: string;
  patent_title: string;
  overall_judgment: string; // 総合判断（例: "新規性あり"、"新規性なし"）
  claim_details: NoveltyClaimDetail[]; // 請求項ごとの詳細分析
}
```

#### 2.2.4 NoveltyClaimDetail

```typescript
interface NoveltyClaimDetail {
  claim_item: string; // 例: "請求項1"
  claim_number: string; // 例: "1"
  claim_content: string; // 請求項の内容
  product_match: string; // ○ / △ / ✕
  match_score: number; // 0-100（低いほど新規性が高い）
  rationale: string; // 新規性判定の根拠
  claim_item_details: ClaimItemDetail[]; // ← ver2.0で追加（構成要件ごとの詳細評価）
}
```

**product_matchの意味**（新規性評価）:
- **✕**: 相違（`match_score` = 0）- 仮請求項が既存特許の構成要素と完全に異なる（**新規性あり**）
- **△**: 部分類似（`match_score` = 1-99）- 仮請求項が既存特許の構成要素と部分的に類似
- **○**: 完全類似（`match_score` = 100）- 仮請求項が既存特許の構成要素と完全に同一（**新規性なし**）

**match_scoreの解釈**（新規性評価）:
- **0点**: ✕ 相違 → **新規性あり**（最も有望）
- **1-99点**: △ 部分類似 → 中程度の新規性
- **100点**: ○ 完全類似 → **新規性なし**（競合リスク高）

#### 2.2.5 ClaimItemDetail（ver2.0新規追加）

```typescript
interface ClaimItemDetail {
  item_number: string; // 構成要件番号（例: "1", "2", "3"）
  item_description: string; // 構成要件の説明
  match_score: number; // 0-100（類似度スコア、低いほど新規性が高い）
  matched_features: string; // 仮請求項の類似する具体的な特徴（該当しない場合は"-"）
  rationale: string; // 判定根拠（技術的な比較と差異点を詳細に説明）
}
```

**match_scoreの意味**（構成要件レベル）:
- **0点**: ✕ 相違（新規性あり） - 仮請求項が既存特許の構成要件と完全に異なる
- **1-99点**: △ 部分類似 - 仮請求項が既存特許の構成要件と部分的に類似
- **100点**: ○ 完全類似（新規性なし） - 仮請求項が既存特許の構成要件と完全に同一

### 2.3 新規性スコアの解釈

#### 全体スコア（`novelty_score`）

- **70-100点**: 高新規性 - 技術的差異が明確で、ホワイトスペース領域として有望
- **30-69点**: 中程度の新規性 - 部分的な差別化が可能
- **0-29点**: 低新規性 - 既存特許と類似しており、競合リスクが高い

#### 構成要件スコア（`match_score`）

**重要**: `match_score`は**類似度**を表すため、**低いほど新規性が高い**

- **0点**: 相違（新規性あり）
- **1-99点**: 部分類似（部分的な新規性）
- **100点**: 完全類似（新規性なし）

### 2.3 処理時間の見積もり（Phase 2: 新規性評価）

#### 2.3.1 バッチ処理仕様

Phase 2では、Phase 1で取得した類似特許（最大1,000件）を20件ずつのバッチに分割して処理します。

| 項目 | 設定値 | 説明 |
|------|--------|------|
| **バッチサイズ** | 20件 | MCP Serverの制約により、1回のAPIリクエストで処理できる特許数は最大20件 |
| **並列処理数** | 3バッチ | 3つのバッチを同時並行で処理（Azure OpenAI APIレート制限を考慮） |
| **タイムアウト** | 2時間 | AI Agent Server → MCP Serverのタイムアウト設定 |

#### 2.3.2 処理時間の見積もり

| 処理量 | バッチ数 | 処理時間（逐次処理） | 処理時間（3並列） |
|--------|---------|-------------------|-----------------|
| **1,000件** | 50バッチ | 約250分（4時間10分） | **約85分（1時間25分）** |
| **500件** | 25バッチ | 約125分（2時間5分） | **約42分** |
| **100件** | 5バッチ | 約25分 | **約10分** |

**計算根拠**:
- 1バッチあたりの処理時間: 約5分
- 並列処理数: 3バッチ
- 処理時間 = (総バッチ数 ÷ 並列数) × 1バッチの処理時間

#### 2.3.3 ユーザーへの通知

- Phase 2開始時に処理時間の目安を表示（例: "処理には約85分（1時間25分）かかります"）
- バッチ進捗を定期的に通知（例: "バッチ 10/50 を処理完了"）
- keepaliveイベントを3分ごとに送信（タイムアウト防止）

---

## 3. 更新計画

### 3.1 System Server の更新

#### 3.1.1 確認項目

System Serverは既に新スキーマに対応済みですが、以下の点を確認してください：

**確認ファイル**:
- ✅ `src/services/patentWhitespace.ts` (Line 199-352): `noveltyAnalysis` と `PatentWhitespaceTaskDetail` の保存処理
- ✅ `src/types/entity/PatentWhitespaceTask.ts`: 型定義が新スキーマと一致しているか

**確認ポイント**:
1. `noveltyAnalysis.items` 配列が正しくパースされているか
2. `comparison_tables[0]` から `comparison_id` が正しく抽出されているか
3. `PatentWhitespaceTaskDetail` の各フィールドが正しく保存されているか
4. `comparisonTableData` が JSON 形式で正しく保存されているか（全データ保存）

#### 3.1.2 型定義の更新（必要に応じて）

**ファイル**: `system-server/src/types/entity/PatentWhitespaceTask.ts`

現在の型定義を確認し、必要に応じて以下のフィールドを追加：

```typescript
export interface NoveltyClaimDetail {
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

`sendMessageWithAgentSchema` の `agentOptions` に特許ホワイトスペース探索関連のフィールドが定義されているか確認：

```typescript
agentOptions: z.object({
  // ... 他のフィールド ...
  provisionalClaims: z.array(z.string()).optional(),
  phase: z.enum(["PHASE1_SEARCH", "PHASE2_CLEARANCE"]).optional(),
  relatedTaskId: z.string().optional(),
}).optional(),
```

### 3.2 AI Agent Server の更新

#### 3.2.1 確認項目

AI Agent Serverは既に新スキーマに対応済みですが、以下の点を確認してください：

**確認ファイル**:
- ✅ `ai-agent-server/services/patent_whitespace_service.py`: MCP Serverレスポンス処理
- ✅ `ai-agent-server/scheme/res/patent_whitespace_response.py`: レスポンススキーマ

**確認ポイント**:
1. Phase 2（`whitespace_clearance`）のMCP Serverレスポンスが正しく取得されているか
2. `items` 配列から `novelty_score`, `comparison_tables` が正しく取得されているか
3. `total_patents`, `high_novelty_count`, `low_novelty_count` が正しく取得されているか

#### 3.2.2 リクエスト/レスポンススキーマ

**Phase 1 (whitespace_search)**: 変更なし

**Phase 2 (whitespace_clearance)**: 既に対応済み

### 3.3 Frontend の更新

#### 3.3.1 型定義の更新（優先度：高）

**ファイル**: `frontend/src/types/entity/PatentWhitespaceTask.ts`

**現在の型定義**:
```typescript
export interface NoveltyClaimDetail {
  claim_item: string;
  claim_content: string;
  product_match: string; // 新規性評価（○/x/-）
  rationale: string;
}
```

**更新後の型定義**:
```typescript
export interface NoveltyClaimDetail {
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

**ファイル**: `frontend/src/components/pages/patent-whitespace-detail/index.tsx`

**更新内容**:

1. **構成要件ごとの詳細評価セクションを追加**

   各請求項の下に、構成要件ごとの詳細評価テーブルを追加：

   ```tsx
   {claim.claim_item_details && claim.claim_item_details.length > 0 && (
     <div className="mt-4 ml-8">
       <h4 className="text-sm font-semibold mb-2">構成要件ごとの詳細評価</h4>
       <Table>
         <TableHeader>
           <TableRow>
             <TableHead className="w-24">要件No.</TableHead>
             <TableHead className="w-96">構成要件</TableHead>
             <TableHead className="w-32 text-center">類似度</TableHead>
             <TableHead className="w-64">類似する仮請求項特徴</TableHead>
             <TableHead>判定根拠</TableHead>
           </TableRow>
         </TableHeader>
         <TableBody>
           {claim.claim_item_details.map((detail, idx) => (
             <TableRow key={idx}>
               <TableCell className="font-mono">{detail.item_number}</TableCell>
               <TableCell>{detail.item_description}</TableCell>
               <TableCell className="text-center">
                 <NoveltyScoreBadge score={detail.match_score} />
               </TableCell>
               <TableCell>{detail.matched_features}</TableCell>
               <TableCell className="text-sm">{detail.rationale}</TableCell>
             </TableRow>
           ))}
         </TableBody>
       </Table>
     </div>
   )}
   ```

2. **NoveltyScoreBadgeコンポーネントの作成**

   類似度スコアを視覚的に表示するバッジコンポーネント（**低いほど新規性が高い**）：

   ```tsx
   const NoveltyScoreBadge = ({ score }: { score: number }) => {
     const getColor = (score: number) => {
       if (score === 0) return "bg-green-100 text-green-800"; // 相違（新規性あり）
       if (score <= 50) return "bg-yellow-100 text-yellow-800"; // 部分類似
       return "bg-red-100 text-red-800"; // 完全類似（新規性なし）
     };

     const getLabel = (score: number) => {
       if (score === 0) return "✕";
       if (score < 100) return "△";
       return "○";
     };

     return (
       <Badge className={getColor(score)}>
         {getLabel(score)} {score}点
       </Badge>
     );
   };
   ```

3. **"△"（部分類似）の表示対応**

   `product_match` の表示ロジックを更新：

   ```tsx
   const getProductMatchBadge = (match: string) => {
     switch (match) {
       case "✕":
         return <Badge className="bg-green-100 text-green-800">✕ 相違（新規性あり）</Badge>;
       case "△":
         return <Badge className="bg-yellow-100 text-yellow-800">△ 部分類似</Badge>;
       case "○":
         return <Badge className="bg-red-100 text-red-800">○ 完全類似（新規性なし）</Badge>;
       default:
         return <Badge className="bg-gray-100 text-gray-800">{match}</Badge>;
     }
   };
   ```

### 3.4 実装タスクの優先順位

#### Phase 1: Frontend型定義の更新（優先度：最高）

- [ ] `NoveltyClaimDetail` インターフェースに新規フィールド追加
- [ ] `ClaimItemDetail` インターフェースを新規定義
- [ ] ビルドエラーがないか確認

**成果物**: 更新された型定義ファイル

#### Phase 2: Frontend UIコンポーネントの更新（優先度：高）

- [ ] 詳細ページに「構成要件ごとの詳細評価」セクションを追加
- [ ] `NoveltyScoreBadge` コンポーネントを作成
- [ ] "△"（部分類似）の表示対応
- [ ] Phase 2結果テーブルコンポーネントの確認・更新

**成果物**: 更新されたUIコンポーネント

#### Phase 3: System Server/AI Agent Serverの確認（優先度：中）

- [ ] System Serverの型定義を確認
- [ ] System Serverのバリデーションスキーマを確認
- [ ] AI Agent ServerのPhase 2レスポンス処理を確認

**成果物**: 確認レポート、必要に応じて修正

#### Phase 4: テスト・ドキュメント（優先度：中）

- [ ] E2Eテスト（新しいUIコンポーネントの動作確認）
- [ ] `CLAUDE.md` の更新
- [ ] 本設計書の最終レビュー

**成果物**: テストレポート、更新されたドキュメント

---

## 4. サンプルデータ

### 4.1 Phase 2: MCP Serverレスポンス例（JSON形式）

```json
{
  "items": [
    {
      "patent_number": "JP2021-123456",
      "patent_code": "JP2021123456A",
      "patent_title": "高効率エネルギー変換装置",
      "novelty_score": 85,
      "summary": "仮請求項の構成要素に新規性があり、ホワイトスペース領域として有望...",
      "google_patents_url": "https://patents.google.com/patent/JP2021123456A",
      "comparison_tables": [
        {
          "comparison_id": "01jbh4h25kzqmw7s3rtd9n8tgj",
          "patent_number": "JP2021-123456",
          "patent_title": "高効率エネルギー変換装置",
          "overall_judgment": "新規性あり",
          "claim_details": [
            {
              "claim_item": "請求項1",
              "claim_number": "1",
              "claim_content": "受光部、蓄電部、出力部を備える装置",
              "product_match": "△",
              "match_score": 30,
              "rationale": "仮請求項の制御機構は既存特許には記載されておらず、新規性がある。",
              "claim_item_details": [
                {
                  "item_number": "1",
                  "item_description": "受光部を備えること",
                  "match_score": 100,
                  "matched_features": "仮請求項の太陽光受光部",
                  "rationale": "受光部の構成が完全に一致（新規性なし）"
                },
                {
                  "item_number": "2",
                  "item_description": "蓄電部を備えること",
                  "match_score": 0,
                  "matched_features": "-",
                  "rationale": "既存特許には蓄電部の記載がなく相違（新規性あり）"
                }
              ]
            },
            {
              "claim_item": "請求項2",
              "claim_number": "2",
              "claim_content": "請求項1において制御機構を備える",
              "product_match": "✕",
              "match_score": 0,
              "rationale": "請求項2の基本構成は類似しているが、改良点により差別化されている。",
              "claim_item_details": []
            }
          ]
        }
      ],
      "claims": []
    }
  ],
  "total_patents": 5,
  "high_novelty_count": 3,
  "low_novelty_count": 1,
  "meta": {
    "tool": "whitespace_clearance",
    "generated_at": "2025-11-26T10:00:00.000000+00:00",
    "version": "v1"
  }
}
```

---

## 5. まとめ

### 5.1 主要な変更点（ver2.0）

1. **Phase 2（新規性評価）のJSON形式完全移行**
   - データの階層構造が明確化
   - パース処理が簡素化

2. **構成要件ごとの詳細評価（`claim_item_details`）追加**
   - より詳細な新規性分析
   - 類似度スコアの可視化

3. **新規フィールド追加**
   - `patent_code`: 特許コード
   - `google_patents_url`: Google Patents URL
   - `comparison_id`: 対比表ID（UUID）
   - `claim_number`: 請求項番号
   - `match_score`: 類似度スコア（**低いほど新規性が高い**）

4. **"△"（部分類似）の追加**
   - より細かな類似度の表現

5. **新規性スコアの解釈の明確化**
   - 全体スコア（`novelty_score`）: 高いほど新規性が高い
   - 構成要件スコア（`match_score`）: **低いほど新規性が高い**

### 5.2 実装の優先順位

1. **Phase 1**: Frontend型定義の更新（最高優先度）
2. **Phase 2**: Frontend UIコンポーネントの更新（高優先度）
3. **Phase 3**: System Server/AI Agent Serverの確認（中優先度）
4. **Phase 4**: テスト・ドキュメント（中優先度）

### 5.3 成功基準

- ✅ `NoveltyClaimDetail` と `ClaimItemDetail` の型定義が正しく定義されている
- ✅ 詳細ページに「構成要件ごとの詳細評価」セクションが表示される
- ✅ 類似度スコアがバッジで視覚的に表示される（**低いほど新規性が高い**）
- ✅ "△"（部分類似）が正しく表示される
- ✅ ビルドエラーがない
- ✅ E2Eテストが通る

---

## 6. 参考資料

- **MCPツール仕様書**:
  - `docs/dev/mcp-server/tools/whitespace_search.md`（Phase 1）
  - `docs/dev/mcp-server/tools/whitespace_clearance.md`（Phase 2）
- **既存設計書**: `docs/spec-driven-dev/patent/patent-white-space-search.md`
- **要件書**: `docs/requirements/patent/patent-white-space-search.md`
- **特許クリアランス設計書**: `docs/spec-driven-dev/patent/patent-clearance.ver3.md`（参考）
