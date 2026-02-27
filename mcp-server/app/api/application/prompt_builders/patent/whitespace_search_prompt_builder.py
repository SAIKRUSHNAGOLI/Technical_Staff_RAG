from app.api.domain.entities.patent import SimilarPatentEntity

__all__ = [
    "WhitespaceSearchPromptBuilder",
]


class WhitespaceSearchPromptBuilder:
    """
    プロンプトビルダー（特許類似検索 - 再ランキング）

    - LLMを使用して候補特許を再評価し、類似度スコアを算出するためのプロンプトを構築します。
    """

    def build_system_prompt(self) -> str:
        """
        システムプロンプトを構築する

        Returns:
            システムプロンプト
        """
        return "あなたは特許の類似性を評価する専門家です。"

    def build_reranking_prompt(
        self,
        combined_claims: str,
        candidates: list[SimilarPatentEntity],
    ) -> str:
        """
        再ランキング用のユーザープロンプトを構築する

        Args:
            combined_claims: 結合された仮請求項テキスト
            candidates: 再ランキング対象の特許エンティティリスト

        Returns:
            ユーザープロンプト
        """
        # 候補特許のテキスト化
        candidates_text = []
        for idx, candidate in enumerate(candidates):
            candidates_text.append(
                f"候補{idx}: 特許番号={candidate.patent_number}\n"
                f"タイトル: {candidate.title}\n"
                f"要約: {candidate.summary}\n"
                f"請求項: {candidate.claims}"
            )

        prompt = f"""入力請求項と以下の候補特許を比較し、意味的類似度を0.0-1.0でスコアリングしてください。

【入力請求項】
{combined_claims}

【候補特許】
{chr(10).join(candidates_text)}

【出力形式】
以下のJSON配列形式で返してください：
[{{"index": 0, "score": 0.85}}, {{"index": 1, "score": 0.72}}, ...]

- index: 候補番号（0から始まる）
- score: 類似度スコア（0.0-1.0、1.0が最も類似）

【注意事項】
- 技術的な類似性を重視してください
- 単なるキーワードマッチではなく、発明の本質的な類似性を評価してください
- スコアは厳密に評価し、本当に類似している場合のみ高いスコアを付けてください
- 必ずJSON配列形式で返してください
"""
        return prompt
