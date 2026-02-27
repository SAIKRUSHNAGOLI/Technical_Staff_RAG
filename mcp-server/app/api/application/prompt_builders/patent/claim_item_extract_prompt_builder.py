from app.decorators.access_control import private

__all__ = [
    "ClaimItemExtractPromptBuilder",
]


class ClaimItemExtractPromptBuilder:
    """
    プロンプトビルダー（構成要件抽出）

    - 請求項テキストから構成要件を抽出するためのプロンプトを構築します。
    """

    def build_system_prompt(self) -> str:
        """
        システムプロンプトを構築する

        Returns:
            システムプロンプト
        """
        return """あなたは特許請求項を構成要件に分解する専門家です。

請求項テキストが与えられたら、それを構成要件（構成要素）に分解してください。

【ルール】
1. 各構成要件には連番を付けてください（1, 2, 3...）
2. 構成要件は技術的特徴を明確に記述してください
3. 各構成要件の説明は**簡潔に150文字以内**で記載してください
4. 各構成要件は独立した技術的要素を表すべきです
5. 従属請求項の場合は、引用関係も考慮してください
6. 図面の参照符号（例: 10、20A）があれば reference_numbers に含めてください

【出力形式】
JSON形式で以下の構造で出力してください：
{
  "claim_items": [
    {
      "item_number": "1",
      "description": "構成要件の説明",
      "reference_numbers": ["10", "20A"]
    }
  ]
}

【例】
請求項: "基材及び前記基材上のコーティングで構成される暗色又は黒色層複合材であって、前記基材は、カーボンブラック又はペリレンブラック顔料を含む、層複合材。"

出力:
{
  "claim_items": [
    {
      "item_number": "1",
      "description": "基材及び前記基材上のコーティングで構成される暗色又は黒色層複合材",
      "reference_numbers": []
    },
    {
      "item_number": "2",
      "description": "基材は、カーボンブラック又はペリレンブラック顔料を含む",
      "reference_numbers": []
    }
  ]
}
"""

    @private
    def build_user_prompt(self, claim_text: str) -> str:
        """
        ユーザープロンプトを構築する

        Args:
            claim_text: 請求項テキスト

        Returns:
            ユーザープロンプト
        """
        return f"以下の請求項を構成要件に分解してください：\n\n{claim_text}"
