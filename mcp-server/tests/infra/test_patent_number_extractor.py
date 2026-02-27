"""
PatentNumberExtractor のユニットテスト
"""

import pytest

from app.api.infra.services.patent_number_extractor import (
    PatentNumberExtractor,
    extract_patent_number_from_text,
)


class TestExtractPatentNumberFromText:
    """extract_patent_number_from_text関数のテスト"""

    def test_google_patents_format_koukai(self):
        """Google Patents形式（公開）のテスト"""
        text = "JP2021123456A"
        result = extract_patent_number_from_text(text)

        assert result["patent_number"] == "特開2021-123456"
        assert result["patent_code"] == "JP2021123456A"
        assert result["kind_code"] == "A"

    def test_google_patents_format_touroku(self):
        """Google Patents形式（登録）のテスト"""
        text = "JP7748603B2"
        result = extract_patent_number_from_text(text)

        assert result["patent_number"] == "特許7748603号"
        assert result["patent_code"] == "JP7748603B2"
        assert result["kind_code"] == "B2"

    def test_japanese_koukai_format(self):
        """日本語公開形式のテスト"""
        text = "特開2021-123456"
        result = extract_patent_number_from_text(text)

        assert result["patent_number"] == "特開2021-123456"
        assert result["patent_code"] == "JP2021123456A"
        assert result["kind_code"] == "A"

    def test_japanese_koukai_format_without_hyphen(self):
        """日本語公開形式（ハイフンなし）のテスト"""
        text = "特開2021123456"
        result = extract_patent_number_from_text(text)

        assert result["patent_number"] == "特開2021-123456"
        assert result["patent_code"] == "JP2021123456A"
        assert result["kind_code"] == "A"

    def test_japanese_koukai_format_with_leading_zero(self):
        """日本語公開形式（先頭ゼロ含む番号）のテスト"""
        text = "特開2025-036041"
        result = extract_patent_number_from_text(text)

        assert result["patent_number"] == "特開2025-036041"
        assert result["patent_code"] == "JP2025036041A"
        assert result["kind_code"] == "A"

    def test_google_patents_format_with_leading_zero(self):
        """Google Patents形式（先頭ゼロ含む番号）のテスト"""
        text = "JP2025036041A"
        result = extract_patent_number_from_text(text)

        assert result["patent_number"] == "特開2025-036041"
        assert result["patent_code"] == "JP2025036041A"
        assert result["kind_code"] == "A"

    def test_japanese_koukai_format_7_digits(self):
        """日本語公開形式（7桁番号）のテスト"""
        text = "特開2025-1234567"
        result = extract_patent_number_from_text(text)

        assert result["patent_number"] == "特開2025-1234567"
        assert result["patent_code"] == "JP20251234567A"
        assert result["kind_code"] == "A"

    def test_japanese_touroku_format(self):
        """日本語登録形式のテスト"""
        text = "特許7748603号"
        result = extract_patent_number_from_text(text)

        assert result["patent_number"] == "特許7748603号"
        assert result["patent_code"] == "JP7748603B2"
        assert result["kind_code"] == "B2"

    def test_no_match(self):
        """マッチなしのテスト"""
        text = "This is not a patent number"
        result = extract_patent_number_from_text(text)

        assert result["patent_number"] is None
        assert result["patent_code"] is None
        assert result["kind_code"] is None

    def test_multiple_patterns_in_text(self):
        """テキスト内に複数のパターンが含まれる場合（最初にマッチしたものを返す）"""
        text = "JP2021123456A と 特開2020-999999 が含まれています"
        result = extract_patent_number_from_text(text)

        # Google Patents形式が優先される
        assert result["patent_number"] == "特開2021-123456"
        assert result["patent_code"] == "JP2021123456A"
        assert result["kind_code"] == "A"


class TestPatentNumberExtractor:
    """PatentNumberExtractorクラスのテスト"""

    def test_extract_from_filename_with_kind_code(self):
        """ファイル名からの抽出テスト（Kind Code付き）"""
        extractor = PatentNumberExtractor()
        result = extractor._extract_from_filename("JP2021123456A.pdf")

        assert result["patent_code"] == "JP2021123456A"
        assert result["kind_code"] == "A"

    def test_extract_from_filename_without_kind_code(self):
        """ファイル名からの抽出テスト（Kind Codeなし）"""
        extractor = PatentNumberExtractor()
        result = extractor._extract_from_filename("JP2021123456.pdf")

        assert result["patent_code"] == "JP2021123456A"  # デフォルトでAが付与される
        assert result["kind_code"] == "A"

    def test_extract_from_filename_no_match(self):
        """ファイル名にマッチしない場合"""
        extractor = PatentNumberExtractor()
        result = extractor._extract_from_filename("sample_patent.pdf")

        assert result["patent_code"] is None
        assert result["kind_code"] is None

    def test_extract_from_filename_complex_name(self):
        """複雑なファイル名からの抽出テスト"""
        extractor = PatentNumberExtractor()
        result = extractor._extract_from_filename("patent_JP2021123456B2_final.pdf")

        assert result["patent_code"] == "JP2021123456B2"
        assert result["kind_code"] == "B2"

    def test_extract_text_with_pymupdf(self):
        """PyMuPDFでのテキスト抽出テスト（簡易テスト）"""
        # 注: 実際のPDFバイナリを使用したテストは統合テストで実施
        extractor = PatentNumberExtractor()

        # 空のPDFバイナリで例外が発生しないことを確認
        try:
            # PyMuPDFは空のバイナリでエラーを出すので、最低限のPDFヘッダーが必要
            # ここでは簡易的にテストをスキップ
            pytest.skip("実際のPDFバイナリを使用した統合テストで実施")
        except Exception:
            pytest.fail("PyMuPDF処理で予期しないエラーが発生")

    @pytest.mark.asyncio
    async def test_extract_patent_number_with_filename_fallback(self):
        """ファイル名フォールバックのテスト"""
        extractor = PatentNumberExtractor()

        # PDFバイナリなしでファイル名のみ
        result = await extractor.extract_patent_number(
            pdf_binary=b"",
            filename="JP2021123456A.pdf"
        )

        # ファイル名から抽出成功
        assert result["patent_code"] == "JP2021123456A"
        assert result["extraction_method"] == "filename"
        assert result["confidence"] == "low"

    @pytest.mark.asyncio
    async def test_extract_patent_number_all_layers_fail(self):
        """全Layerが失敗した場合のテスト"""
        extractor = PatentNumberExtractor()

        # 無効なPDFバイナリ、ファイル名なし
        result = await extractor.extract_patent_number(
            pdf_binary=b"invalid pdf data",
            filename=None
        )

        # 全層失敗
        assert result["extraction_method"] in ["failed", "error_fallback"]
        assert result["confidence"] == "none"
        assert result["patent_code"] is None or result["patent_code"].startswith("UNKNOWN_")
