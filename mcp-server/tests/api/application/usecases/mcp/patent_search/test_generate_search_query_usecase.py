"""Test Generate Search Query Usecase"""

from unittest.mock import AsyncMock, MagicMock

import pytest

from app.api.application.usecases.mcp.patent_search import GenerateSearchQueryUsecase
from app.api.presentation.request.mcp.patent_search import GenerateSearchQueryRequest


class TestGenerateSearchQueryUsecase:
    """
    テストクラス（特許検索式生成）

    テスト内容:
    - Service層に正しいパラメータを渡せているか
    - Service層から返ってきた検索式を正しくレスポンスに変換できるか
    - 異なる検索タイプに対して正しく処理されるか
    """

    @pytest.mark.asyncio
    async def test_execute_success_jplatpat(self) -> None:
        """
        正常系-J_PLATPAT検索式生成

        Verifies that:
            - Serviceに正しいパラメータ（発明内容、検索タイプ）を渡せていること
            - レスポンスが正しく構築されていること
        """

        # モックサービスを作成
        mock_service = AsyncMock()
        mock_service.generate_search_query.return_value = (
            "[アミン/TX + amine/TX] * [CO2/TX + 二酸化炭素/TX] * [回収/TX + 捕集/TX] * [B01D53/00/IP]"
        )

        # Usecaseをインスタンス化
        usecase = GenerateSearchQueryUsecase(service=mock_service)

        # モックプレゼンター
        mock_presenter = MagicMock()
        mock_presenter.request = GenerateSearchQueryRequest(
            invention_description="アミンを用いたCO2回収技術",
            search_type="J_PLATPAT",
        )

        # 実行
        await usecase.execute(mock_presenter)

        # 検証1: Serviceに正しいパラメータを渡せているか
        mock_service.generate_search_query.assert_called_once_with(
            invention_description="アミンを用いたCO2回収技術",
            search_type="J_PLATPAT",
        )

        # 検証2: レスポンスが正しく構築されているか
        response = mock_presenter.response
        assert (
            response.search_query
            == "[アミン/TX + amine/TX] * [CO2/TX + 二酸化炭素/TX] * [回収/TX + 捕集/TX] * [B01D53/00/IP]"
        )
        assert response.search_type == "J_PLATPAT"
        assert response.status == "success"

    @pytest.mark.asyncio
    async def test_execute_success_google_patents(self) -> None:
        """
        正常系-GOOGLE_PATENTS検索式生成

        Verifies that:
            - GOOGLE_PATENTS検索タイプでも正しく処理されること
        """

        # モックサービスを作成
        mock_service = AsyncMock()
        mock_service.generate_search_query.return_value = (
            "(amine OR アミン) AND (CO2 OR 二酸化炭素) AND (capture OR 回収 OR 捕集)"
        )

        # Usecaseをインスタンス化
        usecase = GenerateSearchQueryUsecase(service=mock_service)

        # モックプレゼンター
        mock_presenter = MagicMock()
        mock_presenter.request = GenerateSearchQueryRequest(
            invention_description="アミンを用いたCO2回収技術",
            search_type="GOOGLE_PATENTS",
        )

        # 実行
        await usecase.execute(mock_presenter)

        # 検証1: Serviceに正しいパラメータを渡せているか
        mock_service.generate_search_query.assert_called_once_with(
            invention_description="アミンを用いたCO2回収技術",
            search_type="GOOGLE_PATENTS",
        )

        # 検証2: レスポンスが正しく構築されているか
        response = mock_presenter.response
        assert (
            response.search_query
            == "(amine OR アミン) AND (CO2 OR 二酸化炭素) AND (capture OR 回収 OR 捕集)"
        )
        assert response.search_type == "GOOGLE_PATENTS"
        assert response.status == "success"

    @pytest.mark.asyncio
    async def test_execute_success_patent_square(self) -> None:
        """
        正常系-PATENT_SQUARE検索式生成

        Verifies that:
            - PATENT_SQUARE検索タイプでも正しく処理されること
        """

        # モックサービスを作成
        mock_service = AsyncMock()
        mock_service.generate_search_query.return_value = (
            "(amine OR アミン) AND (CO2 OR 二酸化炭素) AND (capture OR 回収)"
        )

        # Usecaseをインスタンス化
        usecase = GenerateSearchQueryUsecase(service=mock_service)

        # モックプレゼンター
        mock_presenter = MagicMock()
        mock_presenter.request = GenerateSearchQueryRequest(
            invention_description="アミンを用いたCO2回収技術",
            search_type="PATENT_SQUARE",
        )

        # 実行
        await usecase.execute(mock_presenter)

        # 検証1: Serviceに正しいパラメータを渡せているか
        mock_service.generate_search_query.assert_called_once_with(
            invention_description="アミンを用いたCO2回収技術",
            search_type="PATENT_SQUARE",
        )

        # 検証2: レスポンスが正しく構築されているか
        response = mock_presenter.response
        assert (
            response.search_query
            == "(amine OR アミン) AND (CO2 OR 二酸化炭素) AND (capture OR 回収)"
        )
        assert response.search_type == "PATENT_SQUARE"
        assert response.status == "success"
