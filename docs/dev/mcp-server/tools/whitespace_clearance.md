# 特許ホワイトスペース / クリアランス分析ツール（whitespace_clearance）

ホワイトスペース探索で確定した仮請求項と比較対象特許を比較し、新規性を評価して対比表を返します。

## 概要

特許ホワイトスペース探索ツール（`whitespace_search`）と連携して使用することを想定した、新規性評価ツールです。
ホワイトスペース探索で類似度を確認しながら調整・確定した仮請求項に対して、新規性評価を実行します。

## 既存のクリアランスツールとの違い

| 項目         | patent_clearance                 | whitespace_clearance                     |
| ------------ | -------------------------------- | ---------------------------------------- |
| 分析内容     | 一致可能性分析                   | 新規性評価                               |
| スコア       | infringement_score（一致可能性） | novelty_score（新規性スコア）            |
| 入力形式     | 請求項テキスト（文字列）         | 仮請求項リスト（配列）                   |
| 想定用途     | 開発製品の一致可能性チェック     | ホワイトスペース探索後の新規性評価       |
| ワークフロー | 単体で使用                       | whitespace_search → whitespace_clearance |

## エンドポイント

- **MCP Tool Name**: `whitespace_clearance`
- **プロトコル**: HTTP, SSE

## パラメータ

| パラメータ            | 型        | 必須 | 説明                                                                               |
| --------------------- | --------- | ---- | ---------------------------------------------------------------------------------- |
| provisional_claims    | list[str] | ○    | 仮請求項リスト（ホワイトスペース探索で確定した請求項内容）                         |
| target_patent_numbers | list[str] | ○    | 比較対象特許番号リスト（例: ["JP2021-123456", "JP2020-987654"]）<br>**最大 20 件** |
| temperature           | float     | ×    | 温度パラメータ（0.0-2.0、デフォルト: 0.1）                                         |

### 制約事項

**`target_patent_numbers`の最大件数**: 20 件

- AI モデルのトークン制限により、1 回のリクエストで処理できる特許は最大 20 件です
- 20 件を超える特許を分析する場合は、フロントエンド側で 20 件ずつに分割して複数回 API を呼び出してください
- 各リクエストの結果をマージすることで、大量の特許を分析できます

**分割処理の例**

```javascript
// whitespace_searchで取得した上位50件を分析
const topPatents = searchResult.patents.slice(0, 50);
const batchSize = 20;
const results = [];

for (let i = 0; i < topPatents.length; i += batchSize) {
  const batch = topPatents.slice(i, i + batchSize);
  const response = await callWhitespaceClearance({
    provisional_claims: claims,
    target_patent_numbers: batch.map((p) => p.patent_number),
  });
  results.push(...response.items);
}

// 新規性スコア降順でソート
results.sort((a, b) => {
  if (b.novelty_score !== a.novelty_score) {
    return b.novelty_score - a.novelty_score;
  }
  return a.patent_number.localeCompare(b.patent_number);
});
```

## レスポンス

**スキーマ（JSON 形式）**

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
      "claims": [...]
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

### データ構造の詳細

#### items

新規性評価項目の配列。（**新規性スコア降順**でソート済み）

- `patent_number` (string): 特許番号（例: "JP2021-123456"）
- `patent_code` (string): 特許コード（例: "JP2021123456A"）
- `patent_title` (string): 特許名
- `novelty_score` (integer): 新規性スコア（0-100）
- `summary` (string): 新規性評価の要約
- `google_patents_url` (string): Google Patents URL
- `comparison_tables` (array): 対比表の配列
- `claims` (array): 請求項詳細の配列

**注**

- `items` は、自動的に新規性スコアの降順（高い順）でソートされます。
- 同じスコアの場合は `patent_code` の昇順でソートされます。
- 最も有望なホワイトスペース領域が先頭に表示されます。

#### 集計データ

- `total_patents` (integer): 分析した特許の総数
- `high_novelty_count` (integer): 高新規性特許の数（スコア 70 以上、ホワイトスペース領域）
- `low_novelty_count` (integer): 低新規性特許の数（スコア 30 未満、競合リスク高）

#### comparison_tables

請求項ごとの詳細な対比情報。

- `comparison_id` (string): 対比表の一意 ID
- `patent_number` (string): 特許番号
- `patent_title` (string): 特許名
- `overall_judgment` (string): 総合判断
- `claim_details` (array): 請求項ごとの詳細

#### claim_details

請求項ごとの新規性対比詳細と構成要件ごとの詳細評価。

- `claim_item` (string): 請求項番号（例: "請求項 1"）
- `claim_number` (string): 番号部分（例: "1"）
- `claim_content` (string): 請求項の内容
- `product_match` (string): 仮請求項との一致判定（○: 完全類似、△: 部分類似、✕: 相違）
- `match_score` (int): 類似度スコア（0-100: 100=完全類似、1-99=部分類似、0=相違）
  - **新規性評価では、低いスコアほど新規性が高い**（0=新規、100=既存と同一）
- `rationale` (string): 新規性判定の根拠（技術的差異点の説明）
- `claim_item_details` (array): 構成要件ごとの詳細評価（下記参照）

#### claim_item_details

各構成要件の詳細評価情報。

- `item_number` (string): 構成要件番号（例: "1", "2", "3"）
- `item_description` (string): 構成要件の説明
- `match_score` (int): 類似度スコア（0-100）
  - **0**: ✕ 相違（新規性あり） - 仮請求項が既存特許の構成要件と完全に異なる
  - **1-99**: △ 部分類似 - 仮請求項が既存特許の構成要件と部分的に類似
  - **100**: ○ 完全類似（新規性なし） - 仮請求項が既存特許の構成要件と完全に同一
