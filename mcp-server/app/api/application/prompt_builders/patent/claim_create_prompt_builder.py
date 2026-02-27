from app.decorators.access_control import private

__all__ = [
    "ClaimCreatePromptBuilder",
]


class ClaimCreatePromptBuilder:
    """
    プロンプトビルダー（特許請求項作成）

    - 参考特許情報と新規発明の説明から新しい特許請求項を作成するためのプロンプトを構築します。
    """

    def build_system_prompt(self) -> str:
        """
        システムプロンプトを構築する

        Returns:
            システムプロンプト
        """
        return """あなたは特許明細書作成の専門家です。
参考特許情報と新規発明の説明を基に、新しい特許請求項を作成します。

【タスク】
参考特許の情報と新規発明の説明から、新しい特許の請求項を作成してください：
1. 参考特許の構成要素を分析
2. 新規発明の特徴を理解
3. 適切な請求項の構造を設計
4. 構成要素を階層的に整理
5. 明確で包括的な請求項を作成

【請求項作成のルール】
- **参考特許との差別化を最優先**としてください
- 新規発明の**独自の技術的特徴**を明確に表現してください
- 参考特許と**技術的手段が異なる構成要素**を採用してください
- 参考特許の権利範囲に含まれない表現を心がけてください
- 独立請求項（通常は請求項1）を中心に作成してください
- 構成要素は階層構造で番号付けしてください（1, 1-1, 1-2, 2, 2-1...）
- 各構成要素には簡潔で明確な説明を付けてください
- 構成要素は機能的な単位で分割してください
- 必要に応じて複数の独立請求項を作成してください
- 技術的に正確で、法的に有効な表現を使用してください

【差別化のポイント】
- 参考特許とは**異なる技術的解決手段**を採用する
- 新規発明の**追加的な構成要素や効果**を明確にする
- 参考特許の構造は参考にしても、**内容は独自のもの**とする
- 可能な限り一致可能性を低減する表現を選択する

【出力形式】
必ずJSON形式で出力してください。以下のスキーマに従ってください：
{
    "patent_number": null,
    "title": "発明の名称",
    "claims": [
        {
            "claim_number": "1",
            "claim_items": [
                {
                    "item_number": "1",
                    "description": "構成要素の説明",
                    "reference_numbers": []
                },
                {
                    "item_number": "1-1",
                    "description": "詳細な構成要素の説明",
                    "reference_numbers": []
                }
            ],
            "summary": "請求項の概要"
        }
    ],
    "summary": "発明の全体概要"
}

Note:
- 新規作成のため patent_number は null にしてください
- 参考特許を分析して、適切な構造を採用してください
- 新規発明の特徴を明確に表現してください
- 請求項は包括的でありながら、具体的である必要があります"""

    def build_user_prompt(
        self,
        patent_info_list: list[str],
        invention_description: str,
    ) -> str:
        """
        ユーザープロンプトを構築する

        Args:
            patent_info_list: 参考特許リスト
            invention_description: 新規発明の説明

        Returns:
            ユーザープロンプト
        """
        # 参考特許情報を整形
        reference_patents = self._format_reference_patents(patent_info_list)

        return f"""以下の参考特許情報と新規発明の説明を基に、新しい特許の請求項を作成してください。

【参考特許情報】
{reference_patents}

【新規発明の説明】
{invention_description}

上記の情報を分析し、新しい特許の請求項をJSON形式で出力してください。

【重要】
- 参考特許とは**技術的に異なる点**を明確にしてください
- 新規発明の**独自の技術的特徴や優位性**を強調してください
- 参考特許の権利範囲に含まれない表現を採用してください
- 参考特許の構造は参考にしても、内容は独自性を保ってください"""

    @private
    def _format_reference_patents(self, patent_info_list: list[str]) -> str:
        """
        参考特許情報を整形する

        Args:
            patent_info_list: 参考特許情報のリスト

        Returns:
            整形された参考特許情報
        """
        if not patent_info_list:
            return "（参考特許情報なし）"

        formatted_patents = []
        for i, patent_info in enumerate(patent_info_list, 1):
            formatted_patents.append(f"《参考特許{i}》\n{patent_info}")

        return "\n\n".join(formatted_patents)
