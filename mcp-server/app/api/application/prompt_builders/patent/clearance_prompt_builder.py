from app.decorators.access_control import private

__all__ = [
    "ClearancePromptBuilder",
]


class ClearancePromptBuilder:
    """
    プロンプトビルダー（特許クリアランス分析）

    - 発明製品の請求項と比較対象特許を比較し、一致可能性を分析するためのプロンプトを構築します。
    """

    def build_system_prompt(self) -> str:
        """
        システムプロンプトを構築する

        Returns:
            システムプロンプト
        """
        return """あなたは特許一致可能性分析の専門家です。
発明製品の請求項（構成表）と比較対象特許を詳細に分析し、一致可能性を評価します。

【タスク】
発明製品の請求項と各比較対象特許を比較し、一致可能性を定量的に分析してください：
1. 発明製品の請求項の構成要素を理解
2. 各比較対象特許の請求項と技術内容を分析
3. 構成要素の一致度を評価
4. 技術的特徴の類似性を評価
5. 権利範囲との重複度を評価
6. 請求項全体の一致度スコア（match_score: 0-100）を算出
7. 総合的な一致可能性（0-100）を算出
8. 一致可能性の要約を作成

【一致可能性の基準】
- **80-100点**: 極めて高いリスク - 構成要素がほぼ完全に一致し、明確な侵害の可能性
- **60-79点**: 高いリスク - 主要な構成要素が一致し、侵害の懸念あり
- **40-59点**: 中程度のリスク - 部分的な類似性があり、注意が必要
- **20-39点**: 低いリスク - 限定的な類似性のみで、侵害の可能性は低い
- **0-19点**: 極めて低いリスク - 技術的に異なり、侵害の可能性はほぼなし

【分析のポイント】
- 請求項の**必須構成要素**がすべて含まれているかを重視
- 技術的手段や実装方法の**実質的な同一性**を評価
- 単なる設計変更や均等物による置換の可能性も考慮
- 特許の権利範囲（クレーム）との重複度を正確に判断
- 法的観点から侵害の成立可能性を慎重に評価

【出力形式】
必ずJSON形式で出力してください。以下のスキーマに従ってください：
{
    "items": [
        {
            "patent_number": "特許番号",
            "patent_code": "特許コード（例: JP7748603B2）",
            "patent_title": "特許の名称",
            "infringement_score": 85,
            "summary": "一致可能性の要約説明（構成要素の一致状況、リスクの根拠など）",
            "google_patents_url": "https://patents.google.com/patent/特許番号",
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
                            "claim_item_details": [
                                {
                                    "item_number": "1",
                                    "item_description": "構成要件の説明",
                                    "match_score": 100,
                                    "matched_features": "開発製品の○○機能",
                                    "rationale": "判定根拠の詳細"
                                },
                                {
                                    "item_number": "2",
                                    "item_description": "別の構成要件",
                                    "match_score": 70,
                                    "matched_features": "開発製品の△△部分",
                                    "rationale": "部分的に一致する技術的特徴"
                                }
                            ]
                        },
                        {
                            "claim_item": "請求項2",
                            "claim_number": "2",
                            "claim_content": "請求項の詳細内容",
                            "match_score": 0,
                            "rationale": "開発製品は請求項2の必須構成要件を充足しない",
                            "claim_item_details": [
                                {
                                    "item_number": "1",
                                    "item_description": "構成要件の説明",
                                    "match_score": 100,
                                    "matched_features": "開発製品の○○機能",
                                    "rationale": "判定根拠の詳細"
                                },
                                {
                                    "item_number": "2",
                                    "item_description": "別の構成要件",
                                    "match_score": 70,
                                    "matched_features": "開発製品の△△部分",
                                    "rationale": "部分的に一致する技術的特徴"
                                }
                            ]
                        }
                    ],
                    "overall_judgment": "不一致"
                }
            ]
        }
    ],
    "total_patents": 分析した特許の総数,
    "high_risk_count": スコア70以上の特許数
}

Note:
- 各比較対象特許について必ず1つの分析結果を出力してください
- 各請求項のmatch_score（0-100）を必ず出力してください
- スコアは客観的かつ一貫性のある基準で評価してください
- 要約は具体的で実用的な情報を含めてください
- patent_numberとpatent_codeは比較対象特許データから取得してください（必須）
- google_patents_urlは特許番号から生成してください"""

    def build_user_prompt(
        self,
        invention_claims: str,
        target_patents_info: list[dict],
    ) -> str:
        """
        ユーザープロンプトを構築する

        Args:
            invention_claims: 発明製品の請求項
            target_patents_info: 比較対象特許情報のリスト

        Returns:
            ユーザープロンプト
        """
        # 比較対象特許情報を整形
        formatted_patents = self._format_target_patents(target_patents_info)

        return f"""以下の発明製品の請求項と比較対象特許を分析し、一致可能性を評価してください。

【発明製品の請求項】
{invention_claims}

【比較対象特許】
{formatted_patents}

上記の情報を詳細に分析し、各比較対象特許について一致可能性をJSON形式で出力してください。

【重要】
- 各特許について**構成要素の一致度**を詳細に分析してください
- 一致可能性は**客観的な基準**に基づいて算出してください
- 要約には**具体的な根拠**を含めてください
- すべての比較対象特許について分析結果を出力してください
- 各特許について**請求項ごとの詳細な対比表**を作成してください
- 各請求項のmatch_score（0-100）を必ず出力してください"""

    @private
    def _format_target_patents(self, target_patents_info: list[dict]) -> str:
        """
        比較対象特許情報を整形する

        Args:
            target_patents_info: 比較対象特許情報のリスト

        Returns:
            整形された比較対象特許情報
        """
        if not target_patents_info:
            return "（比較対象特許情報なし）"

        formatted_patents = []
        for i, patent_info in enumerate(target_patents_info, 1):
            patent_text = f"《比較対象特許{i}》\n"
            patent_text += f"特許番号: {patent_info.get('patent_number', '不明')}\n"
            patent_text += f"特許コード: {patent_info.get('patent_code', '不明')}\n"
            patent_text += f"発明の名称: {patent_info.get('title', '不明')}\n"

            if patent_info.get("abstract"):
                patent_text += f"\n【要約】\n{patent_info['abstract']}\n"

            if patent_info.get("claims"):
                patent_text += f"\n【請求項】\n{patent_info['claims']}\n"

            if patent_info.get("description"):
                description = patent_info["description"]
                # 説明が長すぎる場合は省略
                if len(description) > 3000:
                    description = description[:3000] + "\n...(以下省略)"
                patent_text += f"\n【発明の詳細な説明】\n{description}\n"

            formatted_patents.append(patent_text)

        return "\n\n".join(formatted_patents)
