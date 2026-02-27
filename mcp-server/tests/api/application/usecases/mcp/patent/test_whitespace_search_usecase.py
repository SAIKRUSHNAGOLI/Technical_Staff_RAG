from unittest.mock import AsyncMock, MagicMock

import pytest
from pydantic import ValidationError

from app.api.application.usecases.mcp.patent import WhitespaceSearchUsecase
from app.api.domain.entities.patent import (
    SimilarPatentEntity,
    WhitespaceSearchEntity,
)
from app.api.presentation.request.mcp.patent import WhitespaceSearchRequest
from app.api.presentation.response.mcp.patent.schema import SimilarPatentSchema


class TestWhitespaceSearchUsecase:
    """
    テストクラス（特許ホワイトスペース探索ツール）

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
            - Repositoryに正しいパラメータ（結合された請求項、取得件数）を渡せていること
            - エンティティからレスポンスへの変換が正しく行われていること
        """

        # モックリポジトリを作成
        mock_repository = AsyncMock()
        mock_entity = WhitespaceSearchEntity(
            patents=[
                SimilarPatentEntity(
                    patent_number="JP2024-123456",
                    title="AI搭載の自動運転システム",
                    summary="人工知能を活用した高精度な自動運転制御システム",
                    claims="【請求項1】画像認識モジュールと...",
                    similarity_score=0.89,
                ),
                SimilarPatentEntity(
                    patent_number="JP2024-234567",
                    title="深層学習による物体検出装置",
                    summary="深層学習を用いた物体検出技術",
                    claims="【請求項1】ニューラルネットワークを用いた...",
                    similarity_score=0.75,
                ),
            ],
            total_count=2,
        )
        mock_repository.search_similar_patents.return_value = mock_entity

        # Usecaseをインスタンス化
        usecase = WhitespaceSearchUsecase(repository=mock_repository)

        # モックプレゼンター
        mock_presenter = MagicMock()
        mock_presenter.request = WhitespaceSearchRequest(
            provisional_claims=[
                "【請求項1】画像認識技術を用いた自動運転システム",
                "【請求項2】前記画像認識技術は、深層学習モデルを使用し",
            ],
            top=1000,
            # enable_rerankingはデフォルトでTrue
        )

        # 実行
        await usecase.execute(mock_presenter)

        # 検証1: Repositoryに正しいパラメータを渡せているか
        expected_combined_claims = (
            "【請求項1】画像認識技術を用いた自動運転システム\n\n"
            "【請求項2】前記画像認識技術は、深層学習モデルを使用し"
        )
        mock_repository.search_similar_patents.assert_called_once_with(
            combined_claims=expected_combined_claims,
            top=1000,
            enable_reranking=True,  # デフォルト値
            reranking_count=100,  # デフォルト値
            reranking_batch_size=20,  # デフォルト値
        )

        # 検証2: レスポンスが正しく構築されているか
        response = mock_presenter.response
        assert response.total_count == 2
        assert len(response.patents) == 2
        assert isinstance(response.patents[0], SimilarPatentSchema)
        assert response.patents[0].patent_number == "JP2024-123456"
        assert response.patents[0].title == "AI搭載の自動運転システム"
        assert response.patents[0].similarity_score == 0.89
        assert response.patents[1].patent_number == "JP2024-234567"
        assert response.patents[1].similarity_score == 0.75

    @pytest.mark.asyncio
    async def test_execute_with_reranking(self) -> None:
        """
        正常系-再ランキングあり

        Verifies that:
            - 再ランキングパラメータが正しく渡されること
        """

        mock_repository = AsyncMock()
        mock_entity = WhitespaceSearchEntity(
            patents=[
                SimilarPatentEntity(
                    patent_number="JP2024-999999",
                    title="テスト特許",
                    summary="テスト要約",
                    claims="テスト請求項",
                    similarity_score=0.95,
                ),
            ],
            total_count=1,
        )
        mock_repository.search_similar_patents.return_value = mock_entity

        usecase = WhitespaceSearchUsecase(repository=mock_repository)

        mock_presenter = MagicMock()
        mock_presenter.request = WhitespaceSearchRequest(
            provisional_claims=["テスト請求項"],
            top=500,
            enable_reranking=True,
            reranking_count=50,
            reranking_batch_size=10,
        )

        await usecase.execute(mock_presenter)

        # 検証: 再ランキングパラメータが正しく渡されているか
        mock_repository.search_similar_patents.assert_called_once_with(
            combined_claims="テスト請求項",
            top=500,
            enable_reranking=True,
            reranking_count=50,
            reranking_batch_size=10,
        )

        response = mock_presenter.response
        assert response.total_count == 1
        assert response.patents[0].similarity_score == 0.95

    def test_request_validation_empty_claims(self) -> None:
        """
        異常系-空の請求項リスト（Pydanticバリデーション）

        Verifies that:
            - 空の請求項リストでPydanticバリデーションエラーが発生すること
        Note:
            - Pydanticのバリデーションで弾かれるため、Usecaseには到達しない
        """

        # Pydanticバリデーションエラーが発生することを検証
        with pytest.raises(ValidationError) as exc_info:
            WhitespaceSearchRequest(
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
        mock_entity = WhitespaceSearchEntity(
            patents=[],
            total_count=0,
        )
        mock_repository.search_similar_patents.return_value = mock_entity

        usecase = WhitespaceSearchUsecase(repository=mock_repository)

        mock_presenter = MagicMock()
        mock_presenter.request = WhitespaceSearchRequest(
            provisional_claims=["存在しない技術の請求項"],
            top=1000,
        )

        await usecase.execute(mock_presenter)

        response = mock_presenter.response
        assert response.total_count == 0
        assert response.patents == []

    @pytest.mark.asyncio
    async def test_execute_single_claim(self) -> None:
        """
        正常系-単一の請求項

        Verifies that:
            - 単一の請求項でも正しく処理されること
        """

        mock_repository = AsyncMock()
        mock_entity = WhitespaceSearchEntity(
            patents=[
                SimilarPatentEntity(
                    patent_number="JP2024-111111",
                    title="単一請求項特許",
                    summary="単一請求項のテスト",
                    claims="【請求項1】単一請求項",
                    similarity_score=0.80,
                ),
            ],
            total_count=1,
        )
        mock_repository.search_similar_patents.return_value = mock_entity

        usecase = WhitespaceSearchUsecase(repository=mock_repository)

        mock_presenter = MagicMock()
        mock_presenter.request = WhitespaceSearchRequest(
            provisional_claims=["単一の請求項"],
            top=1000,
        )

        await usecase.execute(mock_presenter)

        # 検証: 単一請求項でも結合処理が正しく行われること
        mock_repository.search_similar_patents.assert_called_once()
        args = mock_repository.search_similar_patents.call_args[1]
        assert args["combined_claims"] == "単一の請求項"

        response = mock_presenter.response
        assert response.total_count == 1
        assert len(response.patents) == 1

    @pytest.mark.asyncio
    async def test_execute_multiple_claims_combination(self) -> None:
        """
        正常系-複数請求項の結合

        Verifies that:
            - 複数の請求項が改行で正しく結合されること
        """

        mock_repository = AsyncMock()
        mock_entity = WhitespaceSearchEntity(patents=[], total_count=0)
        mock_repository.search_similar_patents.return_value = mock_entity

        usecase = WhitespaceSearchUsecase(repository=mock_repository)

        mock_presenter = MagicMock()
        mock_presenter.request = WhitespaceSearchRequest(
            provisional_claims=[
                "請求項A",
                "請求項B",
                "請求項C",
            ],
            top=1000,
        )

        await usecase.execute(mock_presenter)

        # 検証: 改行で結合されていること
        expected_combined = "請求項A\n\n請求項B\n\n請求項C"
        args = mock_repository.search_similar_patents.call_args[1]
        assert args["combined_claims"] == expected_combined
