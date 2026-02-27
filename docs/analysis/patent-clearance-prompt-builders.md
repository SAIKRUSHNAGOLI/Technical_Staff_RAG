# 特許クリアランスで使用されている Prompt Builder

## 概要

特許クリアランス機能では、**4 つの Prompt Builder**を使用して、段階的に詳細な分析を実行します。

## 処理フロー

特許クリアランス分析は以下の 4 フェーズで構成されています：

```
フェーズ1: 基本一致可能性分析（ClearancePromptBuilder）
  ↓
フェーズ2-4: 並列実行
  ├─ フェーズ2: 構成要件ごとの詳細評価（ClaimItemDetailPromptBuilder）
  ├─ フェーズ3: 構成要件レベルの製品特徴評価（ClaimItemFeatureEvaluationPromptBuilder）
  └─ フェーズ4: 請求項レベルの製品特徴評価（FeatureEvaluationPromptBuilder）
```

---

## 1. ClearancePromptBuilder（フェーズ 1）

**ファイル**: `mcp-server/app/api/application/prompt_builders/patent/clearance_prompt_builder.py`

**用途**: メインのクリアランス分析。発明製品の請求項と比較対象特許を比較し、一致可能性を評価します。

**実行タイミング**: 最初の AI 呼び出し（1 回のみ）

**主な機能**:

- 発明製品の請求項の構成要素を理解
- 各比較対象特許の請求項と技術内容を分析
- 構成要素の一致度を評価
- 技術的特徴の類似性を評価
- 権利範囲との重複度を評価
- 請求項全体の一致度スコア（match_score: 0-100）を算出
- 総合的な一致可能性（0-100）を算出

**出力形式**:

```json
{
    "items": [
        {
            "patent_number": "特許番号",
            "patent_code": "特許コード",
            "patent_title": "特許の名称",
            "infringement_score": 85,
            "summary": "一致可能性の要約説明",
            "comparison_tables": [
                {
                    "patent_number": "特許番号",
                    "patent_title": "特許の名称",
                    "claim_details": [
                        {
                            "claim_item": "請求項1",
                            "claim_number": "1",
                            "claim_content": "請求項の詳細内容",
                            "match_score": 85,
                            "rationale": "侵害判定の根拠",
                            "claim_item_details": [...]
                        }
                    ],
                    "overall_judgment": "不一致"
                }
            ]
        }
    ],
    "total_patents": 20,
    "high_risk_count": 5
}
```

**一致可能性の基準**:

- **80-100 点**: 極めて高いリスク - 構成要素がほぼ完全に一致
- **60-79 点**: 高いリスク - 主要な構成要素が一致
- **40-59 点**: 中程度のリスク - 部分的な類似性
- **20-39 点**: 低いリスク - 限定的な類似性
- **0-19 点**: 極めて低いリスク - 技術的に異なる

---

## 2. ClaimItemDetailPromptBuilder（フェーズ 2）

**ファイル**: `mcp-server/app/api/application/prompt_builders/patent/claim_item_detail_prompt_builder.py`

**用途**: 構成要件ごとの詳細評価。請求項を構成要件に分解し、構成要件ごとの一致度を評価します。

**実行タイミング**: フェーズ 1 の後、各請求項の構成要件ごとに並列実行

**主な機能**:

- 各構成要件の技術的意味を理解
- 開発製品の請求項と比較
- 構成要件ごとの一致度スコア（0-100）を算出
- 一致した製品の特徴を特定
- 判定根拠を詳細に説明

**出力形式**:

```json
{
  "claim_item_details": [
    {
      "item_number": "1",
      "item_description": "構成要件の説明",
      "match_score": 100,
      "matched_features": "開発製品の○○機能",
      "rationale": "判定根拠の詳細"
    }
  ]
}
```

**一致度スコアの基準**:

- **100**: ○ 完全一致 - 開発製品が構成要件を完全に充足
- **1-99**: △ 部分一致 - 開発製品が構成要件を部分的に充足
- **0**: ✕ 不一致 - 開発製品が構成要件を充足しない

**評価のポイント**:

- 各構成要件が**必須要件かどうか**を考慮
- **均等論**や**文言侵害**の観点から一致度を評価
- 開発製品の具体的な特徴を`matched_features`に明記

---

## 3. ClaimItemFeatureEvaluationPromptBuilder（フェーズ 3）

**ファイル**: `mcp-server/app/api/application/prompt_builders/patent/claim_item_feature_evaluation_prompt_builder.py`

**用途**: 構成要件レベルの製品特徴評価。各構成要件における開発製品の製品特徴をカテゴリ別に評価します。

**実行タイミング**: フェーズ 1 の後、各請求項の構成要件ごとに並列実行

**主な機能**:

- 各カテゴリの技術的意味を理解
- 構成要件と開発製品の請求項を比較
- 各カテゴリにおける開発製品の具体的な特徴を箇条書きで列挙
- 各カテゴリの一致度スコア（0-100）を算出
- 各カテゴリの判定根拠を詳細に説明

**評価カテゴリ**:

- 分子構造
- 組成
- 形態・外見構造
- 物性・特性
- 製法
- その他

**出力形式**:

```json
{
  "claim_item_details": [
    {
      "item_number": "1",
      "feature_evaluations": [
        {
          "category": "分子構造",
          "evaluation_points": [
            "芳香族ジアミン（p-フェニレンジアミン）を主骨格とする",
            "..."
          ],
          "match_score": 85,
          "rationale": "開発製品の分子構造が構成要件と一致しているため"
        },
        {
          "category": "組成",
          "evaluation_points": ["固形分 35 wt%", "..."],
          "match_score": 70,
          "rationale": "組成比率が部分的に一致しているため"
        }
      ]
    }
  ]
}
```

