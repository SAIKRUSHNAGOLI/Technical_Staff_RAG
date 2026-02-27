
from app.api.application.prompt_builders.patent import KeywordClearancePromptBuilder
from app.api.presentation.request.mcp.patent import KeywordClearanceSchema


class TestKeywordClearancePromptBuilder:
    """
    テストクラス（キーワード特許クリアランスプロンプトビルダー）

    テスト内容:
    - システムプロンプトが正しく構築されるか
    - ユーザープロンプトが正しく構築されるか
    - キーワード情報の整形が正しく行われるか（Pydanticモデル対応）
    - 比較対象特許情報の整形が正しく行われるか
    """

    def test_build_system_prompt(self) -> None:
        """システムプロンプトが正しく構築されることを確認"""
        builder = KeywordClearancePromptBuilder()
        system_prompt = builder.build_system_prompt()

        assert "キーワードベース特許一致可能性分析" in system_prompt
        assert "○（一致可能性あり）" in system_prompt
        assert "×（不一致）" in system_prompt
        assert "△（不確実）" in system_prompt
        assert "summary_table" in system_prompt
        assert "claim_evaluations" in system_prompt

    def test_build_user_prompt_with_dict_keywords(self) -> None:
        """辞書形式のキーワード情報でユーザープロンプトが正しく構築されることを確認"""
        builder = KeywordClearancePromptBuilder()

        invention_claims = "発明製品の説明テキスト"
        keywords = [
            {
                "title": "記載名1",
                "category": "MOLECULAR_STRUCTURE",
                "keyword": {
                    "base": "ベースキーワード",
                    "top_concept": ["上位概念1", "上位概念2"],
                    "bottom_concept": ["下位概念1"],
                    "synonym": ["同義語1"],
                },
                "importance": 0.8,
            }
        ]
        target_patents_info = [
            {
                "patent_number": "JP2021-123456",
                "patent_code": "JP2021123456A",
                "title": "テスト特許1",
                "abstract": "テスト特許1の要約",
                "claims": "請求項1\nテスト特許1の請求項",
                "description": "テスト特許1の詳細説明",
            }
        ]

        user_prompt = builder.build_user_prompt(
            invention_claims=invention_claims,
            keywords=keywords,
            target_patents_info=target_patents_info,
        )

        assert invention_claims in user_prompt
        assert "記載名1" in user_prompt
        assert "ベースキーワード" in user_prompt
        assert "上位概念1" in user_prompt
        assert "下位概念1" in user_prompt
        assert "同義語1" in user_prompt
        assert "JP2021-123456" in user_prompt
        assert "テスト特許1" in user_prompt

    def test_build_user_prompt_with_pydantic_keywords(self) -> None:
        """Pydanticモデル形式のキーワード情報でユーザープロンプトが正しく構築されることを確認"""
        builder = KeywordClearancePromptBuilder()

        invention_claims = "発明製品の説明テキスト"
        keyword_schema = KeywordClearanceSchema(
            title="記載名1",
            category="MOLECULAR_STRUCTURE",
            keyword={
                "base": "ベースキーワード",
                "top_concept": ["上位概念1"],
                "bottom_concept": ["下位概念1"],
                "synonym": ["同義語1"],
            },
            importance=0.8,
        )
        keywords = [keyword_schema]
        target_patents_info = [
            {
                "patent_number": "JP2021-123456",
                "patent_code": "JP2021123456A",
                "title": "テスト特許1",
                "abstract": "テスト特許1の要約",
                "claims": "請求項1",
                "description": "テスト特許1の詳細説明",
            }
        ]

        user_prompt = builder.build_user_prompt(
            invention_claims=invention_claims,
            keywords=keywords,
            target_patents_info=target_patents_info,
        )

        assert invention_claims in user_prompt
        assert "記載名1" in user_prompt
        assert "ベースキーワード" in user_prompt
        assert "上位概念1" in user_prompt
        assert "下位概念1" in user_prompt
        assert "同義語1" in user_prompt

    def test_format_keywords_with_empty_list(self) -> None:
        """空のキーワードリストの場合の処理を確認"""
        builder = KeywordClearancePromptBuilder()
        formatted = builder._format_keywords([])

        assert formatted == "（キーワード情報なし）"

    def test_format_keywords_with_multiple_keywords(self) -> None:
        """複数のキーワードが正しく整形されることを確認"""
        builder = KeywordClearancePromptBuilder()

        keywords = [
            {
                "title": "記載名1",
                "category": "MOLECULAR_STRUCTURE",
                "keyword": {
                    "base": "ベースキーワード1",
                    "top_concept": ["上位概念1"],
                    "bottom_concept": [],
                    "synonym": [],
                },
                "importance": 0.8,
            },
            {
                "title": "記載名2",
                "category": "COMPOSITION",
                "keyword": {
                    "base": "ベースキーワード2",
                    "top_concept": [],
                    "bottom_concept": ["下位概念2"],
                    "synonym": ["同義語2"],
                },
                "importance": 0.5,
            },
        ]

        formatted = builder._format_keywords(keywords)

        assert "記載名1" in formatted
        assert "記載名2" in formatted
        assert "ベースキーワード1" in formatted
        assert "ベースキーワード2" in formatted
        assert "上位概念1" in formatted
        assert "下位概念2" in formatted
        assert "同義語2" in formatted
        assert "0.8" in formatted
        assert "0.5" in formatted

    def test_format_target_patents_with_empty_list(self) -> None:
        """空の特許リストの場合の処理を確認"""
        builder = KeywordClearancePromptBuilder()
        formatted = builder._format_target_patents([])

        assert formatted == "（比較対象特許情報なし）"

    def test_format_target_patents_with_multiple_patents(self) -> None:
        """複数の特許が正しく整形されることを確認"""
        builder = KeywordClearancePromptBuilder()

        target_patents_info = [
            {
                "patent_number": "JP2021-123456",
                "patent_code": "JP2021123456A",
                "title": "テスト特許1",
                "abstract": "テスト特許1の要約",
                "claims": "請求項1\nテスト特許1の請求項",
                "description": "テスト特許1の詳細説明",
            },
            {
                "patent_number": "JP2021-789012",
                "patent_code": "JP2021789012A",
                "title": "テスト特許2",
                "abstract": "テスト特許2の要約",
                "claims": "請求項1\nテスト特許2の請求項",
                "description": "テスト特許2の詳細説明",
            },
        ]

        formatted = builder._format_target_patents(target_patents_info)

        assert "JP2021-123456" in formatted
        assert "JP2021-789012" in formatted
        assert "テスト特許1" in formatted
        assert "テスト特許2" in formatted
        assert "テスト特許1の要約" in formatted
        assert "テスト特許2の要約" in formatted

    def test_format_target_patents_with_long_description(self) -> None:
        """長い説明文が適切に省略されることを確認"""
        builder = KeywordClearancePromptBuilder()

        long_description = "A" * 4000  # 3000文字を超える
        target_patents_info = [
            {
                "patent_number": "JP2021-123456",
                "patent_code": "JP2021123456A",
                "title": "テスト特許1",
                "abstract": "要約",
                "claims": "請求項1",
                "description": long_description,
            }
        ]

        formatted = builder._format_target_patents(target_patents_info)

        assert "以下省略" in formatted
        assert len(formatted) < len(long_description) + 1000  # 適切に省略されている
