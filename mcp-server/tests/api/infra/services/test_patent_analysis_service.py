from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.api.application.prompt_builders.patent import ClaimTablePromptBuilder
from app.api.domain.entities.patent import ClaimTableEntity
from app.api.infra.adapters import AzureOpenAIAdapter
from app.api.infra.services import PatentAnalysisService
from app.enums import ExtractionMethod, ExtractionMode


@pytest.fixture
def mock_adapter():
    return MagicMock(spec=AzureOpenAIAdapter)


@pytest.fixture
def service(mock_adapter):
    return PatentAnalysisService(openai_adapter=mock_adapter)


class TestPatentAnalysisService:
    """
    テストクラス

    - 特許分析サービス
    """

    @pytest.mark.asyncio
    async def test_extract_claim_table_from_pdf_success(
        self,
        service,
        mock_adapter,
    ) -> None:
        """
        正常系テスト

        関数:
            - extract_claim_table_from_pdf
        """

        # モックを設定する
        sample_pdf_text = """
【請求項1】
バッテリー充電装置であって、
充電回路[10]と、
制御部[20]と、
を備える。

【発明の詳細な説明】
本発明はバッテリー充電装置に関する。
"""

        mock_json_response = {
            "patent_number": "JP2024-123456",
            "title": "バッテリー充電装置",
            "claims": [
                {
                    "claim_number": "1",
                    "claim_items": [
                        {
                            "item_number": "1",
                            "description": "充電回路",
                            "reference_numbers": ["10"],
                        },
                        {
                            "item_number": "2",
                            "description": "制御部",
                            "reference_numbers": ["20"],
                        },
                    ],
                }
            ],
            "summary": "バッテリー充電装置に関する発明",
        }

        mock_adapter.generate_json = AsyncMock(return_value=mock_json_response)

        with patch.object(
            service,
            "_extract_text_from_pdf_with_vision",
            return_value=sample_pdf_text,
        ):
            # テスト対象を実行する
            result = await service.extract_claim_table_from_pdf(
                pdf_binary=b"fake_pdf_binary",
                temperature=0.1,
                mode=ExtractionMode.VISION,  # VISIONモードを指定
            )

        # 実行結果を検証する
        assert isinstance(result, ClaimTableEntity)
        assert result.patent_number == "JP2024-123456"
        assert result.title == "バッテリー充電装置"
        assert len(result.claims) == 1
        assert result.claims[0].claim_number == "1"
        assert len(result.claims[0].claim_items) == 2
        assert result.claims[0].claim_items[0].item_number == "1"
        assert result.claims[0].claim_items[0].description == "充電回路"
        assert result.claims[0].claim_items[0].reference_numbers == ["10"]

        # Adapterが正しく呼ばれたことを確認
        mock_adapter.generate_json.assert_called_once()

    @pytest.mark.asyncio
    async def test_analyze_pdf_empty_text_raises_error(
        self,
        service,
    ) -> None:
        """
        異常系テスト

        関数:
            - analyze_pdf_for_composition_table
        """

        # PDFからのテキスト抽出をモック（空文字を返す）
        with patch.object(
            service,
            "_extract_text_from_pdf_with_vision",
            return_value="   ",  # 空白のみ
        ):
            # テスト対象を実行する
            with pytest.raises(
                ValueError,
                match="PDFからテキストを抽出できませんでした",
            ):
                await service.extract_claim_table_from_pdf(
                    pdf_binary=b"fake_pdf_binary",
                    mode=ExtractionMode.VISION,  # VISIONモードを指定
                )

    @pytest.mark.asyncio
    async def test_extract_claim_table_with_custom_prompt_builder(
        self,
        service,
        mock_adapter,
    ) -> None:
        """
        正常系テスト

        関数:
            - extract_claim_table_from_pdf
        """

        sample_pdf_text = "Sample patent text"

        # モックを設定する
        custom_builder = MagicMock(spec=ClaimTablePromptBuilder)
        custom_builder.build_system_prompt.return_value = "Custom system prompt"
        custom_builder.build_user_prompt.return_value = "Custom user prompt"

        mock_json_response = {
            "patent_number": None,
            "title": None,
            "claims": [],
            "summary": None,
        }

        mock_adapter.generate_json = AsyncMock(return_value=mock_json_response)

        # PDFからのテキスト抽出をモック
        with patch.object(
            service,
            "_extract_text_from_pdf_with_vision",
            return_value=sample_pdf_text,
        ):
            # テスト対象を実行する
            await service.extract_claim_table_from_pdf(
                pdf_binary=b"fake_pdf_binary",
                prompt_builder=custom_builder,
                mode=ExtractionMode.VISION,  # VISIONモードを指定
            )

        # 実行結果を検証する
        custom_builder.build_system_prompt.assert_called_once()
        custom_builder.build_user_prompt.assert_called_once_with(sample_pdf_text)

    @pytest.mark.asyncio
    async def test_extract_claim_table_text_mode_with_embedded_text(
        self,
        service,
        mock_adapter,
    ) -> None:
        """
        正常系テスト: TEXTモード（埋め込みテキストが十分にある場合）

        関数:
            - extract_claim_table_from_pdf
        """

        sample_pdf_text = (
            "This is a patent document with sufficient text content for extraction. "
            "This text is long enough to bypass OCR processing and use embedded text extraction instead."
        )

        mock_json_response = {
            "patent_number": "JP2024-789012",
            "title": "Test Patent",
            "claims": [],
            "summary": None,
        }

        mock_adapter.generate_json = AsyncMock(return_value=mock_json_response)

        # PDFからのテキスト抽出をモック（十分な量のテキスト）
        with patch.object(
            service,
            "_extract_text_from_pdf",
            return_value=sample_pdf_text,
        ):
            # テスト対象を実行する
            result = await service.extract_claim_table_from_pdf(
                pdf_binary=b"fake_pdf_binary",
                temperature=0.1,
                mode=ExtractionMode.TEXT,  # TEXTモードを指定
            )

        # 実行結果を検証する
        assert isinstance(result, ClaimTableEntity)
        assert result.patent_number == "JP2024-789012"
        assert result.extraction_method == ExtractionMethod.TEXT_EMBEDDED

    @pytest.mark.asyncio
    async def test_extract_claim_table_text_mode_fallback_to_ocr(
        self,
        service,
        mock_adapter,
    ) -> None:
        """
        正常系テスト: TEXTモードで埋め込みテキストが少ない場合、OCRにフォールバック

        関数:
            - extract_claim_table_from_pdf
        """

        ocr_text = "OCR extracted text from image-based PDF."

        mock_json_response = {
            "patent_number": "JP2024-345678",
            "title": "OCR Test Patent",
            "claims": [],
            "summary": None,
        }

        mock_adapter.generate_json = AsyncMock(return_value=mock_json_response)

        # 埋め込みテキストが少ない（100文字未満）
        with (
            patch.object(
                service,
                "_extract_text_from_pdf",
                return_value="短いテキスト",
            ),
            patch.object(
                service,
                "_extract_text_from_pdf_with_ocr",
                return_value=ocr_text,
            ),
        ):
            # テスト対象を実行する
            result = await service.extract_claim_table_from_pdf(
                pdf_binary=b"fake_pdf_binary",
                temperature=0.1,
                mode=ExtractionMode.TEXT,  # TEXTモードを指定
            )

        # 実行結果を検証する
        assert isinstance(result, ClaimTableEntity)
        assert result.patent_number == "JP2024-345678"
        assert result.extraction_method == ExtractionMethod.OCR

    def test_normalize_ocr_text(self, service) -> None:
        """
        正常系テスト: OCRテキストの正規化

        関数:
            - _normalize_ocr_text
        """

        # テストデータ
        test_cases = [
            # 範囲記号の修正
            ("温度は100て200の範囲", "温度は100〜200の範囲"),
            ("10ー50の間", "10〜50の間"),
            ("5一15の値", "5〜15の値"),
            # 単位の修正
            ("厚さは10以m", "厚さは10μm"),
            ("50んm", "50μm"),
            # 日本語文字間のスペース削除（非重複マッチング）
            ("こ れ は テ ス ト", "これ はテ スト"),
        ]

        for input_text, expected_output in test_cases:
            result = service._normalize_ocr_text(input_text)
            assert result == expected_output

    @pytest.mark.asyncio
    async def test_extract_text_from_pdf_with_vision_multiple_pages(
        self,
        service,
        mock_adapter,
    ) -> None:
        """
        正常系テスト: Vision APIで複数ページからテキストを抽出

        関数:
            - _extract_text_from_pdf_with_vision
        """

        # Vision APIの戻り値をモック（ページごと）
        mock_adapter.analyze_image = AsyncMock(
            side_effect=[
                {"content": "Page 1 content"},
                {"content": "Page 2 content"},
            ]
        )

        # 2ページのダミーPDFを作成（実際にはモックでページ数を制御）
        with patch("fitz.open") as mock_fitz_open:
            mock_doc = MagicMock()
            mock_page1 = MagicMock()
            mock_page2 = MagicMock()

            # ページのget_pixmapをモック
            mock_pix = MagicMock()
            mock_pix.tobytes.return_value = b"fake_image_data"
            mock_page1.get_pixmap.return_value = mock_pix
            mock_page2.get_pixmap.return_value = mock_pix

            # ドキュメントのイテレータをモック
            mock_doc.__iter__.return_value = iter([(mock_page1, mock_page2)])
            mock_doc.__enter__.return_value = mock_doc
            mock_doc.__exit__.return_value = None

            # ページを列挙可能にする
            mock_doc.__iter__.return_value = iter([mock_page1, mock_page2])

            mock_fitz_open.return_value = mock_doc

            # テスト対象を実行する
            result = await service._extract_text_from_pdf_with_vision(
                pdf_binary=b"fake_pdf_binary",
            )

        # 実行結果を検証する
        assert "Page 1 content" in result
        assert "Page 2 content" in result
        assert "ページ 1" in result
        assert "ページ 2" in result

    @pytest.mark.asyncio
    async def test_extract_text_from_pdf_with_vision_no_text_raises_error(
        self,
        service,
        mock_adapter,
    ) -> None:
        """
        異常系テスト: Vision APIでテキストが抽出できない場合

        関数:
            - _extract_text_from_pdf_with_vision
        """

        # Vision APIが空文字を返す
        mock_adapter.analyze_image = AsyncMock(return_value={"content": "   "})

        with patch("fitz.open") as mock_fitz_open:
            mock_doc = MagicMock()
            mock_page = MagicMock()

            mock_pix = MagicMock()
            mock_pix.tobytes.return_value = b"fake_image_data"
            mock_page.get_pixmap.return_value = mock_pix

            mock_doc.__iter__.return_value = iter([mock_page])
            mock_doc.__enter__.return_value = mock_doc
            mock_doc.__exit__.return_value = None

            mock_fitz_open.return_value = mock_doc

            # テスト対象を実行する
            with pytest.raises(
                ValueError,
                match="テキストの抽出に失敗しました。（Vision API）",
            ):
                await service._extract_text_from_pdf_with_vision(
                    pdf_binary=b"fake_pdf_binary",
                )

    def test_extract_text_from_pdf_empty_pdf(self, service) -> None:
        """
        正常系テスト: 空のPDFからテキスト抽出（空文字を返す）

        関数:
            - _extract_text_from_pdf
        """

        with patch("fitz.open") as mock_fitz_open:
            mock_doc = MagicMock()
            mock_doc.__iter__.return_value = iter([])  # ページなし
            mock_doc.__enter__.return_value = mock_doc
            mock_doc.__exit__.return_value = None
            mock_fitz_open.return_value = mock_doc

            # テスト対象を実行する
            result = service._extract_text_from_pdf(b"fake_pdf_binary")

            # 実行結果を検証する
            assert result == ""

    @pytest.mark.asyncio
    async def test_extract_claim_table_with_different_temperatures(
        self,
        service,
        mock_adapter,
    ) -> None:
        """
        正常系テスト: 異なるtemperatureパラメータでの実行

        関数:
            - extract_claim_table_from_pdf
        """

        sample_pdf_text = (
            "Patent text for temperature test. " * 5  # 100文字以上にするため繰り返し
        )

        mock_json_response = {
            "patent_number": "JP2024-111111",
            "title": "Temperature Test",
            "claims": [],
            "summary": None,
        }

        mock_adapter.generate_json = AsyncMock(return_value=mock_json_response)

        with patch.object(
            service,
            "_extract_text_from_pdf",
            return_value=sample_pdf_text,
        ):
            # temperature=0.0でテスト
            result1 = await service.extract_claim_table_from_pdf(
                pdf_binary=b"fake_pdf_binary",
                temperature=0.0,
                mode=ExtractionMode.TEXT,
            )
            assert isinstance(result1, ClaimTableEntity)

            # temperature=1.5でテスト
            result2 = await service.extract_claim_table_from_pdf(
                pdf_binary=b"fake_pdf_binary",
                temperature=1.5,
                mode=ExtractionMode.TEXT,
            )
            assert isinstance(result2, ClaimTableEntity)

        # generate_jsonが2回呼ばれたことを確認
        assert mock_adapter.generate_json.call_count == 2
