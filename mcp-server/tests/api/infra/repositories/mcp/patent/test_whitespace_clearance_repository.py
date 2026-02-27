from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.api.domain.entities.patent import NoveltyResultEntity
from app.api.infra.repositories.mcp.patent import WhitespaceClearanceRepository
from app.api.infra.services import PatentAnalysisService, PatentCacheService


@pytest.fixture
def mock_analysis_service():
    service = MagicMock(spec=PatentAnalysisService)
    service._adapter = MagicMock()
    return service


@pytest.fixture
def mock_cache_service():
    return AsyncMock(spec=PatentCacheService)


@pytest.fixture
def repository(mock_analysis_service):
    return WhitespaceClearanceRepository(
        analysis_service=mock_analysis_service,
    )


@pytest.fixture
def repository_with_cache(
    mock_analysis_service,
    mock_cache_service,
):
    return WhitespaceClearanceRepository(
        analysis_service=mock_analysis_service,
        cache_service=mock_cache_service,
    )


class TestWhitespaceClearanceRepository:
    """
    テストクラス（ホワイトスペース / クリアランス分析リポジトリ）

    テスト内容:
    - BaseClearanceRepositoryの共通ロジックが正しく継承されているか
    - Azure OpenAI呼び出しが正しいパラメータで行われるか
    - エンティティへの変換が正しく行われるか
    - Google Patents URL生成が正しく行われるか
    """

    @pytest.mark.asyncio
    async def test_analyze_patent_clearance_success(
        self,
        repository,
        mock_analysis_service,
    ) -> None:
        """
        正常系-基本的なクリアランス分析

        Verifies that:
            - BaseClearanceRepositoryの共通ロジックが正しく動作すること
            - Azure OpenAIに正しいパラメータが渡されること
            - レスポンスが正しくエンティティに変換されること
        """

        # モックレスポンスを設定
        mock_json_response = {
            "items": [
                {
                    "patent_number": "JP2021-123456",
                    "patent_code": "JP2021123456A",
                    "patent_title": "高効率エネルギー変換装置",
                    "novelty_score": 25,
                    "summary": "既存技術と類似性が高く、新規性が低い。競合リスクが高い。",
                    "google_patents_url": "https://patents.google.com/patent/JP2021123456",
                    "comparison_tables": [
                        {
                            "comparison_id": "550e8400-e29b-41d4-a716-446655440000",
                            "patent_number": "JP2021-123456",
                            "patent_title": "高効率エネルギー変換装置",
                            "claim_details": [
                                {
                                    "claim_item": "請求項1",
                                    "claim_number": "1",
                                    "claim_content": "センサーと処理部を備える装置",
                                    "match_score": 90,
                                    "rationale": "構成要素が類似しており、新規性が低い",
                                },
                            ],
                            "overall_judgment": "新規性低",
                        },
                    ],
                },
            ],
            "total_patents": 1,
            "high_novelty_count": 0,
            "low_novelty_count": 1,
        }

        mock_analysis_service._adapter.generate_json = AsyncMock(
            return_value=mock_json_response
        )

        # _fetch_target_patentsのモックを設定
        mock_patent_data = [
            {
                "patent_number": "JP2021-123456",
                "title": "高効率エネルギー変換装置",
                "abstract": "要約",
                "claims": "請求項1",
                "description": "説明",
            }
        ]

        with patch.object(
            repository,
            "_fetch_target_patents",
            return_value=mock_patent_data,
        ):
            # テスト対象を実行
            invention_claims = "電子機器において、ユーザーの生体情報を取得するセンサーと、前記センサーから取得した生体情報を解析する処理部と、を備える装置。"
            target_patent_numbers = ["JP2021-123456"]

            result = await repository.analyze_patent_clearance(
                invention_claims=invention_claims,
                target_patent_numbers=target_patent_numbers,
                temperature=0.1,
            )

        # 検証1: Azure OpenAIが呼ばれたことを確認
        # フェーズ1: 新規性評価
        # フェーズ2-4（並列実行）:
        #   - 構成要件詳細評価（請求項ごと）
        #   - 構成要件レベルの製品特徴評価（請求項ごと）
        #   - 請求項レベルの製品特徴評価（請求項ごと）
        assert mock_analysis_service._adapter.generate_json.call_count >= 1
        # 最初の呼び出し（新規性評価）の引数を確認
        call_args = mock_analysis_service._adapter.generate_json.call_args_list[0]

        # システムプロンプトとユーザープロンプトが渡されていることを確認
        assert "system_prompt" in call_args[1] or len(call_args[0]) > 0
        assert "user_prompt" in call_args[1] or len(call_args[0]) > 1
        assert "temperature" in call_args[1]
        assert call_args[1]["temperature"] == 0.1

        # プロンプトの内容確認
        assert "特許新規性評価" in call_args.kwargs["system_prompt"]
        assert invention_claims in call_args.kwargs["user_prompt"]

        # 検証2: 結果がエンティティに正しく変換されていること
        assert isinstance(result, NoveltyResultEntity)
        assert len(result.items) == 1
        assert result.total_patents == 1
        assert result.high_novelty_count == 0
        assert result.low_novelty_count == 1

        # 検証3: 各アイテムの内容確認
        assert result.items[0].patent_number == "JP2021-123456"
        assert result.items[0].patent_title == "高効率エネルギー変換装置"
        assert result.items[0].novelty_score == 25
        assert (
            result.items[0].google_patents_url
            == "https://patents.google.com/patent/JP2021123456"
        )

    @pytest.mark.asyncio
    async def test_analyze_patent_clearance_with_multiple_patents(
        self,
        repository,
        mock_analysis_service,
    ) -> None:
        """
        正常系-複数特許の分析

        Verifies that:
            - 複数の特許が一度に分析できること
            - high_novelty_countとlow_novelty_countが正しく計算されること
        """

        mock_json_response = {
            "items": [
                {
                    "patent_number": "JP2021-111111",
                    "patent_code": "JP2021111111A",
                    "patent_title": "特許1",
                    "novelty_score": 90,
                    "summary": "極めて高い新規性（ホワイトスペース領域）",
                    "google_patents_url": "https://patents.google.com/patent/JP2021111111",
                },
                {
                    "patent_number": "JP2021-222222",
                    "patent_code": "JP2021222222A",
                    "patent_title": "特許2",
                    "novelty_score": 75,
                    "summary": "高い新規性（参入機会あり）",
                    "google_patents_url": "https://patents.google.com/patent/JP2021222222",
                },
                {
                    "patent_number": "JP2021-333333",
                    "patent_code": "JP2021333333A",
                    "patent_title": "特許3",
                    "novelty_score": 25,
                    "summary": "低い新規性（競合リスク高）",
                    "google_patents_url": "https://patents.google.com/patent/JP2021333333",
                },
            ],
            "total_patents": 3,
            "high_novelty_count": 2,  # 90と75がスコア70以上
            "low_novelty_count": 1,  # 25がスコア30未満
        }

        mock_analysis_service._adapter.generate_json = AsyncMock(
            return_value=mock_json_response
        )

        # _fetch_target_patentsのモックを設定
        mock_patent_data = [
            {
                "patent_number": "JP2021-111111",
                "title": "特許1",
                "abstract": "要約",
                "claims": "請求項1",
                "description": "説明",
            },
            {
                "patent_number": "JP2021-222222",
                "title": "特許2",
                "abstract": "要約",
                "claims": "請求項1",
                "description": "説明",
            },
            {
                "patent_number": "JP2021-333333",
                "title": "特許3",
                "abstract": "要約",
                "claims": "請求項1",
                "description": "説明",
            },
        ]

        with patch.object(
            repository,
            "_fetch_target_patents",
            return_value=mock_patent_data,
        ):
            result = await repository.analyze_patent_clearance(
                invention_claims="複数特許分析テスト",
                target_patent_numbers=[
                    "JP2021-111111",
                    "JP2021-222222",
                    "JP2021-333333",
                ],
                temperature=0.15,
            )

        assert isinstance(result, NoveltyResultEntity)
        assert len(result.items) == 3
        assert result.total_patents == 3
        assert result.high_novelty_count == 2
        assert result.low_novelty_count == 1

    @pytest.mark.asyncio
    async def test_google_patents_url_generation_fallback(
        self,
        repository,
        mock_analysis_service,
    ) -> None:
        """
        正常系-Google Patents URLフォールバック

        Verifies that:
            - AIがURLを生成しなかった場合にフォールバック処理が動作すること
            - ハイフンが正しく除去されてURLが生成されること
        """

        # AIがgoogle_patents_urlを空で返す場合
        mock_json_response = {
            "items": [
                {
                    "patent_number": "JP2021-123456",
                    "patent_code": "JP2021123456A",
                    "patent_title": "テスト特許",
                    "novelty_score": 50,
                    "summary": "URLフォールバックテスト",
                    "google_patents_url": "",  # 空文字列
                },
            ],
            "total_patents": 1,
            "high_novelty_count": 0,
            "low_novelty_count": 0,
        }

        mock_analysis_service._adapter.generate_json = AsyncMock(
            return_value=mock_json_response
        )

        # _fetch_target_patentsのモックを設定
        mock_patent_data = [
            {
                "patent_number": "JP2021-123456",
                "title": "テスト特許",
                "abstract": "要約",
                "claims": "請求項1",
                "description": "説明",
            }
        ]

        with patch.object(
            repository,
            "_fetch_target_patents",
            return_value=mock_patent_data,
        ):
            result = await repository.analyze_patent_clearance(
                invention_claims="URLテスト",
                target_patent_numbers=["JP2021-123456"],
                temperature=0.1,
            )

        # フォールバック処理でURLが生成されていることを確認
        assert result.items[0].google_patents_url != ""
        assert (
            result.items[0].google_patents_url
            == "https://patents.google.com/patent/JP2021123456"
        )
        # ハイフンが除去されていることを確認
        assert "-" not in result.items[0].google_patents_url.split("/")[-1]

    def test_generate_google_patents_url(self, repository) -> None:
        """
        正常系-Google Patents URL生成

        Verifies that:
            - 特許番号からURLが正しく生成されること
            - ハイフンが除去されること
        """

        # ハイフン付き特許番号
        url1 = repository._generate_google_patents_url("JP2021-123456")
        assert url1 == "https://patents.google.com/patent/JP2021123456"
        assert "-" not in url1.split("/")[-1]

        # ハイフンなし特許番号
        url2 = repository._generate_google_patents_url("JP2021123456")
        assert url2 == "https://patents.google.com/patent/JP2021123456"

        # 複数ハイフン
        url3 = repository._generate_google_patents_url("JP-2021-123456")
        assert url3 == "https://patents.google.com/patent/JP2021123456"
        assert "-" not in url3.split("/")[-1]

    @pytest.mark.asyncio
    async def test_inherits_base_clearance_repository(
        self,
        repository,
    ) -> None:
        """
        正常系-BaseClearanceRepositoryの継承確認

        Verifies that:
            - WhitespaceClearanceRepositoryがBaseClearanceRepositoryを継承していること
            - 共通メソッドが使用可能であること
        """

        # BaseClearanceRepositoryのメソッドが使用可能であることを確認
        assert hasattr(repository, "analyze_patent_clearance")
        assert hasattr(repository, "fetch_claim_details")
        assert hasattr(repository, "_fetch_target_patents")
        assert hasattr(repository, "_fetch_from_search_index")
        assert hasattr(repository, "_generate_google_patents_url")

    @pytest.mark.asyncio
    async def test_comparison_id_generation(
        self,
        repository,
        mock_analysis_service,
    ) -> None:
        """
        正常系-comparison_id自動生成

        Verifies that:
            - AIが comparison_id を生成しない場合に自動生成されること
        """

        # AIがcomparison_idを含まないレスポンスを返す
        mock_json_response = {
            "items": [
                {
                    "patent_number": "JP2021-555555",
                    "patent_code": "JP2021555555A",
                    "patent_title": "ID生成テスト",
                    "novelty_score": 60,
                    "summary": "テスト",
                    "google_patents_url": "https://patents.google.com/patent/JP2021555555",
                    "comparison_tables": [
                        {
                            # comparison_idが含まれていない
                            "patent_number": "JP2021-555555",
                            "patent_title": "ID生成テスト",
                            "claim_details": [],
                            "overall_judgment": "新規性中",
                        },
                    ],
                },
            ],
            "total_patents": 1,
            "high_novelty_count": 0,
            "low_novelty_count": 0,
        }

        mock_analysis_service._adapter.generate_json = AsyncMock(
            return_value=mock_json_response
        )

        # _fetch_target_patentsのモックを設定
        mock_patent_data = [
            {
                "patent_number": "JP2021-555555",
                "title": "ID生成テスト",
                "abstract": "要約",
                "claims": "請求項1",
                "description": "説明",
            }
        ]

        with patch.object(
            repository,
            "_fetch_target_patents",
            return_value=mock_patent_data,
        ):
            result = await repository.analyze_patent_clearance(
                invention_claims="ID生成テスト",
                target_patent_numbers=["JP2021-555555"],
                temperature=0.1,
            )

        # comparison_idが自動生成されていることを確認
        assert len(result.items[0].comparison_tables) == 1
        assert result.items[0].comparison_tables[0].comparison_id is not None
        assert result.items[0].comparison_tables[0].comparison_id != ""