**一致度スコアの基準**:

- **100**: ○ 完全一致 - 開発製品の当該特徴が構成要件の技術内容を完全に充足
- **1-99**: △ 部分一致 - 開発製品の当該特徴が構成要件の技術内容を部分的に充足
- **0**: ✕ 不一致 - 開発製品の当該特徴が構成要件の技術内容を充足しない

---

## 4. FeatureEvaluationPromptBuilder（フェーズ 4）

**ファイル**: `mcp-server/app/api/application/prompt_builders/patent/feature_evaluation_prompt_builder.py`

**用途**: 請求項レベルの製品特徴評価。請求項全体の製品特徴をカテゴリ別に評価します。

**実行タイミング**: フェーズ 1 の後、各請求項ごとに並列実行

**主な機能**:

- 開発製品の請求項の技術的特徴を理解
- 比較対象特許の請求項と比較
- 製品特徴をカテゴリで分類
- 各カテゴリにおける具体的な特徴を箇条書きで列挙
- 各カテゴリの一致度スコア（0-100）を算出
- 各カテゴリの判定根拠を詳細に説明

**評価カテゴリ**:

- 分子構造
- 組成
- 形態・外見構造
- 物性・特性
- 製法
- その他

**出力形式**:

```json
{
  "feature_evaluations": [
    {
      "category": "分子構造",
      "evaluation_points": [
        "芳香族ジアミン（p-フェニレンジアミン）を主骨格とする",
        "ビフェニル型テトラカルボン酸二無水物（BPDA）を使用したポリイミド前駆体構造",
        "側鎖にカルボキシ基を導入して現像性を付与"
      ],
      "match_score": 85,
      "rationale": "開発製品と特許の分子構造が高度に一致している"
    },
    {
      "category": "組成",
      "evaluation_points": [
        "固形分 35 wt%",
        "NMP/GBL混合溶媒（NMP:GBL=7:3）",
        "光酸発生剤（トリフェニルスルホニウムヘキサフルオロホスフェート） 2 wt%"
      ],
      "match_score": 70,
      "rationale": "組成比率が部分的に一致"
    }
  ]
}
```

**一致度スコアの基準**:

- **80-100**: 当該カテゴリにおいて開発製品と特許がほぼ完全に一致
- **60-79**: 当該カテゴリにおいて主要な特徴が一致
- **40-59**: 当該カテゴリにおいて部分的な類似性あり
- **20-39**: 当該カテゴリにおいて限定的な類似性のみ
- **0-19**: 当該カテゴリにおいて技術的に異なる

---

## 実装の詳細

### 実行順序

```python
# フェーズ1: 基本一致可能性分析
prompt_builder = ClearancePromptBuilder()
system_prompt = prompt_builder.build_system_prompt()
user_prompt = prompt_builder.build_user_prompt(
    invention_claims=invention_claims,
    target_patents_info=target_patents_info,
)
result = await self._service._adapter.generate_json(...)

# フェーズ2-4: 並列実行
await asyncio.gather(
    # フェーズ2: 構成要件ごとの詳細評価
    self._evaluate_claim_item_details(...),
    # フェーズ3: 構成要件レベルの製品特徴評価
    self._evaluate_claim_item_feature_evaluations(...),
    # フェーズ4: 請求項レベルの製品特徴評価
    self._evaluate_feature_evaluations(...),
)
```

### 各フェーズの処理内容

#### フェーズ 1: ClearancePromptBuilder

- **AI 呼び出し回数**: 1 回
- **max_tokens**: 32,000（構成要件ごとの詳細評価を 1 回の AI 呼び出しで生成するため）
- **出力**: 基本的一致可能性分析結果

#### フェーズ 2: ClaimItemDetailPromptBuilder

- **AI 呼び出し回数**: 各請求項の構成要件ごと（並列実行）
- **max_tokens**: 8,000
- **出力**: 構成要件ごとの詳細評価結果

#### フェーズ 3: ClaimItemFeatureEvaluationPromptBuilder

- **AI 呼び出し回数**: 各請求項の構成要件ごと（並列実行）
- **max_tokens**: 8,000
- **出力**: 構成要件レベルの製品特徴評価結果

#### フェーズ 4: FeatureEvaluationPromptBuilder

- **AI 呼び出し回数**: 各請求項ごと（並列実行）
- **max_tokens**: 8,000
- **出力**: 請求項レベルの製品特徴評価結果

---

## まとめ

特許クリアランス機能では、以下の 4 つの Prompt Builder を使用して、段階的かつ詳細な分析を実行します：

1. **ClearancePromptBuilder**: 基本的一致可能性分析（フェーズ 1）
2. **ClaimItemDetailPromptBuilder**: 構成要件ごとの詳細評価（フェーズ 2）
3. **ClaimItemFeatureEvaluationPromptBuilder**: 構成要件レベルの製品特徴評価（フェーズ 3）
4. **FeatureEvaluationPromptBuilder**: 請求項レベルの製品特徴評価（フェーズ 4）

フェーズ 2-4 は並列実行されるため、処理時間を短縮しながら、詳細な分析結果を提供できます。

---

## 参考資料

- **実装ファイル**: `mcp-server/app/api/infra/repositories/mcp/patent/base_clearance_repository.py`
- **Prompt Builder ファイル**:
  - `mcp-server/app/api/application/prompt_builders/patent/clearance_prompt_builder.py`
  - `mcp-server/app/api/application/prompt_builders/patent/claim_item_detail_prompt_builder.py`
  - `mcp-server/app/api/application/prompt_builders/patent/claim_item_feature_evaluation_prompt_builder.py`
  - `mcp-server/app/api/application/prompt_builders/patent/feature_evaluation_prompt_builder.py`
