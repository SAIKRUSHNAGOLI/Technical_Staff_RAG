from unittest.mock import AsyncMock, MagicMock

import pytest
from pydantic import ValidationError

from app.api.application.usecases.mcp.patent import (
    WhitespaceSearchV2Phase1Usecase,
)
from app.api.domain.entities.patent.whitespace import (
    WhitespaceSearchV2Phase1Entity,
)
from app.api.presentation.request.mcp.patent import (
    WhitespaceSearchV2Phase1Request,
)


class TestWhitespaceSearchV2Phase1Usecase:
    """
    テストクラス（特許ホワイトスペース探索 Ver.2 Phase1 Usecase）

    テスト内容:
    - Repository層に正しいパラメータを渡せているか
    - Repository層から返ってきたエンティティを正しくレスポンスに変換できるか
    - エラーハンドリングが適切か
    """

    @pytest.mark.asyncio
    async def test_execute_success(self) -> None:
        """
        正常系-有効なパラメータ

        Verifies that:
            - Repositoryに正しいパラメータを渡せていること
            - エンティティからレスポンスへの変換が正しく行われていること
        """

        # モックリポジトリを作成
        mock_repository = AsyncMock()
        mock_entity = WhitespaceSearchV2Phase1Entity(
            provisional_claims=[
                {
                    "claim_number": "1",
                    "claim_content": "テスト請求項1",
                    "claim_items": [
                        {
                            "item_number": "1",
                            "item_description": "構成要件1",
                        }
                    ],
                }
            ],
            patents=[
                {
                    "patent_number": "JP2024-123456",
                    "patent_title": "テスト特許",
                    "comparison_results": [
                        {
                            "claim_number": "1",
                            "claim_item_number": "1",
                            "judgment": "○",
                            "reference_location": "請求項1、段落[0010]",
                        }
                    ],
                }
            ],
            total_count=1,
        )
        mock_repository.search_and_analyze.return_value = mock_entity

        # Usecaseをインスタンス化
        usecase = WhitespaceSearchV2Phase1Usecase(repository=mock_repository)

        # モックプレゼンター
        mock_presenter = MagicMock()
        mock_presenter.request = WhitespaceSearchV2Phase1Request(
            provisional_claims=["テスト請求項1"],
            top=1000,
        )

        # 実行
        await usecase.execute(mock_presenter)

        # 検証1: Repositoryに正しいパラメータを渡せているか
        mock_repository.search_and_analyze.assert_called_once_with(
            provisional_claims=["テスト請求項1"],
            top=1000,
        )

        # 検証2: レスポンスが正しく構築されているか
        response = mock_presenter.response
        assert response.total_count == 1
        assert len(response.patents) == 1
        assert response.patents[0].patent_number == "JP2024-123456"
        assert response.patents[0].patent_title == "テスト特許"
        assert len(response.patents[0].comparison_results) == 1
        assert (
            response.patents[0].comparison_results[0].judgment == "○"
        )

    def test_request_validation_empty_claims(self) -> None:
        """
        異常系-空の請求項リスト（Pydanticバリデーション）

        Verifies that:
            - 空の請求項リストでPydanticバリデーションエラーが発生すること
        """

        # Pydanticバリデーションエラーが発生することを検証
        with pytest.raises(ValidationError) as exc_info:
            WhitespaceSearchV2Phase1Request(
                provisional_claims=[],
                top=1000,
            )

        assert "at least 1 item" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_execute_empty_result(self) -> None:
        """
        正常系-検索結果が空

        Verifies that:
            - 検索結果が空でも正しくレスポンスが構築されること
        """

        mock_repository = AsyncMock()
        mock_entity = WhitespaceSearchV2Phase1Entity(
            provisional_claims=[],
            patents=[],
            total_count=0,
        )
        mock_repository.search_and_analyze.return_value = mock_entity

        usecase = WhitespaceSearchV2Phase1Usecase(repository=mock_repository)

        mock_presenter = MagicMock()
        mock_presenter.request = WhitespaceSearchV2Phase1Request(
            provisional_claims=["存在しない技術の請求項"],
            top=1000,
        )

        await usecase.execute(mock_presenter)

        response = mock_presenter.response
        assert response.total_count == 0
        assert response.patents == []
