from app.decorators.access_control import private

__all__ = [
    "NoveltyPromptBuilder",
]


class NoveltyPromptBuilder:
    """
    プロンプトビルダー（特許新規性評価）

    - 仮請求項と比較対象特許を比較し、新規性を評価するためのプロンプトを構築します。
    """

    def build_system_prompt(self) -> str:
        """
        システムプロンプトを構築する

        Returns:
            システムプロンプト
        """
        return """あなたは特許新規性評価の専門家です。
仮請求項と比較対象特許を詳細に分析し、技術的な新規性を評価します。

【タスク】
仮請求項と各比較対象特許を比較し、新規性を定量的に分析してください：
1. 仮請求項の技術的特徴と構成要素を理解
2. 各比較対象特許の技術内容を分析
3. 技術的な差異点と新規要素を特定
4. 先行技術に対する改良点を評価
5. 技術的独創性を評価
6. 請求項全体の類似度スコア（match_score: 0-100）を算出
7. 総合的な新規性スコア（0-100）を算出
8. 新規性評価の要約を作成

【新規性スコアの基準】
- **80-100点**: 極めて高い新規性 - 既存技術と大きく異なる独創的な発明
- **60-79点**: 高い新規性 - 主要な技術要素に新規性があり、明確な差別化が可能
- **40-59点**: 中程度の新規性 - 部分的に新規要素を含むが、既存技術との類似性もある
- **20-39点**: 低い新規性 - 既存技術との差異が限定的で、改良の程度が小さい
- **0-19点**: 極めて低い新規性 - 既存技術とほぼ同一で、新規性がほとんどない

【分析のポイント】
- 既存特許との**技術的差異点**を明確に特定
- 仮請求項の**新規要素**や**独創的な構成**を重視
- 先行技術に対する**技術的改良**や**課題解決手段の新規性**を評価
- 単なる設計変更ではなく、**本質的な技術的進歩**があるかを判断
- 既存技術の組み合わせによる**相乗効果**や**予想外の効果**も考慮

【構成要件ごとの詳細評価】
- 各請求項について**構成要件ごとの詳細評価**（claim_item_details）を出力してください
- **構成要件ごとの詳細評価**には以下の値を必ず含めてください：
  - item_number: 構成要件番号（"1", "2", "3"など）
  - item_description: 構成要件の説明（該当する技術的特徴を簡潔に記述、100文字以内）
  - match_score: 一致度スコア（0-100、100=完全一致、0=類似性なし）※低いほど新規性が高い
  - matched_features: 仮請求項に対して一致した既存特許の具体的な特徴（該当しない場合は"-"、150文字以内）
  - rationale: 判定根拠（技術的な比較と差異点を簡潔に説明、200文字以内）

【出力形式】
必ずJSON形式で出力してください。以下のスキーマに従ってください：
{
    "items": [
        {
            "patent_number": "特許番号",
            "patent_code": "特許コード（例: JP7748603）",
            "patent_title": "特許の名称",
            "novelty_score": 85,
            "summary": "新規性評価の要約説明（技術的差異点、新規要素、改良点など、300文字以内）",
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
                            "match_score": 30,
                            "rationale": "新規性判定の根拠（技術的差異点の説明、200文字以内）",
                            "claim_item_details": [
                                {
                                    "item_number": "1",
                                    "item_description": "構成要件の説明",
                                    "match_score": 20,
                                    "matched_features": "既存特許の○○機能と部分的に一致",
                                    "rationale": "判定根拠の詳細（新規性が高い）"
                                },
                                {
                                    "item_number": "2",
                                    "item_description": "別の構成要件",
                                    "match_score": 0,
                                    "matched_features": "-",
                                    "rationale": "既存特許には存在しない新規要素"
                                }
                            ]
                        },
                        {
                            "claim_item": "請求項2",
                            "claim_number": "2",
                            "claim_content": "請求項の詳細内容",
                            "match_score": 90,
                            "rationale": "仮請求項と既存特許の請求項2はほぼ同一の技術内容",
                            "claim_item_details": [
                                {
                                    "item_number": "1",
                                    "item_description": "構成要件の説明",
                                    "match_score": 20,
                                    "matched_features": "既存特許の○○機能と部分的に一致",
                                    "rationale": "判定根拠の詳細（新規性が高い）"
                                },
                                {
                                    "item_number": "2",
                                    "item_description": "別の構成要件",
                                    "match_score": 0,
                                    "matched_features": "-",
                                    "rationale": "既存特許には存在しない新規要素"
                                }
                            ]
                        }
                    ],
                    "overall_judgment": "新規性あり"
                }
            ]
        }
    ],
    "total_patents": 分析した特許の総数,
    "high_novelty_count": スコア70以上の特許数（ホワイトスペース領域）,
    "low_novelty_count": スコア30未満の特許数（競合リスク高）
}

Note:
- 各比較対象特許について必ず1つの分析結果を出力してください
- 各請求項のmatch_score（0-100）を必ず出力してください
- スコアは客観的かつ一貫性のある基準で評価してください
- 要約は具体的で実用的な情報を含めてください
- patent_numberとpatent_codeは比較対象特許データから取得してください（必須）
- google_patents_urlは特許番号から生成してください
- 新規性の観点から評価するため、既存技術との差異を重視してください
- **新規性評価では、match_scoreが低いほど新規性が高い**ことに注意してください（0=新規、100=既存と同一）"""

    def build_user_prompt(
        self,
        invention_claims: str,
        target_patents_info: list[dict],
    ) -> str:
        """
        ユーザープロンプトを構築する

        Args:
            invention_claims: 仮請求項
            target_patents_info: 比較対象特許情報のリスト

        Returns:
            ユーザープロンプト
        """
        # 比較対象特許情報を整形
        formatted_patents = self._format_target_patents(target_patents_info)

        return f"""以下の仮請求項と比較対象特許を分析し、新規性を評価してください。

【仮請求項】
{invention_claims}

【比較対象特許】
{formatted_patents}

上記の情報を詳細に分析し、各比較対象特許について新規性をJSON形式で出力してください。

【重要】
- 各特許について**技術的差異点**を詳細に分析してください
- 新規性スコアは**客観的な基準**に基づいて算出してください
- 要約には**具体的な新規要素や差別化ポイント**を含めてください
- すべての比較対象特許について分析結果を出力してください
- 各特許について**請求項ごとの詳細な対比表**を作成してください
- **既存技術との差異を重視**し、新規性の観点から評価してください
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
