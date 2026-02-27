from app.utils.patent_utils import truncate_by_tokens, truncate_text


class TestTruncateText:
    """
    テストクラス（テキスト切り詰め関数）

    テスト内容:
    - 長いテキストが適切に切り詰められること
    - 短いテキストがそのまま返されること
    - ちょうどの長さのテキストが切り詰められないこと
    """

    def test_truncate_long_text(self) -> None:
        """
        正常系-長いテキストの切り詰め

        Verifies that:
            - 長いテキストが指定された長さに切り詰められること
            - 切り詰めインジケータ（"..."）が付与されること
        """
        long_text = "A" * 300
        truncated = truncate_text(long_text, 100)

        assert len(truncated) == 103  # 100 + "..."
        assert truncated.endswith("...")
        assert truncated.startswith("A" * 100)

    def test_truncate_short_text(self) -> None:
        """
        正常系-短いテキスト（切り詰めなし）

        Verifies that:
            - 短いテキストがそのまま返されること
            - 切り詰めインジケータが付与されないこと
        """
        short_text = "短いテキスト"
        not_truncated = truncate_text(short_text, 100)

        assert not_truncated == short_text
        assert not not_truncated.endswith("...")

    def test_truncate_exact_length_text(self) -> None:
        """
        正常系-ちょうどの長さのテキスト

        Verifies that:
            - ちょうど最大長のテキストがそのまま返されること
            - 切り詰めインジケータが付与されないこと
        """
        exact_text = "A" * 100
        exact_result = truncate_text(exact_text, 100)

        assert exact_result == exact_text
        assert not exact_result.endswith("...")

    def test_truncate_empty_text(self) -> None:
        """
        正常系-空文字列

        Verifies that:
            - 空文字列がそのまま返されること
        """
        empty_text = ""
        result = truncate_text(empty_text, 100)

        assert result == ""
        assert not result.endswith("...")

    def test_truncate_very_short_max_length(self) -> None:
        """
        正常系-非常に短い最大長

        Verifies that:
            - 最大長が非常に短い場合でも正しく動作すること
        """
        text = "This is a long text"
        truncated = truncate_text(text, 5)

        assert len(truncated) == 8  # 5 + "..."
        assert truncated == "This ..."

    def test_truncate_japanese_text(self) -> None:
        """
        正常系-日本語テキスト

        Verifies that:
            - 日本語テキストでも正しく切り詰められること
        """
        japanese_text = "これは非常に長い日本語のテキストです。" * 10
        truncated = truncate_text(japanese_text, 50)

        assert len(truncated) == 53  # 50 + "..."
        assert truncated.endswith("...")


class TestTruncateByTokens:
    """
    テストクラス（トークン数ベースのテキスト切り詰め関数）

    テスト内容:
    - トークン数制限内のテキストがそのまま返されること
    - トークン数超過時に請求項が切り詰められること
    - 統計情報が正しく返されること
    """

    def test_no_truncation_needed(self) -> None:
        """
        正常系-切り詰め不要

        Verifies that:
            - トークン数が制限内の場合、元のテキストがそのまま返されること
            - truncatedフラグがFalseであること
        """
        patent_data = {
            "title": "短いタイトル",
            "summary": "短い要約",
            "claims": "短い請求項",
        }

        combined_text, stats = truncate_by_tokens(patent_data, max_tokens=8000)

        assert "短いタイトル" in combined_text
        assert "短い要約" in combined_text
        assert "短い請求項" in combined_text
        assert stats["truncated"] is False
        assert stats["original_tokens"] == stats["final_tokens"]
        assert stats["original_tokens"] < 8000

    def test_truncate_claims_only(self) -> None:
        """
        正常系-請求項のみ切り詰め

        Verifies that:
            - トークン数超過時に請求項が切り詰められること
            - タイトルと要約は完全に保持されること
            - truncatedフラグがTrueであること
        """
        # 長い請求項を生成（約10,000トークン）
        long_claims = "これは非常に長い請求項の内容です。" * 1000

        patent_data = {
            "title": "テスト特許",
            "summary": "テスト要約",
            "claims": long_claims,
        }

        combined_text, stats = truncate_by_tokens(patent_data, max_tokens=8000)

        # タイトルと要約は保持されている
        assert "テスト特許" in combined_text
        assert "テスト要約" in combined_text

        # 統計情報の確認
        assert stats["truncated"] is True
        assert stats["final_tokens"] <= 8000
        assert stats["original_tokens"] > 8000

    def test_truncate_with_very_long_text(self) -> None:
        """
        正常系-非常に長いテキスト（10,000トークン超）

        Verifies that:
            - 非常に長いテキストでも正しく切り詰められること
            - 最終トークン数が制限内に収まること
        """
        # 長い日本語テキストを生成（より多くのトークンを消費）
        very_long_claims = "これは非常に長い請求項の内容です。" * 2000

        patent_data = {
            "title": "特許タイトル",
            "summary": "特許要約",
            "claims": very_long_claims,
        }

        combined_text, stats = truncate_by_tokens(patent_data, max_tokens=8000)

        # 最終トークン数が制限内
        assert stats["final_tokens"] <= 8000
        assert stats["truncated"] is True
        assert stats["original_tokens"] > 8000  # 元は制限超過

    def test_empty_fields(self) -> None:
        """
        正常系-空フィールド

        Verifies that:
            - 空フィールドがある場合でも正しく処理されること
        """
        patent_data = {
            "title": "タイトルのみ",
            "summary": "",
            "claims": "",
        }

        combined_text, stats = truncate_by_tokens(patent_data, max_tokens=8000)

        assert "タイトルのみ" in combined_text
        assert stats["truncated"] is False

    def test_custom_max_tokens(self) -> None:
        """
        正常系-カスタム最大トークン数

        Verifies that:
            - カスタム最大トークン数が正しく適用されること
        """
        long_text = "テキスト" * 1000

        patent_data = {
            "title": "タイトル",
            "summary": long_text,
            "claims": long_text,
        }

        combined_text, stats = truncate_by_tokens(patent_data, max_tokens=100)

        # 最終トークン数が指定した制限内
        assert stats["final_tokens"] <= 100
        assert stats["truncated"] is True

    def test_title_and_summary_exceed_limit(self) -> None:
        """
        正常系-タイトル+要約が制限超過（稀なケース）

        Verifies that:
            - タイトル+要約だけで制限を超える場合、それらも切り詰められること
        """
        # 非常に長い要約を生成（8000トークンを超えるように）
        very_long_summary = "これは非常に長い要約文です。" * 2000

        patent_data = {
            "title": "タイトル",
            "summary": very_long_summary,
            "claims": "請求項",
        }

        combined_text, stats = truncate_by_tokens(patent_data, max_tokens=8000)

        # 最終トークン数が制限内
        assert stats["final_tokens"] <= 8000
        assert stats["truncated"] is True
