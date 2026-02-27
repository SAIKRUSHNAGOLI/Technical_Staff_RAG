"""Test Search Usecase"""

from unittest.mock import AsyncMock, MagicMock

import pytest

from app.api.application.usecases.mcp.patent_word_search import SearchUsecase
from app.api.presentation.request.mcp.patent_word_search import (
    KeywordColumnMapping,
    SearchRequest,
)


class TestSearchUsecase:
    """
    テストクラス（特許ワード検索）

    テスト内容:
    - Service層に正しいパラメータを渡せているか
    - Service層から返ってきた検索結果を正しくレスポンスに変換できるか
    - キーワード・カラムマッピングが正しく処理されるか
    """

    @pytest.mark.asyncio
    async def test_execute_success_single_keyword(self) -> None:
        """
        正常系-単一キーワード検索

        Verifies that:
            - Serviceに正しいパラメータ（キーワード・カラムマッピング、マッチモード）を渡せていること
            - レスポンスが正しく構築されていること
        """

        # モックサービスを作成
        mock_service = AsyncMock()
        mock_service.search_keywords.return_value = [
            {
                "material_text": "ポリエステル樹脂",
                "example_name": "実施例1",
                "title": "耐熱性樹脂組成物",
                "claim_text": "アルコール成分を含む請求項",
                "usage_text": "自動車部品",
                "claim_date": "2022-03-15",
                "stage": "有効",
            }
        ]

        # Usecaseをインスタンス化
        usecase = SearchUsecase(service=mock_service)

        # モックプレゼンター
        mock_presenter = MagicMock()
        mock_presenter.request = SearchRequest(
            keyword_column_mappings=[
                KeywordColumnMapping(
                    keyword="アルコール", target_columns=["claim_text"]
                )
            ],
            keyword_match_mode="OR",
        )

        # 実行
        await usecase.execute(mock_presenter)

        # 検証1: Serviceに正しいパラメータを渡せているか
        mock_service.search_keywords.assert_called_once_with(
            keyword_column_mappings=[
                {"keyword": "アルコール", "target_columns": ["claim_text"]}
            ],
            keyword_match_mode="OR",
            claim_date_from=None,
            claim_date_to=None,
            stage=None,
        )

        # 検証2: レスポンスが正しく構築されているか
        response = mock_presenter.response
        assert len(response.results) == 1
        assert response.total_count == 1
        assert response.status == "success"
        assert response.results[0]["material_text"] == "ポリエステル樹脂"
        assert response.results[0]["claim_text"] == "アルコール成分を含む請求項"

    @pytest.mark.asyncio
    async def test_execute_success_multiple_keywords(self) -> None:
        """
        正常系-複数キーワード検索

        Verifies that:
            - 複数のキーワード・カラムマッピングが正しく処理されること
            - マッチモードがANDの場合も正しく動作すること
        """

        # モックサービスを作成
        mock_service = AsyncMock()
        mock_service.search_keywords.return_value = [
            {
                "material_text": "ポリマー樹脂",
                "example_name": "実施例2",
                "title": "高機能樹脂",
                "claim_text": "アルコール成分を含む",
                "usage_text": "耐熱性部品",
                "claim_date": "2023-05-20",
                "stage": "有効",
            }
        ]

        # Usecaseをインスタンス化
        usecase = SearchUsecase(service=mock_service)

        # モックプレゼンター
        mock_presenter = MagicMock()
        mock_presenter.request = SearchRequest(
            keyword_column_mappings=[
                KeywordColumnMapping(
                    keyword="アルコール", target_columns=["claim_text"]
                ),
                KeywordColumnMapping(keyword="樹脂", target_columns=["material_text"]),
            ],
            keyword_match_mode="AND",
        )

        # 実行
        await usecase.execute(mock_presenter)

        # 検証1: Serviceに正しいパラメータを渡せているか
        mock_service.search_keywords.assert_called_once_with(
            keyword_column_mappings=[
                {"keyword": "アルコール", "target_columns": ["claim_text"]},
                {"keyword": "樹脂", "target_columns": ["material_text"]},
            ],
            keyword_match_mode="AND",
            claim_date_from=None,
            claim_date_to=None,
            stage=None,
        )

        # 検証2: レスポンスが正しく構築されているか
        response = mock_presenter.response
        assert len(response.results) == 1
        assert response.total_count == 1
        assert response.status == "success"

    @pytest.mark.asyncio
    async def test_execute_success_with_filters(self) -> None:
        """
        正常系-フィルタリング付き検索

        Verifies that:
            - 出願年フィルタ、特許ステータスフィルタが正しく渡されること
        """

        # モックサービスを作成
        mock_service = AsyncMock()
        mock_service.search_keywords.return_value = [
            {
                "material_text": "ポリマー",
                "example_name": "実施例3",
                "title": "新規樹脂",
                "claim_text": "請求項1",
                "usage_text": "用途",
                "claim_date": "2022-06-01",
                "stage": "有効",
            }
        ]

        # Usecaseをインスタンス化
        usecase = SearchUsecase(service=mock_service)

        # モックプレゼンター
        mock_presenter = MagicMock()
        mock_presenter.request = SearchRequest(
            keyword_column_mappings=[
                KeywordColumnMapping(keyword="ポリマー", target_columns=None)
            ],
            keyword_match_mode="OR",
            claim_date_from="2020-01-01",
            claim_date_to="2023-12-31",
            stage="有効",
        )

        # 実行
        await usecase.execute(mock_presenter)

        # 検証1: Serviceに正しいパラメータを渡せているか
        mock_service.search_keywords.assert_called_once_with(
            keyword_column_mappings=[{"keyword": "ポリマー", "target_columns": None}],
            keyword_match_mode="OR",
            claim_date_from="2020-01-01",
            claim_date_to="2023-12-31",
            stage="有効",
        )

        # 検証2: レスポンスが正しく構築されているか
        response = mock_presenter.response
        assert response.total_count == 1
        assert response.status == "success"

    @pytest.mark.asyncio
    async def test_execute_success_empty_results(self) -> None:
        """
        正常系-検索結果0件

        Verifies that:
            - 検索結果が0件の場合も正しくレスポンスが構築されること
        """

        # モックサービスを作成（結果0件）
        mock_service = AsyncMock()
        mock_service.search_keywords.return_value = []

        # Usecaseをインスタンス化
        usecase = SearchUsecase(service=mock_service)

        # モックプレゼンター
        mock_presenter = MagicMock()
        mock_presenter.request = SearchRequest(
            keyword_column_mappings=[
                KeywordColumnMapping(keyword="存在しないキーワード", target_columns=None)
            ],
            keyword_match_mode="OR",
        )

        # 実行
        await usecase.execute(mock_presenter)

        # 検証: レスポンスが正しく構築されているか
        response = mock_presenter.response
        assert response.results == []
        assert response.total_count == 0
        assert response.status == "success"
