import base64
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.api.application.usecases.mcp.patent import ClaimExtractUsecase
from app.api.domain.entities.patent import (
    ClaimEntity,
    ClaimItemEntity,
    ClaimTableEntity,
)
from app.api.presentation.request.mcp.patent import ClaimExtractRequest
from app.api.presentation.response.mcp.patent.schema import ClaimItemSchema
from app.core.exceptions import BadRequestException
from app.enums import ExtractionMode


class TestClaimExtractUsecase:
    """
    テストクラス（特許請求項抽出ツール）

    テスト内容:
    - Service層（Repository経由）に正しいパラメータを渡せているか
    - Service層から返ってきたエンティティを正しくレスポンスに変換できるか
    - エラーハンドリングが適切か
    """

    @pytest.mark.asyncio
    async def test_execute_success(self) -> None:
        """
        正常系-有効なパラメータ

        Verifies that:
            - Repositoryに正しいパラメータ（PDFバイナリ、temperature）を渡せていること
            - エンティティからレスポンスへの変換が正しく行われていること
        """

        # モックリポジトリを作成
        mock_repository = AsyncMock()
        mock_entity = ClaimTableEntity(
            patent_number="特願2023-123456",
            title="テスト発明",
            claims=[
                ClaimEntity(
                    claim_number="1",
                    claim_items=[
                        ClaimItemEntity(
                            item_number="1",
                            description="テストクレーム1の説明",
                            reference_numbers=["10", "20"],
                        ),
                        ClaimItemEntity(
                            item_number="2",
                            description="テストクレーム2の説明",
                            reference_numbers=["30"],
                        ),
                    ],
                )
            ],
            summary="テスト発明の概要",
        )
        mock_repository.extract_claims_from_pdf.return_value = mock_entity

        # Usecaseをインスタンス化
        usecase = ClaimExtractUsecase(repository=mock_repository)

        # モックプレゼンター
        mock_presenter = MagicMock()
        pdf_binary = b"dummy pdf content"
        pdf_content_base64 = base64.b64encode(pdf_binary).decode("utf-8")
        mock_presenter.request = ClaimExtractRequest(
            pdf_content=pdf_content_base64,
            filename="test.pdf",
            temperature=0.5,
        )

        # 実行
        await usecase.execute(mock_presenter)

        # 検証1: Repositoryに正しいパラメータを渡せているか
        mock_repository.extract_claims_from_pdf.assert_called_once_with(
            pdf_binary=pdf_binary,  # Base64デコード済み
            temperature=0.5,
            mode=ExtractionMode.TEXT,  # デフォルト値
        )

        # 検証2: レスポンスが正しく構築されているか
        response = mock_presenter.response
        assert response.patent_number == "特願2023-123456"  # ハイフン保持（正式な形式）
        assert response.title == "テスト発明"
        assert len(response.claims) == 1
        assert response.claims[0].claim_number == "1"
        assert len(response.claims[0].claim_items) == 2
        assert isinstance(response.claims[0].claim_items[0], ClaimItemSchema)
        assert response.claims[0].claim_items[0].item_number == "1"
        assert response.claims[0].claim_items[0].description == "テストクレーム1の説明"
        assert response.claims[0].claim_items[0].reference_numbers == ["10", "20"]
        assert response.claims[0].claim_items[1].item_number == "2"
        assert response.summary == "テスト発明の概要"

    @pytest.mark.asyncio
    async def test_execute_invalid_base64(self) -> None:
        """
        異常系-不正なBase64文字列

        Verifies that:
            - 不正なBase64文字列でBadRequestExceptionが発生すること
            - Repositoryが呼ばれないこと
        """

        mock_repository = AsyncMock()
        usecase = ClaimExtractUsecase(repository=mock_repository)

        mock_presenter = MagicMock()
        mock_presenter.request = ClaimExtractRequest(
            pdf_content="invalid-base64!!!",
            temperature=0.1,
        )

        # 例外が発生することを検証
        with pytest.raises(BadRequestException) as exc_info:
            await usecase.execute(mock_presenter)

        assert "PDFのBase64デコードに失敗しました" in str(exc_info.value.message)

        # Repositoryは呼ばれないこと
        mock_repository.extract_claims_from_pdf.assert_not_called()

    @pytest.mark.asyncio
    async def test_execute_empty_pdf(self) -> None:
        """
        異常系-空のPDF

        Verifies that:
            - 空PDFでBadRequestExceptionが発生すること
            - Repositoryが呼ばれないこと
        """

        mock_repository = AsyncMock()
        usecase = ClaimExtractUsecase(repository=mock_repository)

        mock_presenter = MagicMock()
        empty_pdf = base64.b64encode(b"").decode("utf-8")
        mock_presenter.request = ClaimExtractRequest(
            pdf_content=empty_pdf,
            temperature=0.1,
        )

        with pytest.raises(BadRequestException) as exc_info:
            await usecase.execute(mock_presenter)

        assert "PDFデータが空です" in str(exc_info.value.message)

        # Repositoryは呼ばれないこと
        mock_repository.extract_claims_from_pdf.assert_not_called()

    @pytest.mark.asyncio
    async def test_execute_with_empty_items(self) -> None:
        """
        正常系-空の請求項目

        Verifies that:
            - 請求項目が空のエンティティでも正しくレスポンスが構築されること
        """

        mock_repository = AsyncMock()
        mock_entity = ClaimTableEntity(
            patent_number="特願2023-999999",
            title="アイテムなし特許",
            claims=[],  # 空リスト
            summary=None,
        )
        mock_repository.extract_claims_from_pdf.return_value = mock_entity

        usecase = ClaimExtractUsecase(repository=mock_repository)

        mock_presenter = MagicMock()
        pdf_binary = b"dummy"
        pdf_content_base64 = base64.b64encode(pdf_binary).decode("utf-8")
        mock_presenter.request = ClaimExtractRequest(
            pdf_content=pdf_content_base64,
            temperature=0.1,
        )

        await usecase.execute(mock_presenter)

        response = mock_presenter.response
        assert response.patent_number == "特願2023-999999"  # ハイフン保持（正式な形式）
        assert response.title == "アイテムなし特許"
        assert response.claims == []
        assert response.summary is None

    @pytest.mark.asyncio
    async def test_execute_with_multiple_items(self) -> None:
        """
        正常系-複数の請求項目

        Verifies that:
            - 複数の請求項目がある場合、すべて正しく変換されること
        """

        mock_repository = AsyncMock()
        mock_entity = ClaimTableEntity(
            patent_number="特願2023-888888",
            title="複数クレーム特許",
            claims=[
                ClaimEntity(
                    claim_number="1",
                    claim_items=[
                        ClaimItemEntity(
                            item_number="1",
                            description="第1クレーム",
                            reference_numbers=["10"],
                        ),
                        ClaimItemEntity(
                            item_number="2",
                            description="第2クレーム",
                            reference_numbers=["20", "21"],
                        ),
                        ClaimItemEntity(
                            item_number="3",
                            description="第3クレーム",
                            reference_numbers=["30", "31", "32"],
                        ),
                    ],
                )
            ],
            summary="複数クレームのテスト",
        )
        mock_repository.extract_claims_from_pdf.return_value = mock_entity

        usecase = ClaimExtractUsecase(repository=mock_repository)

        mock_presenter = MagicMock()
        pdf_binary = b"test pdf"
        pdf_content_base64 = base64.b64encode(pdf_binary).decode("utf-8")
        mock_presenter.request = ClaimExtractRequest(
            pdf_content=pdf_content_base64,
            temperature=0.2,
        )

        await usecase.execute(mock_presenter)

        response = mock_presenter.response
        assert len(response.claims) == 1
        assert len(response.claims[0].claim_items) == 3
        assert response.claims[0].claim_items[0].item_number == "1"
        assert response.claims[0].claim_items[0].reference_numbers == ["10"]
        assert response.claims[0].claim_items[1].item_number == "2"
        assert response.claims[0].claim_items[1].reference_numbers == ["20", "21"]
        assert response.claims[0].claim_items[2].item_number == "3"
        assert response.claims[0].claim_items[2].reference_numbers == ["30", "31", "32"]
