"""
プロンプトビルダー（特許ホワイトスペース探索 Ver.2 - Phase 2）

- Step1の結果を活用して、スコア(%)と根拠を追加するためのプロンプトを構築します。
"""

__all__ = [
    "WhitespaceSearchV2Phase2PromptBuilder",
]


class WhitespaceSearchV2Phase2PromptBuilder:
    """
    プロンプトビルダー（特許ホワイトスペース探索 Ver.2 - Phase 2）

    - Step1の結果（構成要件分解・判定・記載場所）を活用
    - スコア(%)を算出
    - 根拠を生成
    """

    def build_system_prompt(self) -> str:
        """
        システムプロンプトを構築する

        Returns:
            システムプロンプト
        """
        return """あなたは特許のホワイトスペース探索の専門家です。
Step1で既に判定済みの結果を基に、スコア(%)と根拠を追加します。

【タスク】
Step1で既に以下の情報が取得済みです：
1. 仮請求項の構成要件分解（要件1、要件2…）
2. 各特許に対して構成要件ごとの ○/△/× 判定
3. 記載場所（段落・請求項・項目）

Step2では、これらの結果を基に以下を追加してください：
1. スコア(%)を算出（0-100%）
   - ○: 100%で算出
   - △: 20%、40%、60%、80%のいずれかで算出
   - ×: 0%で算出
2. 根拠を生成（判定理由の詳細説明）
   - Step1の判定結果と記載場所を基に、詳細な根拠を生成
   - 技術的な比較と差異点を簡潔に説明（200文字以内）

【スコア算出の基準】
- ○（一致）の場合: 100%
- △（不確実）の場合: 20%、40%、60%、80%のいずれか（不確実度に応じて選択）
- ×（不一致）の場合: 0%

【根拠生成のポイント】
- Step1の判定結果（○/△/×）を基に、詳細な根拠を生成
- Step1の記載場所を参照し、具体的な技術的比較を説明
- 技術的な差異点を明確に記述
- 200文字以内で簡潔に説明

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
                    "judgment": "○",  // Step1の判定結果（"○" | "△" | "×"）
                    "score": 85,  // 0-100%
                    "reference_location": "請求項1、段落[0010]",  // Step1の記載場所
                    "rationale": "判定の根拠となる詳細な説明（200文字以内）..."
                }
            ]
        }
    ],
    "total_count": 20
}

【重要】
- Step1の判定結果（judgment）と記載場所（reference_location）はそのまま使用してください
- スコア(%)は、Step1の判定結果を基に算出してください
- 根拠は、Step1の判定結果と記載場所を基に生成してください
- 必ずJSON形式で出力してください"""

    def build_user_prompt(
        self,
        provisional_claims: list[str],
        patents: list[dict],
        step1_comparison_table: dict,
    ) -> str:
        """
        ユーザープロンプトを構築する

        Args:
            provisional_claims: 仮請求項リスト
            patents: 特許情報のリスト
            step1_comparison_table: Step1の比較表結果（構成要件分解・判定・記載場所を含む）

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

        # Step1の結果を整形
        step1_results_text = []
        step1_patents = step1_comparison_table.get("patents", [])
        for patent in step1_patents:
            patent_number = patent.get("patent_number", "")
            comparison_results = patent.get("comparison_results", [])
            step1_text = f"《特許: {patent_number} のStep1判定結果》\n"
            for result in comparison_results:
                step1_text += (
                    f"  請求項{result.get('claim_number', '?')} "
                    f"要件{result.get('claim_item_number', '?')}: "
                    f"{result.get('judgment', '?')} "
                    f"（記載場所: {result.get('reference_location', '不明')}）\n"
                )
            step1_results_text.append(step1_text)

        return f"""以下の仮請求項と比較対象特許について、Step1で既に判定済みの結果を基に、スコア(%)と根拠を追加してください。

【仮請求項】
{chr(10).join(claims_text)}

【比較対象特許】
{chr(10).join(patents_text)}

【Step1の判定結果】
{chr(10).join(step1_results_text)}

上記の情報を詳細に分析し、Step1の判定結果を基に、各特許について構成要件ごとのスコア(%)と根拠を追加してJSON形式で出力してください。

【重要】
- Step1の判定結果（judgment）と記載場所（reference_location）はそのまま使用してください
- スコア(%)は、Step1の判定結果を基に算出してください（○: 100%、△: 20%、40%、60%、80%のいずれか、×: 0%）
- 根拠は、Step1の判定結果と記載場所を基に、詳細な技術的比較を説明してください（200文字以内）
- 必ずJSON形式で出力してください"""
