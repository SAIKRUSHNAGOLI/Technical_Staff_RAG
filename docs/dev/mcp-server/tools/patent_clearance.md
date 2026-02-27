# 特許クリアランス分析ツール（patent_clearance）

発明製品の請求項と比較対象特許を比較し、一致可能性を分析して対比表を返します。

## 概要

開発中の製品や技術が既存特許を侵害していないかを評価するツールです。
発明製品の請求項と比較対象特許を詳細に分析し、一致可能性を定量的に評価します。

### 新規性評価ツールとの違い

| 項目         | patent_clearance                         | whitespace_clearance                     |
| ------------ | ---------------------------------------- | ---------------------------------------- |
| 分析内容     | 一致可能性分析                           | 新規性評価                               |
| スコア       | infringement_score（一致可能性）         | novelty_score（新規性スコア）            |
| 目的         | 開発製品が既存特許を侵害していないか確認 | ホワイトスペース領域を発見               |
| 入力形式     | 請求項テキスト（文字列）                 | 仮請求項リスト（配列）                   |
| 想定用途     | 製品開発・設計時のクリアランスチェック   | 特許出願前の新規性確認                   |
| ワークフロー | 単体で使用                               | whitespace_search → whitespace_clearance |

## エンドポイント

- **MCP Tool Name**: `patent_clearance`
- **プロトコル**: HTTP, SSE

## パラメータ

| パラメータ            | 型        | 必須 | 説明                                                                                       |
| --------------------- | --------- | ---- | ------------------------------------------------------------------------------------------ |
| invention_claims      | str       | ○    | 発明製品の請求項（構成表）および要件（テキスト形式）                                       |
| target_patent_numbers | list[str] | ○    | クリアランス対象特許番号リスト（例: ["JP2021-123456", "JP2020-987654"]）<br>**最大 20 件** |
| temperature           | float     | ×    | 温度パラメータ（0.0-2.0、デフォルト: 0.1）                                                 |

### 制約事項

**`target_patent_numbers`の最大件数**: 20 件

- AI モデルのトークン制限により、1 回のリクエストで処理できる特許は最大 20 件です
- 20 件を超える特許を分析する場合は、フロントエンド側で 20 件ずつに分割して複数回 API を呼び出してください
- 各リクエストの結果をマージすることで、大量の特許を分析できます

**分割処理の例**

```javascript
// 100件の特許を20件ずつ分割して処理
const allPatents = [...]; // 100件の特許番号
const batchSize = 20;
const results = [];

for (let i = 0; i < allPatents.length; i += batchSize) {
  const batch = allPatents.slice(i, i + batchSize);
  const response = await callPatentClearance({
    invention_claims: claims,
    target_patent_numbers: batch
  });
  results.push(...response.items);
}

// スコア降順でソート
results.sort((a, b) => {
  if (b.infringement_score !== a.infringement_score) {
    return b.infringement_score - a.infringement_score;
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
      "claims": [...]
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

### データ構造の詳細

#### items

各特許の分析結果を含む配列。（**一致可能性降順**でソート済み）

- **patent_number** (string): 特許番号（例: "JP2021-123456"）
- **patent_code** (string): 特許コード（例: "JP2021123456A"）
- **patent_title** (string): 特許タイトル
- **infringement_score** (int): 一致可能性（0-100）
- **summary** (string): 一致可能性の要約
- **google_patents_url** (string): Google Patents の URL
- **comparison_tables** (array): 対比表の配列（通常は 1 要素）
- **claims** (array): 請求項詳細情報の配列

**注**

- `items` は、一致可能性の降順（高リスク順）に自動ソートされます。
- 同じスコアの場合は `patent_code` の昇順でソートされます。

#### comparison_tables

請求項ごとの詳細な対比情報。

- **comparison_id** (string): 対比表の一意な ID（UUID）
- **patent_number** (string): 特許番号
- **patent_title** (string): 特許タイトル
- **overall_judgment** (string): 総合判定
- **claim_details** (array): 請求項別の詳細分析

#### claim_details

各請求項の製品マッチ状況と構成要件ごとの詳細評価。

- **claim_item** (string): 請求項番号（例: "請求項 1"）
- **claim_number** (string): 番号部分（例: "1"）
- **claim_content** (string): 請求項の内容
- **product_match** (string): 製品との一致判定（○: 完全一致、△: 部分一致、✕: 類似性なし）
- **match_score** (int): 一致度スコア（0-100: 100=完全一致、1-99=部分一致、0=類似性なし）
- **rationale** (string): 判断の根拠
- **claim_item_details** (array): 構成要件ごとの詳細評価（下記参照）

#### claim_item_details

各構成要件の詳細評価情報。

- **item_number** (string): 構成要件番号（例: "1", "2", "3"）
- **item_description** (string): 構成要件の説明
- **match_score** (int): 一致度スコア（0-100）
  - **100**: ○ 完全一致 - 開発製品が構成要件を完全に充足
  - **1-99**: △ 部分一致 - 開発製品が構成要件を部分的に充足
  - **0**: ✕ 類似性なし - 開発製品が構成要件を充足しない
- **matched_features** (string): 一致した開発製品の具体的な特徴（該当しない場合は"-"）
- **rationale** (string): 判定根拠（技術的な比較を詳細に説明）

### 一致可能性の基準

- **80-100 点**: 極めて高いリスク - 構成要素がほぼ完全に一致し、明確な侵害の可能性
- **60-79 点**: 高いリスク - 主要な構成要素が一致し、侵害の懸念あり
- **40-59 点**: 中程度のリスク - 部分的な類似性があり、注意が必要
- **20-39 点**: 低いリスク - 限定的な類似性のみで、侵害の可能性は低い
- **0-19 点**: 極めて低いリスク - 技術的に異なり、侵害の可能性はほぼなし

## 使用例

### MCP プロトコル（HTTP）

```http
POST /mcp-http HTTP/1.1
Host: localhost:8030
Content-Type: application/json

