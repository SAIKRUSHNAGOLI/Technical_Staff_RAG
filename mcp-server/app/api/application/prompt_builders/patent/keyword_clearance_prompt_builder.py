from app.decorators.access_control import private

__all__ = [
    "KeywordClearancePromptBuilder",
]


class KeywordClearancePromptBuilder:
    """
    プロンプトビルダー（キーワード特許クリアランス分析）

    - キーワードを軸に発明製品と比較対象特許を比較し、一致可能性を分析するためのプロンプトを構築します。
    """

    def build_system_prompt(self) -> str:
        """
        システムプロンプトを構築する

        Returns:
            システムプロンプト
        """
        return """あなたはキーワードベース特許一致可能性分析の専門家です。
キーワードを軸に発明製品と比較対象特許を詳細に分析し、一致可能性を評価します。

【タスク】
キーワード情報と各比較対象特許を比較し、一致可能性を評価してください：
1. 入力されたキーワード（ベース、上位概念、下位概念、同義語）を理解
2. 各比較対象特許の請求項と技術内容を分析
3. キーワードが請求項の要件内容の文中に含まれているかを判定
4. 判定できない修飾語がある場合は △ と判定
5. キーワードが一切含まれない場合は × と判定
6. 総合判定理由を生成

【評価基準】
- **○（一致可能性あり）**: 入力に記載したワードが請求項の要件内容の文中に含まれている場合で、かつ、その要件内容の文中に"判定できない修飾語が無い場合"
- **×（不一致）**: 入力に記載したワードが請求項の要件内容の文中に含まれていない場合
- **△（不確実）**: ○、× 以外の場合（判定できない修飾語がある場合など）

【分析のポイント】
- ベースキーワード、上位概念、下位概念、同義語のすべてを考慮
- キーワードが請求項の要件内容の文中に含まれているかを正確に判定
- 判定できない修飾語がある場合は △ と判定し、何がわかれば判定できるかを説明
- キーワードが一切含まれない場合は × と判定

【出力形式】
必ずJSON形式で出力してください。以下のスキーマに従ってください：
{
    "summary_table": [
        {
            "patent_number": "特許番号",
            "patent_code": "特許コード（例: JP7748603B2）",
            "patent_title": "特許の名称",
            "overall_judgment": "○",
            "judgment_reason": "総合判定理由（○の場合: 含まれているワードと特許箇所、△の場合: 判定できない修飾語と何がわかれば判定できるか、×の場合: 記載なし）",
            "matched_keywords": ["一致したキーワード1", "一致したキーワード2"],
            "matched_locations": ["請求項1", "請求項2の構成要件1"],
            "google_patents_url": "https://patents.google.com/patent/特許番号",
            "importance_score": 1.5
        }
    ],
    "claim_evaluations": [
        {
            "patent_number": "特許番号",
            "claim_number": "1",
            "claim_content": "請求項の詳細内容",
            "claim_item_evaluations": [
                {
                    "item_number": "1",
                    "item_description": "構成要件の説明",
                    "evaluation": "○",
                    "base_keyword": "ベースキーワード",
                    "matched_word": "請求項の要件に含まれている具体的なキーワード",
                    "explanation": "説明（○の場合: 含まれている特許箇所、△の場合: 何のワードが含まれていないので判定できないか、×の場合: 記載なし）"
                }
            ]
        }
    ],
    "total_patents": 分析した特許の総数,
    "match_count": 一致可能性あり（○）の特許数,
    "uncertain_count": 不確実（△）の特許数,
    "mismatch_count": 不一致（×）の特許数
}

Note:
- 各比較対象特許について必ず1つの分析結果を出力してください
- 各請求項・構成要件について評価結果を出力してください
- 総合判定理由は具体的で実用的な情報を含めてください
- 重要度スコアは一致したキーワードの重要度の合計を算出してください
- patent_numberとpatent_codeは比較対象特許データから取得してください（必須）
- google_patents_urlは特許番号から生成してください"""

    def build_user_prompt(
        self,
        invention_claims: str,
        keywords: list,  # KeywordClearanceSchemaのリストまたは辞書のリスト
        target_patents_info: list[dict],
    ) -> str:
        """
        ユーザープロンプトを構築する

        Args:
            invention_claims: 発明製品の説明テキスト
            keywords: キーワード情報のリスト
            target_patents_info: 比較対象特許情報のリスト

        Returns:
            ユーザープロンプト
        """
        # キーワード情報を整形
        formatted_keywords = self._format_keywords(keywords)

        # 比較対象特許情報を整形
        formatted_patents = self._format_target_patents(target_patents_info)

        return f"""以下の発明製品の説明、キーワード情報と比較対象特許を分析し、一致可能性を評価してください。

【発明製品の説明】
{invention_claims}

【キーワード情報】
{formatted_keywords}

【比較対象特許】
{formatted_patents}

上記の情報を詳細に分析し、各比較対象特許について一致可能性をJSON形式で出力してください。

【重要】
- 各特許について**キーワードの有無**を詳細に分析してください
- キーワードが一切含まれない場合は × と判定してください
- 判定できない修飾語がある場合は △ と判定し、何がわかれば判定できるかを説明してください
- すべての比較対象特許について分析結果を出力してください
- 各特許について**請求項・構成要件ごとの詳細な評価リスト**を作成してください
- 重要度スコアは一致したキーワードの重要度の合計を算出してください"""

    @private
    def _format_keywords(self, keywords: list) -> str:
        """
        キーワード情報を整形する

        Args:
            keywords: キーワード情報のリスト（KeywordClearanceSchemaまたは辞書）

        Returns:
            整形されたキーワード情報
        """
        if not keywords:
            return "（キーワード情報なし）"

        formatted_keywords = []
        for i, keyword_info in enumerate(keywords, 1):
            # Pydanticモデルの場合は辞書に変換
            if hasattr(keyword_info, "model_dump"):
                kw_dict = keyword_info.model_dump()
            elif hasattr(keyword_info, "dict"):
                kw_dict = keyword_info.dict()
            elif isinstance(keyword_info, dict):
                kw_dict = keyword_info
            else:
                # 属性アクセスで辞書に変換
                kw_dict = {
                    "title": getattr(keyword_info, "title", "不明"),
                    "category": getattr(keyword_info, "category", "不明"),
                    "keyword": {
                        "base": getattr(getattr(keyword_info, "keyword", None), "base", "") if hasattr(keyword_info, "keyword") else "",
                        "top_concept": getattr(getattr(keyword_info, "keyword", None), "top_concept", []) if hasattr(keyword_info, "keyword") else [],
                        "bottom_concept": getattr(getattr(keyword_info, "keyword", None), "bottom_concept", []) if hasattr(keyword_info, "keyword") else [],
                        "synonym": getattr(getattr(keyword_info, "keyword", None), "synonym", []) if hasattr(keyword_info, "keyword") else [],
                    },
                    "importance": getattr(keyword_info, "importance", 0.0),
                }

            keyword_text = f"《キーワード{i}》\n"
            keyword_text += f"記載名: {kw_dict.get('title', '不明')}\n"
            keyword_text += f"カテゴリー: {kw_dict.get('category', '不明')}\n"
            keyword_text += f"重要度: {kw_dict.get('importance', 0.0)}\n"

            keyword_data = kw_dict.get("keyword", {})
            if keyword_data:
                keyword_text += f"\n【ベースキーワード】\n{keyword_data.get('base', '')}\n"

                top_concept = keyword_data.get("top_concept", [])
                if top_concept:
                    keyword_text += "\n【上位概念】\n" + "\n".join(f"- {tc}" for tc in top_concept) + "\n"

                bottom_concept = keyword_data.get("bottom_concept", [])
                if bottom_concept:
                    keyword_text += "\n【下位概念】\n" + "\n".join(f"- {bc}" for bc in bottom_concept) + "\n"

                synonym = keyword_data.get("synonym", [])
                if synonym:
                    keyword_text += "\n【同義語】\n" + "\n".join(f"- {s}" for s in synonym) + "\n"

            formatted_keywords.append(keyword_text)

        return "\n\n".join(formatted_keywords)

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
