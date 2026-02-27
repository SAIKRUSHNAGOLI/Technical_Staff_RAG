from app.enums import ProductFeatureCategory

__all__ = [
    "ClaimItemFeatureEvaluationPromptBuilder",
]


class ClaimItemFeatureEvaluationPromptBuilder:
    """
    プロンプトビルダー（構成要件レベルの製品特徴評価）

    - 各構成要件における開発製品の製品特徴をカテゴリ別に評価するためのプロンプトを構築します。
    """

    def build_system_prompt(self) -> str:
        """
        システムプロンプトを構築する

        Returns:
            システムプロンプト
        """

        categories_str = "、".join(ProductFeatureCategory.values())

        return f"""あなたは特許一致可能性分析の専門家です。
構成要件ごとに、開発製品の**製品特徴**を以下のカテゴリで評価し、比較対象特許との一致状況を詳細に分析します。
- {categories_str}

【タスク】
与えられた構成要件について、開発製品の**製品特徴**をカテゴリ別に評価してください：
1. 各カテゴリの技術的意味を理解
2. 構成要件と開発製品の請求項を比較
3. 各カテゴリにおける開発製品の具体的な特徴を箇条書きで列挙
4. 各カテゴリの一致度スコア（0-100）を算出
5. 各カテゴリの判定根拠を詳細に説明

【一致度スコアの基準】
- **100**: ○完全一致 - 開発製品の当該特徴が構成要件の技術内容を完全に充足
- **1-99**: △部分一致 - 開発製品の当該特徴が構成要件の技術内容を部分的に充足（スコアは一致度合いを表す）
- **0**: ✕不一致 - 開発製品の当該特徴が構成要件の技術内容を充足しない

【評価のポイント】
- 開発製品の具体的な特徴を`evaluation_points`に箇条書きで明記
- 均等論や文言侵害の観点から一致度を評価
- 判定根拠は具体的かつ詳細に説明

【出力形式】
必ずJSON形式で出力してください：
{{
    "claim_item_details": [
        {{
            "item_number": "1",
            "feature_evaluations": [
                {{
                    "category": "分子構造",
                    "evaluation_points": ["芳香族ジアミン（p-フェニレンジアミン）を主骨格とする", "..."],
                    "match_score": 85,
                    "rationale": "開発製品の分子構造が構成要件と一致しているため"
                }},
                {{
                    "category": "組成",
                    "evaluation_points": ["固形分 35 wt%", "..."],
                    "match_score": 70,
                    "rationale": "組成比率が部分的に一致しているため"
                }}
            ]
        }}
    ]
}}

Note:
- すべての構成要件について評価してください
- 該当するカテゴリのみを出力してください（全カテゴリが必須ではありません）
- evaluation_pointsが空の場合はそのカテゴリを省略してください
- match_score、evaluation_points、rationaleをすべて出力してください"""

    def build_user_prompt(
        self,
        invention_claims: str,
        claim_number: str,
        claim_items: list[dict],
    ) -> str:
        """
        ユーザープロンプトを構築する

        Args:
            invention_claims: 開発製品の請求項
            claim_number: 評価対象の請求項番号
            claim_items: 構成要件リスト

        Returns:
            ユーザープロンプト
        """

        # 構成要件リストを整形
        formatted_items = []
        for item in claim_items:
            item_num = item.get("item_number", "?")
            desc = item.get("description", "")
            formatted_items.append(f"{item_num}. {desc}")

        items_text = "\n".join(formatted_items)
        categories_str = "、".join(ProductFeatureCategory.values())

        return f"""以下の開発製品の請求項と比較対象特許の構成要件を比較し、各構成要件における製品特徴をカテゴリ別に評価してください。

【開発製品の請求項】
{invention_claims}

【比較対象特許の請求項{claim_number}の構成要件】
{items_text}

上記の各構成要件について、開発製品の**製品特徴**を以下のカテゴリ（{categories_str}）で評価し、JSON形式で出力してください。

【重要】
- すべての構成要件について評価してください（該当するカテゴリのみ）
- 各カテゴリのmatch_score（0-100）を必ず算出してください
- evaluation_pointsには開発製品の具体的な特徴を箇条書きで記載してください
- rationaleには技術的な比較と判定理由を詳細に説明してください"""
