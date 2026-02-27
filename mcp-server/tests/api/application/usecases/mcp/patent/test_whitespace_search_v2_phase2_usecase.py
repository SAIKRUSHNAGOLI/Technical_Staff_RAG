from unittest.mock import AsyncMock, MagicMock

import pytest
from pydantic import ValidationError

from app.api.application.usecases.mcp.patent import (
    WhitespaceSearchV2Phase2Usecase,
)
from app.api.domain.entities.patent.whitespace import (
    WhitespaceSearchV2Phase2Entity,
)
from app.api.presentation.request.mcp.patent import (
    WhitespaceSearchV2Phase2Request,
)


class TestWhitespaceSearchV2Phase2Usecase:
    """
    テストクラス（特許ホワイトスペース探索 Ver.2 Phase2 Usecase）

    テスト内容:
    - Repository層に正しいパラメータを渡せているか
    - Repository層から返ってきたエンティティを正しくレスポンスに変換できるか
    - Step1比較表のバリデーションが適切か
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
        mock_entity = WhitespaceSearchV2Phase2Entity(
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
                            "score": 100,
                            "reference_location": "請求項1、段落[0010]",
                            "rationale": "テスト根拠",
                        }
                    ],
                }
            ],
            total_count=1,
            match_count=1,
            uncertain_count=0,
            mismatch_count=0,
        )
        mock_repository.analyze_detailed.return_value = mock_entity

        # Usecaseをインスタンス化
        usecase = WhitespaceSearchV2Phase2Usecase(repository=mock_repository)

        # モックプレゼンター
        mock_presenter = MagicMock()
        step1_comparison_table = {
            "provisional_claims": [],
            "patents": [],
            "total_count": 0,
        }
        mock_presenter.request = WhitespaceSearchV2Phase2Request(
            provisional_claims=["テスト請求項1"],
            target_patent_numbers=["JP2024-123456"],
            step1_comparison_table=step1_comparison_table,
            temperature=0.1,
        )

        # 実行
        await usecase.execute(mock_presenter)

        # 検証1: Repositoryに正しいパラメータを渡せているか
        mock_repository.analyze_detailed.assert_called_once()
        call_args = mock_repository.analyze_detailed.call_args[1]
        assert call_args["provisional_claims"] == ["テスト請求項1"]
        assert call_args["target_patent_numbers"] == ["JP2024-123456"]
        assert call_args["step1_comparison_table"] == step1_comparison_table
        assert call_args["temperature"] == 0.1

        # 検証2: レスポンスが正しく構築されているか
        response = mock_presenter.response
        assert response.total_count == 1
        assert len(response.patents) == 1
        assert response.patents[0].patent_number == "JP2024-123456"
        assert response.patents[0].patent_title == "テスト特許"
        assert len(response.patents[0].comparison_results) == 1
        assert response.patents[0].comparison_results[0].judgment == "○"
        assert response.patents[0].comparison_results[0].score == 100

    def test_request_validation_empty_claims(self) -> None:
        """
        異常系-空の請求項リスト（Pydanticバリデーション）

        Verifies that:
            - 空の請求項リストでPydanticバリデーションエラーが発生すること
        """

        step1_comparison_table = {
            "provisional_claims": [],
            "patents": [],
            "total_count": 0,
        }

        # Pydanticバリデーションエラーが発生することを検証
        with pytest.raises(ValidationError) as exc_info:
            WhitespaceSearchV2Phase2Request(
                provisional_claims=[],
                target_patent_numbers=["JP2024-123456"],
                step1_comparison_table=step1_comparison_table,
            )

        assert "at least 1 item" in str(exc_info.value)

    def test_request_validation_empty_patent_numbers(self) -> None:
        """
        異常系-空の特許番号リスト（Pydanticバリデーション）

        Verifies that:
            - 空の特許番号リストでPydanticバリデーションエラーが発生すること
        """

        step1_comparison_table = {
            "provisional_claims": [],
            "patents": [],
            "total_count": 0,
        }

        # Pydanticバリデーションエラーが発生することを検証
        with pytest.raises(ValidationError) as exc_info:
            WhitespaceSearchV2Phase2Request(
                provisional_claims=["テスト請求項"],
                target_patent_numbers=[],
                step1_comparison_table=step1_comparison_table,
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
        mock_entity = WhitespaceSearchV2Phase2Entity(
            provisional_claims=[],
            patents=[],
            total_count=0,
            match_count=0,
            uncertain_count=0,
            mismatch_count=0,
        )
        mock_repository.analyze_detailed.return_value = mock_entity

        usecase = WhitespaceSearchV2Phase2Usecase(repository=mock_repository)

        mock_presenter = MagicMock()
        step1_comparison_table = {
            "provisional_claims": [],
            "patents": [],
            "total_count": 0,
        }
        mock_presenter.request = WhitespaceSearchV2Phase2Request(
            provisional_claims=["テスト請求項"],
            target_patent_numbers=["JP2024-999999"],
            step1_comparison_table=step1_comparison_table,
        )

        await usecase.execute(mock_presenter)

        response = mock_presenter.response
        assert response.total_count == 0
        assert response.patents == []
        assert response.match_count == 0
        assert response.uncertain_count == 0
        assert response.mismatch_count == 0