{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/call",
  "params": {
    "name": "patent_clearance",
    "arguments": {
      "invention_claims": "【請求項1】\n太陽光を受光する受光部と、\n前記受光部で発生した電気エネルギーを蓄積する蓄電部と、\n前記蓄電部から電力を出力する出力部と、\nを備えることを特徴とするエネルギー変換装置。",
      "target_patent_numbers": ["JP2021-123456", "JP2020-987654", "JP2019-555555"]
    }
  }
}
```

### Claude Desktop 設定

ローカル環境の場合：

```json
{
  "mcpServers": {
    "patent-analysis": {
      "command": "docker",
      "args": ["compose", "exec", "app", "python", "-m", "mcp"],
      "transport": {
        "type": "http",
        "url": "http://localhost:8030/mcp-http"
      }
    }
  }
}
```

リモートサーバーの場合：

```json
{
  "mcpServers": {
    "patent-analysis": {
      "transport": {
        "type": "http",
        "url": "https://your-server.example.com/mcp-http"
      }
    }
  }
}
```

### Python（JSONRPC）

```python
import httpx

async with httpx.AsyncClient() as client:
    response = await client.post(
        "http://localhost:8030/mcp-http",
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {
                "name": "patent_clearance",
                "arguments": {
                    "invention_claims": """【請求項1】
太陽光を受光する受光部と、
前記受光部で発生した電気エネルギーを蓄積する蓄電部と、
前記蓄電部から電力を出力する出力部と、
を備えることを特徴とするエネルギー変換装置。""",
                    "target_patent_numbers": [
                        "JP2021-123456",
                        "JP2020-987654",
                        "JP2019-555555"
                    ],
                },
            },
        },
        timeout=300.0,
    )

    result = response.json()["result"]

    # JSON データを解析
    items = result.get("items", [])
    for item in items:
        print(f"特許番号: {item['patent_number']} ({item['patent_code']})")
        print(f"  一致可能性: {item['infringement_score']}")
        print(f"  要約: {item['summary']}")
        print(f"  URL: {item.get('google_patents_url', 'N/A')}")

        # 対比表の詳細
        for comparison_table in item.get("comparison_tables", []):
            print(f"  特許名: {comparison_table['patent_title']}")
            print(f"  総合判定: {comparison_table['overall_judgment']}")
            print(f"  請求項分析:")
            for claim in comparison_table.get("claim_details", []):
                match_symbol = claim["product_match"]  # ○/△/✕
                match_score = claim["match_score"]
                print(f"    - {claim['claim_item']}: [{match_symbol}] (スコア: {match_score})")
                print(f"      根拠: {claim['rationale']}")

                # 構成要件ごとの詳細評価
                for detail in claim.get("claim_item_details", [])[:3]:  # 最初の3件のみ
                    print(f"        構成要件{detail['item_number']}: [{detail['match_score']}] {detail['item_description'][:40]}")
        print()

    print(f"分析特許数: {result['total_patents']}")
    print(f"高一致性特許数: {result['high_risk_count']}")
```

## 制限事項

- **タイムアウト**: 5 分推奨（対象特許数により変動）
- **対象特許数**: 推奨は 10 件以内（多数の場合は処理時間が長くなる）
- **対応言語**: 日本語、英語

## 技術仕様

- **分析エンジン**: Azure OpenAI GPT-4o
- **分析項目**:
  - 構成要素の一致度
  - 技術的特徴の類似性
  - 権利範囲との重複度
- **スコアリング**: 0-100 のパーセント値で定量評価
- **比較対象特許取得**: DB から取得（現在はモック実装）
- **Google Patents URL**: 特許番号から自動生成（形式: https://patents.google.com/patent/{特許番号}）

## パフォーマンス推奨事項

### 比較対象特許件数

- **最適件数**: 5 件以下（応答時間 < 30 秒）
- **推奨件数**: 10-15 件（応答時間 < 1 分）
- **大量処理**: 20 件以上の場合は処理時間が長くなる可能性があります

※ 件数制限はありませんが、ユーザーの要件（待機時間の許容度）に応じて調整してください

### キャッシュ戦略

- **Redis キャッシュ**: 特許データは Redis にキャッシュされます（TTL: 7 日間）
- **2 回目以降の取得**: キャッシュヒット時は高速に取得できます
- **初回取得**: モックデータ/DB 取得後、自動的にキャッシュに保存されます

## 注意事項

- 本ツールの分析結果は参考情報であり、法的判断を保証するものではありません
- 実際の侵害判定には、弁理士や特許弁護士等の専門家による詳細な分析が必要です
- 一致可能性は AI による自動評価であり、個別の状況により結果が異なる可能性があります
- 比較対象特許の取得は現在モック実装です（将来的に PostgreSQL 連携予定）
- Redis が利用できない環境でも、モックデータのみで動作します

## 関連ツール

- [whitespace_clearance](./whitespace_clearance.md) - 特許ホワイトスペース / クリアランス分析ツール（新規性評価）
- [whitespace_search](./whitespace_search.md) - 特許ホワイトスペース / 探索ツール
