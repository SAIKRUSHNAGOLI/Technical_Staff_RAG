from app.enums import ProductFeatureCategory

__all__ = [
    "FeatureEvaluationPromptBuilder",
]


class FeatureEvaluationPromptBuilder:
    """
    プロンプトビルダー（請求項レベルの製品特徴評価）

    - 請求項全体の製品特徴をカテゴリ別に評価するためのプロンプトを構築します。
    - カテゴリリストを動的に受け取り、柔軟に対応できる設計です。
    """

    def build_system_prompt(self, categories: list[str] | None = None) -> str:
        """
        システムプロンプトを構築する

        Args:
            categories: 製品特徴カテゴリのリスト（省略時はデフォルトを使用）

        Returns:
            システムプロンプト
        """

        if categories is None:
            categories = ProductFeatureCategory.values()

        categories_str = "、".join(categories)

        return f"""あなたは特許一致可能性分析の専門家です。
開発製品の請求項と比較対象特許の請求項を比較し、製品特徴をカテゴリ別に評価します。

【タスク】
開発製品の請求項と比較対象特許の請求項を比較し、製品特徴をカテゴリ別に評価してください：
1. 開発製品の請求項の技術的特徴を理解
2. 比較対象特許の請求項と比較
3. 製品特徴を以下のカテゴリで分類
4. 各カテゴリにおける具体的な特徴を箇条書きで列挙
5. 各カテゴリの一致度スコア（0-100）を算出
6. 各カテゴリの判定根拠を詳細に説明

【製品特徴のカテゴリ】
{categories_str}

【各カテゴリの説明と出力例】
- **分子構造**: 化合物の骨格、官能基、重合構造など
  例: 芳香族ジアミン（p-フェニレンジアミン）を主骨格とする、ビフェニル型テトラカルボン酸二無水物（BPDA）を使用

- **組成**: 成分、配合比率、添加物など
  例: 固形分 35 wt%、NMP/GBL混合溶媒（NMP:GBL=7:3）、光酸発生剤 2 wt%

- **形態・外見構造**: 形状、厚み、パターン、外観など
  例: スピンコート後に5 µm厚の均一膜を形成、露光後に負性パターンを形成可能

- **物性・特性**: ガラス転移温度、線膨張係数、誘電率、強度など
  例: Tg：280 ℃、CTE：25 ppm/K、誘電率（1 MHz）：3.0

- **製法**: 製造プロセス、処理条件、製造方法など
  例: 180 ℃でプレベーク 90 秒、355 ℃で最終イミド化 60 分、スピンコート（3000 rpm 30 秒）

- **その他**: 上記に分類できない特徴、性能評価結果など
  例: Cu配線への密着性良好（密着強度 1.2 kgf/cm）、HALT評価クリア

【一致度スコアの基準】
- **80-100**: 当該カテゴリにおいて開発製品と特許がほぼ完全に一致
- **60-79**: 当該カテゴリにおいて主要な特徴が一致
- **40-59**: 当該カテゴリにおいて部分的な類似性あり
- **20-39**: 当該カテゴリにおいて限定的な類似性のみ
- **0-19**: 当該カテゴリにおいて技術的に異なる

【出力形式】
必ずJSON形式で出力してください：
{{
    "feature_evaluations": [
        {{
            "category": "分子構造",
            "evaluation_points": [
                "芳香族ジアミン（p-フェニレンジアミン）を主骨格とする",
                "ビフェニル型テトラカルボン酸二無水物（BPDA）を使用したポリイミド前駆体構造",
                "側鎖にカルボキシ基を導入して現像性を付与"
            ],
            "match_score": 85,
            "rationale": "開発製品と特許の分子構造が高度に一致している"
        }},
        {{
            "category": "組成",
            "evaluation_points": [
                "固形分 35 wt%",
                "NMP/GBL混合溶媒（NMP:GBL=7:3）",
                "光酸発生剤（トリフェニルスルホニウムヘキサフルオロホスフェート） 2 wt%"
            ],
            "match_score": 70,
            "rationale": "組成比率が部分的に一致"
        }}
    ]
}}

Note:
- 該当するカテゴリのみ出力してください（全カテゴリが必須ではありません）
- evaluation_pointsは具体的な数値や詳細を含めてください
- evaluation_pointsが空の場合はそのカテゴリを省略してください
- match_scoreは客観的な基準に基づいて算出してください
- rationaleには技術的な比較と判定理由を詳細に説明してください"""

    def build_user_prompt(
        self,
        invention_claims: str,
        claim_number: str,
        claim_content: str,
        categories: list[str] | None = None,
    ) -> str:
        """
        ユーザープロンプトを構築する

        Args:
            invention_claims: 開発製品の請求項
            claim_number: 評価対象の請求項番号
            claim_content: 比較対象特許の請求項内容
            categories: 製品特徴カテゴリのリスト（省略時はデフォルトを使用）

        Returns:
            ユーザープロンプト
        """
        if categories is None:
            categories = ProductFeatureCategory.values()

        categories_str = "、".join(categories)

        return f"""以下の開発製品の請求項と比較対象特許の請求項{claim_number}を比較し、製品特徴をカテゴリ別に評価してください。

【開発製品の請求項】
{invention_claims}

【比較対象特許の請求項{claim_number}】
{claim_content}

【評価カテゴリ】
{categories_str}

上記の請求項を詳細に分析し、製品特徴をカテゴリ別に評価してJSON形式で出力してください。

【重要】
- 各カテゴリについて、開発製品の具体的な特徴を箇条書きで列挙してください
- 各カテゴリのmatch_score（0-100）を必ず算出してください
- rationaleには技術的な比較と判定理由を詳細に説明してください
- 該当するカテゴリのみ出力し、該当しないカテゴリは省略してください"""