- `matched_features` (string): 仮請求項の類似する具体的な特徴（該当しない場合は"-"）
- `rationale` (string): 判定根拠（技術的な比較と差異点を詳細に説明）

#### claims

特許の請求項詳細情報。

- `claim_number` (integer): 請求項番号
- `claim_text` (string): 請求項テキスト
- `claim_type` (string): 請求項タイプ（independent/dependent）
- `dependent_claim_numbers` (array): 従属先請求項番号リスト
- `claim_items` (array): 構成要素リスト
- `summary` (string): 請求項の要約
- `images` (array): 請求項に関連する画像

## 使用例

### リクエスト例

```json
{
  "provisional_claims": [
    "電子機器において、ユーザーの生体情報を取得するセンサーと、",
    "前記センサーから取得した生体情報を解析する処理部と、",
    "解析結果に基づいて通知を行う通知部と、を備える装置。"
  ],
  "target_patent_numbers": ["JP2021-123456", "JP2020-987654", "JP2019-555555"],
  "temperature": 0.1
}
```

### レスポンス例（簡略版）

```json
{
  "items": [
    {
      "patent_number": "JP2020-987654",
      "patent_title": "別の解析装置",
      "novelty_score": 85,
      "summary": "技術的差異点が明確であり、ホワイトスペース領域として有望。",
      "google_patents_url": "https://patents.google.com/patent/JP2020987654",
      "comparison_tables": [...]
    },
    {
      "patent_number": "JP2021-123456",
      "patent_title": "生体情報解析装置",
      "novelty_score": 15,
      "summary": "構成要素が既存特許と完全に一致しており、新規性が低い（競合リスク高）。",
      "google_patents_url": "https://patents.google.com/patent/JP2021123456",
      "comparison_tables": [...]
    }
  ],
  "total_patents": 3,
  "high_novelty_count": 2,
  "low_novelty_count": 1
}
```

**注**

- `items` は `novelty_score` の降順（85 → 15）でソート済みです。
- 同じスコアの場合は、特許番号の昇順にソートされます。

## ワークフロー

### 推奨ワークフロー

1. **ホワイトスペース探索**: `whitespace_search` で類似特許を探索

   ```json
   {
     "provisional_claims": ["初期の仮請求項"],
     "top": 1000,
     "enable_reranking": true
   }
   ```

2. **仮請求項の調整**: 類似度スコアを確認しながら仮請求項を調整・確定

3. **新規性評価**: `whitespace_clearance` で確定した仮請求項の新規性を評価

   ```json
   {
     "provisional_claims": ["確定した仮請求項1", "確定した仮請求項2"],
     "target_patent_numbers": ["JP2021-123456", "JP2020-987654"]
   }
   ```

4. **結果の解釈**:
   - `high_novelty_count`が多い → ホワイトスペース領域として有望
   - `low_novelty_count`が多い → 競合が多く、差別化が必要

## 処理ロジック

### 仮請求項の結合

複数の仮請求項は内部で改行区切りで結合されます。

```python
# 入力
provisional_claims = [
    "電子機器において、センサーと、",
    "処理部と、",
    "通知部と、を備える装置。"
]

# 内部処理
combined_claims = "\n".join(provisional_claims)
# → "電子機器において、センサーと、\n処理部と、\n通知部と、を備える装置。"
```

### 新規性評価

結合された仮請求項は、新規性評価ロジックで処理され、各特許との技術的差異点が分析されます。

**新規性スコアの解釈:**

- **70-100 点**: 高新規性 - 技術的差異が明確で、ホワイトスペース領域として有望
- **30-69 点**: 中程度の新規性 - 部分的な差別化が可能
- **0-29 点**: 低新規性 - 既存特許と類似しており、競合リスクが高い

## アーキテクチャ

### レイヤー構成

| レイヤー           | ファイル                                                                           | 責務                                           |
| ------------------ | ---------------------------------------------------------------------------------- | ---------------------------------------------- |
| **Presentation**   | `whitespace_clearance_request.py`<br>`whitespace_clearance_response.py`            | リクエスト/レスポンスデータ（新規性評価）      |
| **Application**    | `whitespace_clearance_usecase.py`<br>`whitespace_clearance_repository_protocol.py` | ビジネスロジック<br>リポジトリインターフェース |
| **Infrastructure** | `whitespace_clearance_repository.py`<br>`base_clearance_repository.py` (共通)      | データアクセス<br>共通ロジック                 |
| **DI**             | `whitespace_clearance_di.py`                                                       | 依存性注入                                     |
| **Router**         | `patent.py`                                                                        | API エンドポイント                             |

**注**: `patent_clearance`は`clearance_response.py`（一致可能性）を使用し、`whitespace_clearance`は`whitespace_clearance_response.py`（新規性評価）を使用します。

### 継承関係

```
BaseClearanceRepository (共通ロジック)
  ├── ClearanceRepository (implements ClearanceRepositoryProtocol)
  └── WhitespaceClearanceRepository (implements WhitespaceClearanceRepositoryProtocol)
```

## 注意事項

1. **仮請求項の品質**: 新規性評価の精度は仮請求項の品質に依存します
2. **処理時間**: 比較対象特許の数に応じて処理時間が変動します（1 件あたり数秒程度）
3. **新規性スコア**: スコアは AI による参考値であり、法的な新規性判断ではありません
4. **特許性の判断**: 実際の特許性判断には、弁理士や特許弁護士等の専門家による詳細な分析が必要です
5. **技術的差異点**: 新規性評価は技術的差異点に基づいて行われますが、進歩性や産業上の利用可能性は考慮していません

## 関連ツール

- [whitespace_search](./whitespace_search.md) - 特許ホワイトスペース / 探索ツール
- [patent_clearance](./patent_clearance.md) - 特許クリアランス分析ツール（通常版）
