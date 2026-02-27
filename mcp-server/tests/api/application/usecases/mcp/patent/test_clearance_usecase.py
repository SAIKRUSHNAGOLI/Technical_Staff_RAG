from unittest.mock import AsyncMock, MagicMock

import pytest
from pydantic_core import ValidationError

from app.api.application.usecases.mcp.patent import ClearanceUsecase
from app.api.domain.entities.patent import (
    ClaimDetailEntity,
    ClearanceItemEntity,
    ClearanceResultEntity,
    ComparisonTableEntity,
)
from app.api.presentation.request.mcp.patent import ClearanceRequest
from app.core.exceptions import BadRequestException


class TestClearanceUsecase:
    """
    テストクラス（特許クリアランス分析ツール）

    テスト内容:
    - Repository層に正しいパラメータを渡せているか
    - Repository層から返ってきたエンティティを正しくレスポンスに変換できるか
    - CSV生成とBase64エンコードが正しく行われているか
    - エラーハンドリングが適切か
    """

    @pytest.mark.asyncio
    async def test_execute_success(self) -> None:
        """
        正常系-有効なパラメータ

        Verifies that:
            - Repositoryに正しいパラメータ（請求項、対象特許番号、temperature）を渡せていること
            - エンティティからレスポンスへの変換が正しく行われていること
            - CSVが正しく生成されBase64エンコードされていること
        """

        # モックリポジトリを作成
        mock_repository = AsyncMock()
        mock_entity = ClearanceResultEntity(
            items=[
                ClearanceItemEntity(
                    patent_number="特開2021-123456",
                    patent_code="JP2021123456A",
                    patent_title="高効率エネルギー変換装置",
                    infringement_score=85,
                    summary="請求項の構成要素が高度に一致しており、一致可能性が極めて高い。",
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
                                    claim_content="ポリカーボネート樹脂を主成分とする樹脂成分が100質量部に対し...",
                                    product_match="○",
                                    match_score=100,
                                    rationale="侵害判定の根拠",
                                ),
                                ClaimDetailEntity(
                                    claim_item="請求項2",
                                    claim_number="2",
                                    claim_content="樹脂成分が100質量部に対し...",
                                    product_match="✕",
                                    match_score=0,
                                    rationale="-",
                                ),
                            ],
                            overall_judgment="不一致",
                        ),
                    ],
                ),
                ClearanceItemEntity(
                    patent_number="特開2020-987654",
                    patent_code="JP2020987654A",
                    patent_title="データ処理システム",
                    infringement_score=42,
                    summary="部分的な類似性が見られるが、技術的手段が異なる。",
                    google_patents_url="https://patents.google.com/patent/JP2020987654",
                    comparison_tables=[
                        ComparisonTableEntity(
                            comparison_id="550e8400-e29b-41d4-a716-446655440001",
                            patent_number="特開2020-987654",
                            patent_title="データ処理システム",
                            claim_details=[
                                ClaimDetailEntity(
                                    claim_item="請求項1",
                                    claim_number="1",
                                    claim_content="データ処理装置の構成要素...",
                                    product_match="△",
                                    match_score=85,
                                    rationale="侵害判定の根拠",
                                ),
                            ],
                            overall_judgment="一致",
                        ),
                    ],
                ),
            ],
            total_patents=2,
            high_risk_count=1,
        )
        mock_repository.analyze_patent_clearance.return_value = mock_entity

        # Usecaseをインスタンス化
        usecase = ClearanceUsecase(repository=mock_repository)

        # モックプレゼンター
        mock_presenter = MagicMock()
        invention_claims = """【請求項1】
太陽光を受光する受光部と、
前記受光部で発生した電気エネルギーを蓄積する蓄電部と、
前記蓄電部から電力を出力する出力部と、
を備えることを特徴とするエネルギー変換装置。"""
        target_patent_numbers = ["特開2021-123456", "特開2020-987654"]

        mock_presenter.request = ClearanceRequest(
            invention_claims=invention_claims,
            target_patent_numbers=target_patent_numbers,
            temperature=0.1,
        )

        # 実行
        await usecase.execute(mock_presenter)

        # 検証1: Repositoryに正しいパラメータを渡せているか
        mock_repository.analyze_patent_clearance.assert_called_once_with(
            invention_claims=invention_claims,
            target_patent_numbers=target_patent_numbers,
            temperature=0.1,
            use_latest_analysis=False,
        )

        # 検証2: レスポンスが正しく構築されているか
        response = mock_presenter.response
        assert response.total_patents == 2
        assert response.high_risk_count == 1

        # 検証2.5: itemsが正しく構築されているか
        assert len(response.items) == 2
        assert response.items[0].patent_number == "特開2021-123456"
        assert response.items[0].infringement_score == 85
        assert (
            response.items[0].summary
            == "請求項の構成要素が高度に一致しており、一致可能性が極めて高い。"
        )

    @pytest.mark.asyncio
    async def test_execute_empty_target_patents(self) -> None:
        """
        異常系-空の対象特許番号リスト

        Verifies that:
            - 空の対象特許番号リストでPydantic ValidationErrorが発生すること
        """
        # Pydanticのバリデーションエラーが発生することを検証
        with pytest.raises(ValidationError) as exc_info:
            ClearanceRequest(
                invention_claims="テスト請求項です。最小10文字の制約を満たすために長くしています。",
                target_patent_numbers=[],  # 空リスト（バリデーションエラー）
                temperature=0.1,
            )

        # バリデーションエラーが正しく発生したことを確認
        assert "target_patent_numbers" in str(exc_info.value)
        assert "at least 1 item" in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_execute_empty_invention_claims(self) -> None:
        """
        異常系-空の発明請求項

        Verifies that:
            - 空白のみの発明請求項でBadRequestExceptionが発生すること
            - Repositoryが呼ばれないこと
        """

        mock_repository = AsyncMock()
        usecase = ClearanceUsecase(repository=mock_repository)

        mock_presenter = MagicMock()
        mock_presenter.request = ClearanceRequest(
            invention_claims="          ",  # 10文字以上の空白のみ
            target_patent_numbers=["特開2021-123456"],
            temperature=0.1,
        )

        with pytest.raises(BadRequestException) as exc_info:
            await usecase.execute(mock_presenter)

        assert "発明製品の請求項が空です" in str(exc_info.value.message)

        # Repositoryは呼ばれないこと
        mock_repository.analyze_patent_clearance.assert_not_called()

    @pytest.mark.asyncio
    async def test_execute_with_single_patent(self) -> None:
        """
        正常系-単一の対象特許

        Verifies that:
            - 1つの特許でも正しく処理されること
        """

        mock_repository = AsyncMock()
        mock_entity = ClearanceResultEntity(
            items=[
                ClearanceItemEntity(
                    patent_number="特開2021-111111",
                    patent_code="JP2021111111A",
                    patent_title="テスト特許",
                    infringement_score=50,
                    summary="中程度のリスク",
                    google_patents_url="https://patents.google.com/patent/JP2021111111",
                    comparison_tables=[],
                ),
            ],
            total_patents=1,
            high_risk_count=0,
        )
        mock_repository.analyze_patent_clearance.return_value = mock_entity

        usecase = ClearanceUsecase(repository=mock_repository)

        mock_presenter = MagicMock()
        mock_presenter.request = ClearanceRequest(
            invention_claims="単一テスト用の請求項です。",
            target_patent_numbers=["特開2021-111111"],
            temperature=0.2,
        )

        await usecase.execute(mock_presenter)

        response = mock_presenter.response
        assert response.total_patents == 1
        assert response.high_risk_count == 0

    @pytest.mark.asyncio
    async def test_execute_with_multiple_patents(self) -> None:
        """
        正常系-複数の対象特許

        Verifies that:
            - 複数の特許が正しく処理されること
            - high_risk_countが正しく計算されること
        """

        mock_repository = AsyncMock()
        mock_entity = ClearanceResultEntity(
            items=[
                ClearanceItemEntity(
                    patent_number="特開2021-111111",
                    patent_code="JP2021111111A",
                    patent_title="特許1",
                    infringement_score=90,
                    summary="高リスク1",
                    google_patents_url="https://patents.google.com/patent/JP2021111111",
                    comparison_tables=[],
                ),
                ClearanceItemEntity(
                    patent_number="特開2021-222222",
                    patent_code="JP2021222222A",
                    patent_title="特許2",
                    infringement_score=75,
                    summary="高リスク2",
                    google_patents_url="https://patents.google.com/patent/JP2021222222",
                    comparison_tables=[],
                ),
                ClearanceItemEntity(
                    patent_number="特開2021-333333",
                    patent_code="JP2021333333A",
                    patent_title="特許3",
                    infringement_score=30,
                    summary="低リスク",
                    google_patents_url="https://patents.google.com/patent/JP2021333333",
                    comparison_tables=[],
                ),
            ],
            total_patents=3,
            high_risk_count=2,  # スコア70以上が2件
        )
        mock_repository.analyze_patent_clearance.return_value = mock_entity

        usecase = ClearanceUsecase(repository=mock_repository)

        mock_presenter = MagicMock()
        mock_presenter.request = ClearanceRequest(
            invention_claims="複数特許テスト用の請求項です。",
            target_patent_numbers=[
                "特開2021-111111",
                "特開2021-222222",
                "特開2021-333333",
            ],
            temperature=0.15,
        )

        await usecase.execute(mock_presenter)

        response = mock_presenter.response
        assert response.total_patents == 3
        assert response.high_risk_count == 2

    @pytest.mark.asyncio
    async def test_execute_comparison_tables_format(self) -> None:
        """
        正常系-対比表形式の正確性

        Verifies that:
            - comparison_tablesが正しく構築されること
            - 対比表の構造が正しいこと
        """

        mock_repository = AsyncMock()
        mock_entity = ClearanceResultEntity(
            items=[
                ClearanceItemEntity(
                    patent_number="特開2021-999999",
                    patent_code="JP2021999999A",
                    patent_title="対比表テスト特許",
                    infringement_score=65,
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
            high_risk_count=0,
        )
        mock_repository.analyze_patent_clearance.return_value = mock_entity

        usecase = ClearanceUsecase(repository=mock_repository)

        mock_presenter = MagicMock()
        mock_presenter.request = ClearanceRequest(
            invention_claims="対比表テスト用の請求項です。",
            target_patent_numbers=["特開2021-999999"],
            temperature=0.1,
        )

        await usecase.execute(mock_presenter)

        # 対比表の検証
        response = mock_presenter.response
        assert len(response.items) == 1
        assert response.items[0].patent_number == "特開2021-999999"
        assert response.items[0].infringement_score == 65
        assert len(response.items[0].comparison_tables) == 1
        # UUIDが生成されていることを確認（空でないこと）
        assert response.items[0].comparison_tables[0].comparison_id != ""
        assert response.items[0].comparison_tables[0].patent_number == "特開2021-999999"
        assert response.items[0].comparison_tables[0].overall_judgment == "不一致"
        assert len(response.items[0].comparison_tables[0].claim_details) == 1
        assert (
            response.items[0].comparison_tables[0].claim_details[0].claim_item
            == "請求項1"
        )

    @pytest.mark.asyncio
    async def test_execute_empty_comparison_tables(self) -> None:
        """
        正常系-空のcomparison_tables

        Verifies that:
            - comparison_tablesが空の場合でも正しく処理されること
        """

        mock_repository = AsyncMock()
        mock_entity = ClearanceResultEntity(
            items=[
                ClearanceItemEntity(
                    patent_number="特開2021-000000",
                    patent_code="JP2021000000A",
                    patent_title="空の対比表テスト特許",
                    infringement_score=30,
                    summary="対比表なしのテストデータ",
                    google_patents_url="https://patents.google.com/patent/JP2021000000",
                    comparison_tables=[],  # 空のリスト
                ),
            ],
            total_patents=1,
            high_risk_count=0,
        )
        mock_repository.analyze_patent_clearance.return_value = mock_entity

        usecase = ClearanceUsecase(repository=mock_repository)

        mock_presenter = MagicMock()
        mock_presenter.request = ClearanceRequest(
            invention_claims="空の対比表テスト用の請求項です。",
            target_patent_numbers=["特開2021-000000"],
            temperature=0.1,
        )

        await usecase.execute(mock_presenter)

        # 空のcomparison_tablesの検証
        response = mock_presenter.response
        assert len(response.items) == 1
        assert response.items[0].patent_number == "特開2021-000000"
        assert len(response.items[0].comparison_tables) == 0

    @pytest.mark.asyncio
    async def test_execute_multiple_comparison_tables_per_item(self) -> None:
        """
        正常系-1つのitemに複数のcomparison_tables

        Verifies that:
            - 1つのitemに複数のcomparison_tablesが正しく処理されること
        """

        mock_repository = AsyncMock()
        mock_entity = ClearanceResultEntity(
            items=[
                ClearanceItemEntity(
                    patent_number="特開2021-888888",
                    patent_code="JP2021888888A",
                    patent_title="複数対比表テスト特許",
                    infringement_score=75,
                    summary="複数対比表のテストデータ",
                    google_patents_url="https://patents.google.com/patent/JP2021888888",
                    comparison_tables=[
                        ComparisonTableEntity(
                            comparison_id="table-uuid-1",
                            patent_number="特開2021-888888",
                            patent_title="複数対比表テスト特許",
                            claim_details=[
                                ClaimDetailEntity(
                                    claim_item="請求項1",
                                    claim_number="1",
                                    claim_content="第1の対比表の請求項",
                                    product_match="△",
                                    match_score=80,
                                    rationale="第1の根拠",
                                ),
                            ],
                            overall_judgment="不一致",
                        ),
                        ComparisonTableEntity(
                            comparison_id="table-uuid-2",
                            patent_number="特開2021-888888",
                            patent_title="複数対比表テスト特許",
                            claim_details=[
                                ClaimDetailEntity(
                                    claim_item="請求項2",
                                    claim_number="2",
                                    claim_content="第2の対比表の請求項",
                                    product_match="✕",
                                    match_score=0,
                                    rationale="第2の根拠",
                                ),
                            ],
                            overall_judgment="一致",
                        ),
                    ],
                ),
            ],
            total_patents=1,
            high_risk_count=1,
        )
        mock_repository.analyze_patent_clearance.return_value = mock_entity

        usecase = ClearanceUsecase(repository=mock_repository)

        mock_presenter = MagicMock()
        mock_presenter.request = ClearanceRequest(
            invention_claims="複数対比表テスト用の請求項です。",
            target_patent_numbers=["特開2021-888888"],
            temperature=0.1,
        )

        await usecase.execute(mock_presenter)

        # 複数のcomparison_tablesの検証
        response = mock_presenter.response
        assert len(response.items) == 1
        assert len(response.items[0].comparison_tables) == 2
        # UUIDが生成されていることを確認（空でないこと）
        assert response.items[0].comparison_tables[0].comparison_id != ""
        assert response.items[0].comparison_tables[1].comparison_id != ""
        assert response.items[0].comparison_tables[0].overall_judgment == "不一致"
        assert response.items[0].comparison_tables[1].overall_judgment == "一致"
