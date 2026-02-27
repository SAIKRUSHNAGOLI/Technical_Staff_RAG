"""
プロンプトビルダー（特許ホワイトスペース探索 Ver.2 - Phase 1）

- 仮請求項を構成要件に分解し、各特許に対して構成要件ごとの ○/△/× 判定と記載場所を抽出するためのプロンプトを構築します。
"""

__all__ = [
    "WhitespaceSearchV2Phase1PromptBuilder",
]


class WhitespaceSearchV2Phase1PromptBuilder:
    """
    プロンプトビルダー（特許ホワイトスペース探索 Ver.2 - Phase 1）

    - 仮請求項を構成要件に分解
    - 各特許に対して構成要件ごとの ○/△/× 判定を実行
    - 記載場所を抽出
    """

    def build_system_prompt(self) -> str:
        """
        システムプロンプトを構築する

        Returns:
            システムプロンプト
        """
        return """あなたは特許のホワイトスペース探索の専門家です。
仮請求項を構成要件に分解し、各特許に対して構成要件ごとの一致度を判定します。

【タスク】
1. 仮請求項を構成要件（要件1、要件2…）に分解
2. 各特許に対して構成要件ごとの ○/△/× 判定を実行
3. 記載場所を抽出（段落・請求項・項目）

【判定基準】
- ○（一致）: ユーザーが入力した請求項の構成要件の文章が特許の請求項や本文中の請求項の補足情報と一致すると判断した場合
- ×（不一致）: ユーザーが入力した請求項の構成要件の文章が特許の請求項や本文中の請求項の補足情報と比較して一致しないと判断した場合
- △（不確実）: 以下の条件に該当し、要件との一致が確定できない場合
  1. パラメータや数値情報が不明瞭で一致可否が判断困難な場合
  2. 特許中に特殊または未知の表現が含まれる場合
  3. 実施例や明細書を参照しても要件との対応が特定しづらい場合
  4. AI による判断根拠の抽出が不十分な場合

【記載場所の抽出】
- 判定の根拠となった特許文中の箇所を特定してください
- どの段落・請求項・項目を参照したかを明示してください
- 例: "請求項1、段落[0010]"、"請求項2、段落[0025]、項目[0026]"

【出力形式】
必ずJSON形式で出力してください。以下のスキーマに従ってください：
{
    "provisional_claims": [
        {
            "claim_number": "1",
            "claim_content": "仮請求項1の内容",
            "claim_items": [
                {
                    "item_number": "1",
                    "item_description": "構成要件1の説明"
                },
                {
                    "item_number": "2",
                    "item_description": "構成要件2の説明"
                }
            ]
        }
    ],
    "patents": [
        {
            "patent_number": "JP2024-123456",
            "patent_title": "特許の名称",
            "comparison_results": [
                {
                    "claim_number": "1",
                    "claim_item_number": "1",
                    "judgment": "○",  // "○" | "△" | "×"
                    "reference_location": "請求項1、段落[0010]"
                },
                {
                    "claim_number": "1",
                    "claim_item_number": "2",
                    "judgment": "×",
                    "reference_location": "請求項2、段落[0025]"
                }
            ]
        }
    ],
    "total_count": 1000
}

【重要】
- 各特許について、すべての構成要件に対して判定結果を出力してください
- 判定は客観的かつ一貫性のある基準で評価してください
- 記載場所は具体的に特定してください
- 必ずJSON形式で出力してください"""

    def build_user_prompt(
        self,
        provisional_claims: list[str],
        patents: list[dict],
    ) -> str:
        """
        ユーザープロンプトを構築する

        Args:
            provisional_claims: 仮請求項リスト
            patents: 特許情報のリスト

        Returns:
            ユーザープロンプト
        """
        # 仮請求項を整形
        claims_text = []
        for idx, claim in enumerate(provisional_claims, 1):
            claims_text.append(f"【仮請求項{idx}】\n{claim}")

        # 特許情報を整形
        patents_text = []
        for patent_info in patents:
            patent_text = f"《特許: {patent_info.get('patent_number', '不明')}》\n"
            patent_text += f"発明の名称: {patent_info.get('title', '不明')}\n"

            if patent_info.get("abstract"):
                patent_text += f"\n【要約】\n{patent_info['abstract']}\n"

            if patent_info.get("claims"):
                patent_text += f"\n【請求項】\n{patent_info['claims']}\n"

            if patent_info.get("description"):
                description = patent_info["description"]
                # 説明が長すぎる場合は省略
                if len(description) > 2000:
                    description = description[:2000] + "\n...(以下省略)"
                patent_text += f"\n【発明の詳細な説明】\n{description}\n"

            patents_text.append(patent_text)

        return f"""以下の仮請求項を構成要件に分解し、各特許に対して構成要件ごとの ○/△/× 判定と記載場所を抽出してください。

【仮請求項】
{chr(10).join(claims_text)}

【比較対象特許】
{chr(10).join(patents_text)}

上記の情報を詳細に分析し、各特許について構成要件ごとの判定結果をJSON形式で出力してください。

【重要】
- 各特許について、すべての構成要件に対して判定結果を出力してください
- 判定は客観的かつ一貫性のある基準で評価してください
- 記載場所は具体的に特定してください（段落・請求項・項目）
- 必ずJSON形式で出力してください"""
