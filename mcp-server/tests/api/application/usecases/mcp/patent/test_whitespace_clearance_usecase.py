from unittest.mock import AsyncMock, MagicMock

import pytest
from pydantic_core import ValidationError

from app.api.application.usecases.mcp.patent import WhitespaceClearanceUsecase
from app.api.domain.entities.patent import (
    ClaimDetailEntity,
    ComparisonTableEntity,
    NoveltyItemEntity,
    NoveltyResultEntity,
)
from app.api.presentation.request.mcp.patent import WhitespaceClearanceRequest
from app.core.exceptions import BadRequestException


class TestWhitespaceClearanceUsecase:
    """
    テストクラス（ホワイトスペース / クリアランス分析ツール）

    テスト内容:
    - 仮請求項リストが正しく結合されているか
    - Repository層に正しいパラメータを渡せているか
    - Repository層から返ってきたエンティティを正しくレスポンスに変換できるか
    - エラーハンドリングが適切か
    """

    @pytest.mark.asyncio
    async def test_execute_success(self) -> None:
        """
        正常系-有効なパラメータ

        Verifies that:
            - 仮請求項リストが正しく結合されていること
            - Repositoryに正しいパラメータ（結合された請求項、対象特許番号、temperature）を渡せていること
            - エンティティからレスポンスへの変換が正しく行われていること
        """

        # モックリポジトリを作成
        mock_repository = AsyncMock()
        mock_entity = NoveltyResultEntity(
            items=[
                NoveltyItemEntity(
                    patent_number="特開2021-123456",
                    patent_code="JP2021123456A",
                    patent_title="高効率エネルギー変換装置",
                    novelty_score=85,
                    summary="仮請求項の構成要素に新規性があり、ホワイトスペース領域として有望。",
                    google_patents_url="https://patents.google.com/patent/JP2021123456",
                    comparison_tables=[
                        ComparisonTableEntity(
                            comparison_id="550e8400-e29b-41d4-a716-446655440000",
                            patent_number="特開2021-123456",
                            patent_title="高効率エネルギー変換装置",
                            claim_details=[
                                ClaimDetailEntity(
                                    claim_item="請求項1",
                                    claim_number="1",
                                    claim_content="センサーと処理部を備える装置",
                                    product_match="△",
                                    match_score=90,
                                    rationale="構成要素が完全に一致",
                                ),
                            ],
                            overall_judgment="一致",
                        ),
                    ],
                ),
            ],
            total_patents=1,
            high_novelty_count=1,
            low_novelty_count=0,
        )
        mock_repository.analyze_patent_clearance.return_value = mock_entity
        mock_repository.fetch_claim_details.return_value = []

        # Usecaseをインスタンス化
        usecase = WhitespaceClearanceUsecase(repository=mock_repository)

        # モックプレゼンター
        mock_presenter = MagicMock()
        provisional_claims = [
            "電子機器において、ユーザーの生体情報を取得するセンサーと、",
            "前記センサーから取得した生体情報を解析する処理部と、",
            "を備える装置。",
        ]
        target_patent_numbers = ["JP2021-123456"]

        mock_presenter.request = WhitespaceClearanceRequest(
            provisional_claims=provisional_claims,
            target_patent_numbers=target_patent_numbers,
            temperature=0.1,
        )

        # 実行
        await usecase.execute(mock_presenter)

        # 検証1: Repositoryに正しいパラメータを渡せているか
        # 仮請求項リストが改行で結合されていることを確認
        expected_combined_claims = "\n".join(provisional_claims)
        mock_repository.analyze_patent_clearance.assert_called_once_with(
            invention_claims=expected_combined_claims,
            target_patent_numbers=target_patent_numbers,
            temperature=0.1,
            use_latest_analysis=False,
        )

        # 検証2: レスポンスが正しく構築されているか
        response = mock_presenter.response
        assert response.total_patents == 1
        assert response.high_novelty_count == 1

        # 検証3: itemsが正しく構築されているか
        assert len(response.items) == 1
        assert response.items[0].patent_number == "特開2021-123456"
        assert response.items[0].novelty_score == 85

    @pytest.mark.asyncio
    async def test_execute_multiple_provisional_claims(self) -> None:
        """
        正常系-複数の仮請求項

        Verifies that:
            - 複数の仮請求項が正しく結合されること
        """

        mock_repository = AsyncMock()
        mock_entity = NoveltyResultEntity(
            items=[],
            total_patents=0,
            high_novelty_count=0,
            low_novelty_count=0,
        )
        mock_repository.analyze_patent_clearance.return_value = mock_entity

        usecase = WhitespaceClearanceUsecase(repository=mock_repository)

        mock_presenter = MagicMock()
        provisional_claims = [
            "請求項の第1部分",
            "請求項の第2部分",
            "請求項の第3部分",
        ]

        mock_presenter.request = WhitespaceClearanceRequest(
            provisional_claims=provisional_claims,
            target_patent_numbers=["JP2021-111111"],
            temperature=0.2,
        )

        await usecase.execute(mock_presenter)

        # 仮請求項が改行で結合されていることを確認
        call_args = mock_repository.analyze_patent_clearance.call_args
        combined = call_args.kwargs["invention_claims"]
        assert combined == "請求項の第1部分\n請求項の第2部分\n請求項の第3部分"

    @pytest.mark.asyncio
    async def test_execute_single_provisional_claim(self) -> None:
        """
        正常系-単一の仮請求項

        Verifies that:
            - 単一の仮請求項でも正しく処理されること
        """

        mock_repository = AsyncMock()
        mock_entity = NoveltyResultEntity(
            items=[
                NoveltyItemEntity(
                    patent_number="特開2021-222222",
                    patent_code="JP2021222222A",
                    patent_title="テスト特許",
                    novelty_score=50,
                    summary="中程度のリスク",
                    google_patents_url="https://patents.google.com/patent/JP2021222222",
                    comparison_tables=[],
                ),
            ],
            total_patents=1,
            high_novelty_count=0,
            low_novelty_count=0,
        )
        mock_repository.analyze_patent_clearance.return_value = mock_entity
        mock_repository.fetch_claim_details.return_value = []

        usecase = WhitespaceClearanceUsecase(repository=mock_repository)

        mock_presenter = MagicMock()
        provisional_claims = ["単一の仮請求項テストです。"]

        mock_presenter.request = WhitespaceClearanceRequest(
            provisional_claims=provisional_claims,
            target_patent_numbers=["JP2021-222222"],
            temperature=0.1,
        )

        await usecase.execute(mock_presenter)

        # 単一の請求項でも正しく処理されること
        call_args = mock_repository.analyze_patent_clearance.call_args
        assert call_args.kwargs["invention_claims"] == "単一の仮請求項テストです。"

        response = mock_presenter.response
        assert response.total_patents == 1

    @pytest.mark.asyncio
    async def test_execute_empty_provisional_claims(self) -> None:
        """
        異常系-空の仮請求項リスト

        Verifies that:
            - 空の仮請求項リストでPydantic ValidationErrorが発生すること
        """
        # Pydanticのバリデーションエラーが発生することを検証
        with pytest.raises(ValidationError) as exc_info:
            WhitespaceClearanceRequest(
                provisional_claims=[],  # 空リスト（バリデーションエラー）
                target_patent_numbers=["JP2021-123456"],
                temperature=0.1,
            )

        # バリデーションエラーが正しく発生したことを確認
        assert "provisional_claims" in str(exc_info.value)
        assert "at least 1 item" in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_execute_empty_target_patents(self) -> None:
        """
        異常系-空の対象特許番号リスト

        Verifies that:
            - 空の対象特許番号リストでPydantic ValidationErrorが発生すること
        """
        # Pydanticのバリデーションエラーが発生することを検証
        with pytest.raises(ValidationError) as exc_info:
            WhitespaceClearanceRequest(
                provisional_claims=["テスト請求項"],
                target_patent_numbers=[],  # 空リスト（バリデーションエラー）
                temperature=0.1,
            )

        # バリデーションエラーが正しく発生したことを確認
        assert "target_patent_numbers" in str(exc_info.value)
        assert "at least 1 item" in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_execute_whitespace_only_provisional_claims(self) -> None:
        """
        異常系-空白のみの仮請求項

        Verifies that:
            - 空白のみの仮請求項でBadRequestExceptionが発生すること
            - Repositoryが呼ばれないこと
        """

        mock_repository = AsyncMock()
        usecase = WhitespaceClearanceUsecase(repository=mock_repository)

        mock_presenter = MagicMock()
        mock_presenter.request = WhitespaceClearanceRequest(
            provisional_claims=["   ", "  ", "\n"],  # 空白のみ
            target_patent_numbers=["JP2021-123456"],
            temperature=0.1,
        )

        with pytest.raises(BadRequestException) as exc_info:
            await usecase.execute(mock_presenter)

        assert "仮請求項の内容が空です" in str(exc_info.value.message)

        # Repositoryは呼ばれないこと
        mock_repository.analyze_patent_clearance.assert_not_called()

    @pytest.mark.asyncio
    async def test_execute_with_multiple_patents(self) -> None:
        """
        正常系-複数の対象特許

        Verifies that:
            - 複数の特許が正しく処理されること
            - high_novelty_countが正しく計算されること
        """

        mock_repository = AsyncMock()
        mock_entity = NoveltyResultEntity(
            items=[
                NoveltyItemEntity(
                    patent_number="特開2021-111111",
                    patent_code="JP2021111111A",
                    patent_title="特許1",
                    novelty_score=90,
                    summary="高リスク1",
                    google_patents_url="https://patents.google.com/patent/JP2021111111",
                    comparison_tables=[],
                ),
                NoveltyItemEntity(
                    patent_number="特開2021-222222",
                    patent_code="JP2021222222A",
                    patent_title="特許2",
                    novelty_score=75,
                    summary="高リスク2",
                    google_patents_url="https://patents.google.com/patent/JP2021222222",
                    comparison_tables=[],
                ),
                NoveltyItemEntity(
                    patent_number="特開2021-333333",
                    patent_code="JP2021333333A",
                    patent_title="特許3",
                    novelty_score=30,
                    summary="低リスク",
                    google_patents_url="https://patents.google.com/patent/JP2021333333",
                    comparison_tables=[],
                ),
            ],
            total_patents=3,
            high_novelty_count=2,  # スコア70以上が2件
            low_novelty_count=1,  # スコア30未満が1件
        )
        mock_repository.analyze_patent_clearance.return_value = mock_entity
        mock_repository.fetch_claim_details.return_value = []

        usecase = WhitespaceClearanceUsecase(repository=mock_repository)

        mock_presenter = MagicMock()
        mock_presenter.request = WhitespaceClearanceRequest(
            provisional_claims=["複数特許テスト用の請求項です。"],
            target_patent_numbers=["JP2021-111111", "JP2021-222222", "JP2021-333333"],
            temperature=0.15,
        )

        await usecase.execute(mock_presenter)

        response = mock_presenter.response
        assert response.total_patents == 3
        assert response.high_novelty_count == 2

    @pytest.mark.asyncio
    async def test_execute_comparison_tables_format(self) -> None:
        """
        正常系-対比表形式の正確性

        Verifies that:
            - comparison_tablesが正しく構築されること
            - 対比表の構造が正しいこと
        """

        mock_repository = AsyncMock()
        mock_entity = NoveltyResultEntity(
            items=[
                NoveltyItemEntity(
                    patent_number="特開2021-999999",
                    patent_code="JP2021999999A",
                    patent_title="対比表テスト特許",
                    novelty_score=65,
                    summary="対比表確認用のテストデータ",
                    google_patents_url="https://patents.google.com/patent/JP2021999999",
                    comparison_tables=[
                        ComparisonTableEntity(
                            comparison_id="test-uuid-999",
                            patent_number="特開2021-999999",
                            patent_title="対比表テスト特許",
                            claim_details=[
                                ClaimDetailEntity(
                                    claim_item="請求項1",
                                    claim_number="1",
                                    claim_content="テスト請求項の内容",
                                    product_match="△",
                                    match_score=75,
                                    rationale="テスト根拠",
                                ),
                            ],
                            overall_judgment="不一致",
                        ),
                    ],
                ),
            ],
            total_patents=1,
            high_novelty_count=0,
            low_novelty_count=0,
        )
        mock_repository.analyze_patent_clearance.return_value = mock_entity
        mock_repository.fetch_claim_details.return_value = []

        usecase = WhitespaceClearanceUsecase(repository=mock_repository)

        mock_presenter = MagicMock()
        mock_presenter.request = WhitespaceClearanceRequest(
            provisional_claims=["対比表テスト用の請求項です。"],
            target_patent_numbers=["JP2021-999999"],
            temperature=0.1,
        )

        await usecase.execute(mock_presenter)

        # 対比表の検証
        response = mock_presenter.response
        assert len(response.items) == 1
        assert response.items[0].patent_number == "特開2021-999999"
        assert response.items[0].novelty_score == 65
        assert len(response.items[0].comparison_tables) == 1
        # UUIDが生成されていることを確認（空でないこと）
        assert response.items[0].comparison_tables[0].comparison_id != ""
        assert response.items[0].comparison_tables[0].patent_number == "特開2021-999999"
        assert response.items[0].comparison_tables[0].overall_judgment == "不一致"

    @pytest.mark.asyncio
    async def test_execute_claim_number_extraction(self) -> None:
        """
        正常系-請求項番号の抽出

        Verifies that:
            - 請求項番号が正しく抽出されること
        """

        mock_repository = AsyncMock()
        mock_entity = NoveltyResultEntity(
            items=[
                NoveltyItemEntity(
                    patent_number="特開2021-777777",
                    patent_code="JP2021777777A",
                    patent_title="番号抽出テスト特許",
                    novelty_score=70,
                    summary="テスト",
                    google_patents_url="https://patents.google.com/patent/JP2021777777",
                    comparison_tables=[
                        ComparisonTableEntity(
                            comparison_id="test-uuid-777",
                            patent_number="特開2021-777777",
                            patent_title="番号抽出テスト特許",
                            claim_details=[
                                ClaimDetailEntity(
                                    claim_item="請求項123",
                                    claim_number="123",
                                    claim_content="テスト内容",
                                    product_match="○",
                                    match_score=100,
                                    rationale="テスト",
                                ),
                            ],
                            overall_judgment="一致",
                        ),
                    ],
                ),
            ],
            total_patents=1,
            high_novelty_count=1,
            low_novelty_count=0,
        )
        mock_repository.analyze_patent_clearance.return_value = mock_entity
        mock_repository.fetch_claim_details.return_value = []

        usecase = WhitespaceClearanceUsecase(repository=mock_repository)

        mock_presenter = MagicMock()
        mock_presenter.request = WhitespaceClearanceRequest(
            provisional_claims=["番号抽出テスト"],
            target_patent_numbers=["JP2021-777777"],
            temperature=0.1,
        )

        await usecase.execute(mock_presenter)

        # 請求項番号が正しく抽出されていること
        response = mock_presenter.response
        claim_detail = response.items[0].comparison_tables[0].claim_details[0]
        assert claim_detail.claim_number == "123"  # "請求項123" から "123" を抽出
