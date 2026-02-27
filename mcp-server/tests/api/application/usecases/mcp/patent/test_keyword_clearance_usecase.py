from unittest.mock import AsyncMock, MagicMock

import pytest

from app.api.application.usecases.mcp.patent import KeywordClearanceUsecase
from app.api.presentation.request.mcp.patent import KeywordClearanceRequest
from app.core.exceptions import BadRequestException


class TestKeywordClearanceUsecase:
    """
    テストクラス（キーワード特許クリアランス分析ツール）

    テスト内容:
    - Repository層に正しいパラメータを渡せているか
    - Repository層から返ってきた結果を正しくレスポンスに変換できるか
    - バリデーションが適切か
    - エラーハンドリングが適切か
    """

    @pytest.mark.asyncio
    async def test_execute_success(self) -> None:
        """
        正常系-有効なパラメータ

        Verifies that:
            - Repositoryに正しいパラメータ（発明製品の説明、キーワード、対象特許番号、temperature）を渡せていること
            - レスポンスが正しく構築されていること
        """

        # モックリポジトリを作成
        mock_repository = AsyncMock()
        mock_repository.analyze_keyword_clearance.return_value = {
            "summary_table": [
                {
                    "patent_number": "JP2021-123456",
                    "patent_code": "JP2021123456A",
                    "patent_title": "テスト特許1",
                    "overall_judgment": "○",
                    "judgment_reason": "一致可能性あり",
                    "matched_keywords": ["ベースキーワード"],
                    "matched_locations": ["請求項1"],
                    "google_patents_url": "https://patents.google.com/patent/JP2021123456",
                    "importance_score": 0.8,
                }
            ],
            "claim_evaluations": [],
            "total_patents": 2,
            "match_count": 1,
            "uncertain_count": 0,
            "mismatch_count": 1,
        }

        usecase = KeywordClearanceUsecase(repository=mock_repository)

        # モックプレゼンター
        mock_presenter = MagicMock()
        invention_claims = "発明製品の説明テキスト"
        keywords = [
            {
                "title": "記載名1",
                "category": "MOLECULAR_STRUCTURE",
                "keyword": {
                    "base": "ベースキーワード",
                    "top_concept": ["上位概念1"],
                    "bottom_concept": ["下位概念1"],
                    "synonym": ["同義語1"],
                },
                "importance": 0.8,
            }
        ]
        target_patent_numbers = ["JP2021-123456", "JP2020-987654"]

        mock_presenter.request = KeywordClearanceRequest(
            invention_claims=invention_claims,
            keywords=keywords,
            target_patent_numbers=target_patent_numbers,
            temperature=0.1,
        )

        # 実行
        await usecase.execute(mock_presenter)

        # 検証1: Repositoryに正しいパラメータを渡せているか
        # 注意: keywordsはPydanticモデル（KeywordClearanceSchema）のリストとして渡される
        call_args = mock_repository.analyze_keyword_clearance.call_args
        assert call_args.kwargs["invention_claims"] == invention_claims
        assert call_args.kwargs["target_patent_numbers"] == target_patent_numbers
        assert call_args.kwargs["temperature"] == 0.1
        assert call_args.kwargs["use_latest_analysis"] == False
        # keywordsはPydanticモデルのリストとして渡されることを確認
        assert len(call_args.kwargs["keywords"]) == len(keywords)
        assert call_args.kwargs["keywords"][0].title == keywords[0]["title"]
        assert call_args.kwargs["keywords"][0].category == keywords[0]["category"]

        # 検証2: レスポンスが正しく構築されているか
        response = mock_presenter.response
        assert response.total_patents == 2
        assert response.match_count == 1
        assert response.uncertain_count == 0
        assert response.mismatch_count == 1

        # 検証2.5: summary_tableが正しく構築されているか
        assert len(response.summary_table) == 1
        assert response.summary_table[0].patent_number == "JP2021-123456"
        assert response.summary_table[0].overall_judgment == "○"
        assert response.summary_table[0].importance_score == 0.8

    @pytest.mark.asyncio
    async def test_execute_with_empty_invention_claims(self) -> None:
        """
        異常系-発明製品の説明が空白文字のみ

        Verifies that:
            - BadRequestExceptionが発生すること
        """
        mock_repository = AsyncMock()
        usecase = KeywordClearanceUsecase(repository=mock_repository)

        mock_presenter = MagicMock()
        # Pydanticのバリデーションを通過する最小長（10文字）を満たしつつ、strip()で空になるケース
        mock_presenter.request = KeywordClearanceRequest(
            invention_claims="          ",  # 10文字の空白文字
            keywords=[
                {
                    "title": "記載名1",
                    "category": "MOLECULAR_STRUCTURE",
                    "keyword": {
                        "base": "ベースキーワード",
                        "top_concept": [],
                        "bottom_concept": [],
                        "synonym": [],
                    },
                    "importance": 0.8,
                }
            ],
            target_patent_numbers=["JP2021-123456"],
            temperature=0.1,
        )

        with pytest.raises(BadRequestException) as exc_info:
            await usecase.execute(mock_presenter)

        assert "発明製品の説明が空です" in str(exc_info.value)
        mock_repository.analyze_keyword_clearance.assert_not_called()

    # test_execute_with_empty_target_patent_numbers テストを削除
    # 理由: ベクトル検索モードでは、target_patent_numbersが空（NoneまたはN）の場合、
    # Repository層で自動的にベクトル検索を実行する仕様に変更したため、
    # 空リストのバリデーションは不要になった

    @pytest.mark.asyncio
    async def test_execute_with_empty_keywords(self) -> None:
        """
        異常系-キーワード情報が空

        Verifies that:
            - Pydanticのバリデーションエラーが発生すること
        """
        # Pydanticのバリデーションが先に実行されるため、空のリストでリクエストを作成できない
        # このテストは、Pydanticのバリデーションが正しく動作することを確認する
        with pytest.raises(Exception) as exc_info:
            KeywordClearanceRequest(
                invention_claims="発明製品の説明テキスト",
                keywords=[],
                target_patent_numbers=["JP2021-123456"],
                temperature=0.1,
            )

        # Pydanticのバリデーションエラーが発生することを確認
        assert "keywords" in str(exc_info.value).lower() or "too_short" in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_execute_with_use_latest_analysis(self) -> None:
        """
        正常系-use_latest_analysis=True

        Verifies that:
            - use_latest_analysis=TrueがRepositoryに正しく渡されること
        """
        mock_repository = AsyncMock()
        mock_repository.analyze_keyword_clearance.return_value = {
            "summary_table": [],
            "claim_evaluations": [],
            "total_patents": 0,
            "match_count": 0,
            "uncertain_count": 0,
            "mismatch_count": 0,
        }

        usecase = KeywordClearanceUsecase(repository=mock_repository)

        mock_presenter = MagicMock()
        mock_presenter.request = KeywordClearanceRequest(
            invention_claims="発明製品の説明テキスト",
            keywords=[
                {
                    "title": "記載名1",
                    "category": "MOLECULAR_STRUCTURE",
                    "keyword": {
                        "base": "ベースキーワード",
                        "top_concept": [],
                        "bottom_concept": [],
                        "synonym": [],
                    },
                    "importance": 0.8,
                }
            ],
            target_patent_numbers=["JP2021-123456"],
            temperature=0.1,
            use_latest_analysis=True,
        )

        await usecase.execute(mock_presenter)

        # 検証: Repositoryが呼ばれたことを確認
        assert mock_repository.analyze_keyword_clearance.call_count == 1
        call_args = mock_repository.analyze_keyword_clearance.call_args
        assert call_args.kwargs["invention_claims"] == "発明製品の説明テキスト"
        assert call_args.kwargs["target_patent_numbers"] == ["JP2021-123456"]
        assert call_args.kwargs["temperature"] == 0.1
        assert call_args.kwargs["use_latest_analysis"] == True
        # keywordsはPydanticモデルのリストとして渡される
        assert len(call_args.kwargs["keywords"]) == len(mock_presenter.request.keywords)
