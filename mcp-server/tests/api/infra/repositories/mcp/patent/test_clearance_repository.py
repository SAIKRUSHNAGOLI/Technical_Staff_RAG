from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.api.domain.entities.patent import ClearanceResultEntity
from app.api.infra.repositories.mcp.patent import ClearanceRepository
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
def mock_search_adapter():
    return AsyncMock()


@pytest.fixture
def repository(mock_analysis_service, mock_search_adapter):
    return ClearanceRepository(
        analysis_service=mock_analysis_service,
        search_adapter=mock_search_adapter,
    )


@pytest.fixture
def repository_with_cache(
    mock_analysis_service,
    mock_cache_service,
    mock_search_adapter,
):
    return ClearanceRepository(
        analysis_service=mock_analysis_service,
        search_adapter=mock_search_adapter,
        cache_service=mock_cache_service,
    )


class TestClearanceRepository:
    """
    テストクラス（特許クリアランス分析リポジトリ）

    テスト内容:
    - モックデータの取得が正しく行われるか
    - Azure OpenAI呼び出しが正しいパラメータで行われるか
    - エンティティへの変換が正しく行われるか
    - Google Patents URL生成が正しく行われるか
    """

    @pytest.mark.asyncio
    async def test_analyze_patent_clearance_success(
        self,
        repository,
        mock_analysis_service,
        mock_search_adapter,
    ) -> None:
        """
        正常系-基本的なクリアランス分析

        Verifies that:
            - Azure AI Searchからデータが正しく取得されること
            - Azure OpenAIに正しいパラメータが渡されること
            - レスポンスが正しくエンティティに変換されること
        """

        # Azure AI Searchからのモックデータを設定
        async def mock_fetch_from_search(patent_number: str):
            if patent_number == "JP2021-123456":
                return {
                    "patent_number": "JP2021-123456",
                    "title": "高効率エネルギー変換装置",
                    "abstract": "太陽光を効率的に電力に変換する装置",
                    "claims": "請求項1\n本発明の装置...",
                    "description": "本発明は高効率エネルギー変換装置に関する。",
                }
            elif patent_number == "JP2020-987654":
                return {
                    "patent_number": "JP2020-987654",
                    "title": "データ処理システム",
                    "abstract": "高速なデータ処理を実現するシステム",
                    "claims": "請求項1\nデータ処理装置...",
                    "description": "本発明はデータ処理システムに関する。",
                }
            return None

        with patch.object(
            repository,
            "_fetch_from_search_index",
            side_effect=mock_fetch_from_search,
        ):
            # モックレスポンスを設定
            mock_json_response = {
                "items": [
                    {
                        "patent_number": "JP2021-123456",
                        "patent_code": "JP2021123456A",
                        "patent_title": "高効率エネルギー変換装置",
                        "infringement_score": 85,
                        "summary": "請求項の構成要素が高度に一致しており、一致可能性が極めて高い。",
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
                                        "claim_content": "ポリカーボネート樹脂を主成分とする樹脂成分が100質量部に対し...",
                                        "match_score": 100,
                                        "rationale": "侵害判定の根拠",
                                    },
                                    {
                                        "claim_item": "請求項2",
                                        "claim_number": "2",
                                        "claim_content": "樹脂成分が100質量部に対し...",
                                        "match_score": 0,
                                        "rationale": "-",
                                    },
                                ],
                                "overall_judgment": "不一致",
                            },
                        ],
                    },
                    {
                        "patent_number": "JP2020-987654",
                        "patent_code": "JP2020987654A",
                        "patent_title": "データ処理システム",
                        "infringement_score": 42,
                        "summary": "部分的な類似性が見られるが、技術的手段が異なる。",
                        "google_patents_url": "https://patents.google.com/patent/JP2020987654",
                        "comparison_tables": [
                            {
                                "comparison_id": "550e8400-e29b-41d4-a716-446655440001",
                                "patent_number": "JP2020-987654",
                                "patent_title": "データ処理システム",
                                "claim_details": [
                                    {
                                        "claim_item": "請求項1",
                                        "claim_number": "1",
                                        "claim_content": "データ処理装置の構成要素...",
                                        "match_score": 85,
                                        "rationale": "侵害判定の根拠",
                                    },
                                ],
                                "overall_judgment": "一致",
                            },
                        ],
                    },
                ],
                "total_patents": 2,
                "high_risk_count": 1,
            }

            mock_analysis_service._adapter.generate_json = AsyncMock(
                return_value=mock_json_response
            )

            # テスト対象を実行
            invention_claims = "テスト請求項"
            target_patent_numbers = ["JP2021-123456", "JP2020-987654"]

            result = await repository.analyze_patent_clearance(
                invention_claims=invention_claims,
                target_patent_numbers=target_patent_numbers,
                temperature=0.1,
            )

        # 検証1: Azure OpenAIが呼ばれたことを確認
        # フェーズ1: 一致可能性算出
        # フェーズ2-4（並列実行）:
        #   - 構成要件詳細評価（請求項ごと）
        #   - 構成要件レベルの製品特徴評価（請求項ごと）
        #   - 請求項レベルの製品特徴評価（請求項ごと）
        assert mock_analysis_service._adapter.generate_json.call_count >= 1

        # 最初の呼び出し（一致可能性算出）の引数を確認
        first_call_args = mock_analysis_service._adapter.generate_json.call_args_list[0]

        # システムプロンプトとユーザープロンプトが渡されていることを確認
        assert "system_prompt" in first_call_args.kwargs
        assert "user_prompt" in first_call_args.kwargs
        assert "temperature" in first_call_args.kwargs
        assert first_call_args.kwargs["temperature"] == 0.1

        # プロンプトの内容確認
        assert "一致可能性分析" in first_call_args.kwargs["system_prompt"]
        assert invention_claims in first_call_args.kwargs["user_prompt"]

        # 検証2: 結果がエンティティに正しく変換されていること
        assert isinstance(result, ClearanceResultEntity)
        assert len(result.items) == 2
        assert result.total_patents == 2
        assert result.high_risk_count == 1

        # 検証2.5: comparison_tablesが正しく変換されていること（各item内に配置）
        assert len(result.items[0].comparison_tables) == 1
        assert (
            result.items[0].comparison_tables[0].comparison_id
            == "550e8400-e29b-41d4-a716-446655440000"
        )
        assert result.items[0].comparison_tables[0].patent_number == "JP2021-123456"
        assert result.items[0].comparison_tables[0].overall_judgment == "不一致"
        assert len(result.items[0].comparison_tables[0].claim_details) == 2
        assert (
            result.items[0].comparison_tables[0].claim_details[0].claim_item
            == "請求項1"
        )
        assert result.items[0].comparison_tables[0].claim_details[0].match_score == 100

        assert len(result.items[1].comparison_tables) == 1
        assert (
            result.items[1].comparison_tables[0].comparison_id
            == "550e8400-e29b-41d4-a716-446655440001"
        )
        assert result.items[1].comparison_tables[0].patent_number == "JP2020-987654"
        assert result.items[1].comparison_tables[0].overall_judgment == "一致"

        # 検証3: 各アイテムの内容確認
        assert result.items[0].patent_number == "JP2021-123456"
        assert result.items[0].patent_title == "高効率エネルギー変換装置"
        assert result.items[0].infringement_score == 85
        assert (
            result.items[0].google_patents_url
            == "https://patents.google.com/patent/JP2021123456"
        )

        assert result.items[1].patent_number == "JP2020-987654"
        assert result.items[1].patent_title == "データ処理システム"
        assert result.items[1].infringement_score == 42

    @pytest.mark.asyncio
    async def test_analyze_patent_clearance_with_mock_data(
        self,
        repository,
        mock_analysis_service,
    ) -> None:
        """
        正常系-Azure AI Search内の特許番号

        Verifies that:
            - Azure AI Search内に存在する特許番号が正しく処理されること
        """

        # Azure AI Searchからのモックデータを設定
        async def mock_fetch_from_search(patent_number: str):
            return {
                "patent_number": "JP2021-123456",
                "title": "高効率エネルギー変換装置",
                "abstract": "要約",
                "claims": "請求項1",
                "description": "説明",
            }

        with patch.object(
            repository,
            "_fetch_from_search_index",
            side_effect=mock_fetch_from_search,
        ):
            mock_json_response = {
                "items": [
                    {
                        "patent_number": "JP2021-123456",
                        "patent_code": "JP2021123456A",
                        "patent_title": "高効率エネルギー変換装置",
                        "infringement_score": 88,
                        "summary": "モックデータのテスト",
                        "google_patents_url": "https://patents.google.com/patent/JP2021123456",
                    },
                ],
                "total_patents": 1,
                "high_risk_count": 1,
            }

            mock_analysis_service._adapter.generate_json = AsyncMock(
                return_value=mock_json_response
            )

            # モックデータに存在する特許番号でテスト
            result = await repository.analyze_patent_clearance(
                invention_claims="モックデータテスト",
                target_patent_numbers=["JP2021-123456"],
                temperature=0.2,
            )

            assert isinstance(result, ClearanceResultEntity)
            assert len(result.items) == 1
            assert result.items[0].patent_number == "JP2021-123456"

    @pytest.mark.asyncio
    async def test_analyze_patent_clearance_with_unknown_patent(
        self,
        repository,
        mock_analysis_service,
    ) -> None:
        """
        異常系-Azure AI Searchに存在しない特許番号

        Verifies that:
            - Azure AI Searchに存在しない特許番号の場合、NotFoundExceptionが発生すること
        """

        # Azure AI Searchからのモックデータを設定（見つからない）
        async def mock_fetch_from_search(patent_number: str):
            return None

        with patch.object(
            repository,
            "_fetch_from_search_index",
            side_effect=mock_fetch_from_search,
        ):
            # 存在しない特許番号の場合、NotFoundExceptionが発生することを確認
            from app.core.exceptions import NotFoundException

            with pytest.raises(NotFoundException):
                await repository.analyze_patent_clearance(
                    invention_claims="不明特許テスト",
                    target_patent_numbers=["JP9999-999999"],
                    temperature=0.1,
                )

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

        # Azure AI Searchからのモックデータを設定
        async def mock_fetch_from_search(patent_number: str):
            return {
                "patent_number": "JP2021-123456",
                "title": "テスト特許",
                "abstract": "要約",
                "claims": "請求項1",
                "description": "説明",
            }

        with patch.object(
            repository,
            "_fetch_from_search_index",
            side_effect=mock_fetch_from_search,
        ):
            # AIがgoogle_patents_urlを空で返す場合
            mock_json_response = {
                "items": [
                    {
                        "patent_number": "JP2021-123456",
                        "patent_code": "JP2021123456A",
                        "patent_title": "テスト特許",
                        "infringement_score": 50,
                        "summary": "URLフォールバックテスト",
                        "google_patents_url": "",  # 空文字列
                    },
                ],
                "total_patents": 1,
                "high_risk_count": 0,
            }

            mock_analysis_service._adapter.generate_json = AsyncMock(
                return_value=mock_json_response
            )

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

    @pytest.mark.asyncio
    async def test_analyze_with_multiple_patents(
        self,
        repository,
        mock_analysis_service,
    ) -> None:
        """
        正常系-複数特許の分析

        Verifies that:
            - 複数の特許が一度に分析できること
            - high_risk_countが正しく計算されること
        """

        # Azure AI Searchからのモックデータを設定
        async def mock_fetch_from_search(patent_number: str):
            return {
                "patent_number": patent_number,
                "title": f"特許{patent_number}",
                "abstract": "要約",
                "claims": "請求項1",
                "description": "説明",
            }

        with patch.object(
            repository,
            "_fetch_from_search_index",
            side_effect=mock_fetch_from_search,
        ):
            mock_json_response = {
                "items": [
                    {
                        "patent_number": "JP2021-111111",
                        "patent_code": "JP2021111111A",
                        "patent_title": "特許1",
                        "infringement_score": 90,
                        "summary": "極めて高リスク",
                        "google_patents_url": "https://patents.google.com/patent/JP2021111111",
                    },
                    {
                        "patent_number": "JP2021-222222",
                        "patent_code": "JP2021222222A",
                        "patent_title": "特許2",
                        "infringement_score": 75,
                        "summary": "高リスク",
                        "google_patents_url": "https://patents.google.com/patent/JP2021222222",
                    },
                    {
                        "patent_number": "JP2021-333333",
                        "patent_code": "JP2021333333A",
                        "patent_title": "特許3",
                        "infringement_score": 50,
                        "summary": "中リスク",
                        "google_patents_url": "https://patents.google.com/patent/JP2021333333",
                    },
                    {
                        "patent_number": "JP2021-444444",
                        "patent_code": "JP2021444444A",
                        "patent_title": "特許4",
                        "infringement_score": 20,
                        "summary": "低リスク",
                        "google_patents_url": "https://patents.google.com/patent/JP2021444444",
                    },
                ],
                "total_patents": 4,
                "high_risk_count": 2,  # 90と75がスコア70以上
            }

            mock_analysis_service._adapter.generate_json = AsyncMock(
                return_value=mock_json_response
            )

            result = await repository.analyze_patent_clearance(
                invention_claims="複数特許分析テスト",
                target_patent_numbers=[
                    "JP2021-111111",
                    "JP2021-222222",
                    "JP2021-333333",
                    "JP2021-444444",
                ],
                temperature=0.15,
            )

            assert isinstance(result, ClearanceResultEntity)
            assert len(result.items) == 4
            assert result.total_patents == 4
            assert result.high_risk_count == 2

            # スコアの降順確認（必須ではないが、実装によっては有効）
            assert result.items[0].infringement_score == 90
            assert result.items[1].infringement_score == 75
            assert result.items[2].infringement_score == 50
            assert result.items[3].infringement_score == 20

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
    async def test_fetch_target_patents_with_cache_hit(
        self,
        repository_with_cache,
        mock_cache_service,
    ) -> None:
        """
        正常系-キャッシュヒット

        Verifies that:
            - キャッシュから特許データが取得されること
            - モックデータの取得が呼ばれないこと
        """
        # Arrange
        cached_patent = {
            "patent_number": "JP2021-123456",
            "title": "キャッシュされた特許",
            "abstract": "キャッシュデータ",
            "claims": "請求項1",
            "description": "詳細説明",
        }
        mock_cache_service.get_patent.return_value = cached_patent

        # Act
        result = await repository_with_cache._fetch_target_patents(["JP2021-123456"])

        # Assert
        assert len(result) == 1
        assert result[0]["patent_number"] == "JP2021-123456"
        assert result[0]["title"] == "キャッシュされた特許"
        mock_cache_service.get_patent.assert_called_once_with("JP2021-123456")
        # set_patentは呼ばれない（キャッシュヒットのため）
        mock_cache_service.set_patent.assert_not_called()

    @pytest.mark.asyncio
    async def test_fetch_target_patents_with_cache_miss(
        self,
        repository_with_cache,
        mock_cache_service,
    ) -> None:
        """
        正常系-キャッシュミス → Azure AI Search取得 → キャッシュ書き込み

        Verifies that:
            - キャッシュミス時にAzure AI Searchからデータが取得されること
            - 取得データがキャッシュに書き込まれること
        """
        # Arrange
        mock_cache_service.get_patent.return_value = None  # キャッシュミス

        # Azure AI Searchからのモックデータを設定
        mock_search_result = {
            "patent_number": "JP2021-123456",
            "title": "高効率エネルギー変換装置",
            "abstract": "太陽光を効率的に電力に変換する装置",
            "claims": "請求項1",
            "description": "本発明は高効率エネルギー変換装置に関する。",
        }

        with patch.object(
            repository_with_cache,
            "_fetch_from_search_index",
            return_value=mock_search_result,
        ):
            # Act
            result = await repository_with_cache._fetch_target_patents(
                ["JP2021-123456"]
            )

            # Assert
            assert len(result) == 1
            assert result[0]["patent_number"] == "JP2021-123456"
            assert result[0]["title"] == "高効率エネルギー変換装置"
            mock_cache_service.get_patent.assert_called_once_with("JP2021-123456")
            # Azure AI Searchから取得したデータがキャッシュに書き込まれる
            mock_cache_service.set_patent.assert_called_once()
            call_args = mock_cache_service.set_patent.call_args
            assert call_args[0][0] == "JP2021-123456"
            assert call_args[0][1]["patent_number"] == "JP2021-123456"

    @pytest.mark.asyncio
    async def test_fetch_target_patents_mixed_cache_hit_miss(
        self,
        repository_with_cache,
        mock_cache_service,
    ) -> None:
        """
        正常系-キャッシュヒットとミスの混在

        Verifies that:
            - 複数特許でキャッシュヒットとミスが混在する場合に正しく動作すること
        """
        # Arrange
        cached_patent = {
            "patent_number": "JP2021-123456",
            "title": "キャッシュされた特許",
            "abstract": "キャッシュデータ",
            "claims": "請求項1",
            "description": "詳細説明",
        }

        async def mock_get_patent(patent_number: str):
            if patent_number == "JP2021-123456":
                return cached_patent
            return None

        mock_cache_service.get_patent.side_effect = mock_get_patent

        # Azure AI Searchからのモックデータを設定
        async def mock_fetch_from_search(patent_number: str):
            if patent_number == "JP2020-987654":
                return {
                    "patent_number": "JP2020-987654",
                    "title": "データ処理システム",
                    "abstract": "高速なデータ処理を実現するシステム",
                    "claims": "請求項1",
                    "description": "本発明はデータ処理システムに関する。",
                }
            return None

        with patch.object(
            repository_with_cache,
            "_fetch_from_search_index",
            side_effect=mock_fetch_from_search,
        ):
            # Act
            result = await repository_with_cache._fetch_target_patents(
                [
                    "JP2021-123456",  # キャッシュヒット
                    "JP2020-987654",  # キャッシュミス → Azure AI Search取得
                ]
            )

            # Assert
            assert len(result) == 2
            # 1件目: キャッシュヒット
            assert result[0]["patent_number"] == "JP2021-123456"
            assert result[0]["title"] == "キャッシュされた特許"
            # 2件目: Azure AI Searchから取得
            assert result[1]["patent_number"] == "JP2020-987654"
            assert result[1]["title"] == "データ処理システム"

            # キャッシュアクセス確認
            assert mock_cache_service.get_patent.call_count == 2
            # 2件目（キャッシュミス）のみキャッシュに書き込まれる
            mock_cache_service.set_patent.assert_called_once()

    @pytest.mark.asyncio
    async def test_fetch_target_patents_no_cache(
        self,
        repository,
    ) -> None:
        """
        正常系-キャッシュ未設定（Azure AI Searchデータのみ）

        Verifies that:
            - キャッシュが設定されていない場合でも正常に動作すること
            - Azure AI Searchからデータが取得されること
        """

        # Azure AI Searchからのモックデータを設定
        async def mock_fetch_from_search(patent_number: str):
            if patent_number == "JP2021-123456":
                return {
                    "patent_number": "JP2021-123456",
                    "title": "高効率エネルギー変換装置",
                    "abstract": "太陽光を効率的に電力に変換する装置",
                    "claims": "請求項1",
                    "description": "本発明は高効率エネルギー変換装置に関する。",
                }
            elif patent_number == "JP2020-987654":
                return {
                    "patent_number": "JP2020-987654",
                    "title": "データ処理システム",
                    "abstract": "高速なデータ処理を実現するシステム",
                    "claims": "請求項1",
                    "description": "本発明はデータ処理システムに関する。",
                }
            return None

        with patch.object(
            repository,
            "_fetch_from_search_index",
            side_effect=mock_fetch_from_search,
        ):
            # Act
            result = await repository._fetch_target_patents(
                [
                    "JP2021-123456",
                    "JP2020-987654",
                ]
            )

            # Assert
            assert len(result) == 2
            assert result[0]["patent_number"] == "JP2021-123456"
            assert result[1]["patent_number"] == "JP2020-987654"

    @pytest.mark.asyncio
    async def test_analyze_with_use_latest_analysis(
        self,
        repository_with_cache,
        mock_cache_service,
        mock_analysis_service,
    ) -> None:
        """
        正常系-use_latest_analysis指定（パラメータは無視される）

        Verifies that:
            - use_latest_analysisパラメータが無視されること
            - OpenAI APIが呼び出されること
            - 分析結果が正しく返されること
        """

        # Arrange
        api_result = {
            "items": [
                {
                    "patent_number": "JP2021-123456",
                    "patent_code": "JP2021123456A",
                    "patent_title": "テスト特許",
                    "infringement_score": 90,
                    "summary": "最新の分析結果",
                    "google_patents_url": "",
                    "comparison_tables": [],
                }
            ],
            "total_patents": 1,
            "high_risk_count": 1,
        }
        mock_analysis_service._adapter.generate_json = AsyncMock(
            return_value=api_result
        )

        # データ取得をモック
        with patch.object(
            repository_with_cache,
            "_fetch_target_patents",
            return_value=[
                {
                    "patent_number": "JP2021-123456",
                    "title": "テスト特許",
                    "abstract": "要約",
                    "claims": "請求項1",
                    "description": "説明",
                }
            ],
        ):
            # Act
            result = await repository_with_cache.analyze_patent_clearance(
                invention_claims="テスト請求項",
                target_patent_numbers=["JP2021-123456"],
                temperature=0.1,
                use_latest_analysis=True,
            )

            # Assert
            assert result is not None
            assert result.total_patents == 1
            assert result.high_risk_count == 1
            # OpenAI APIは呼び出される（キャッシュ機能は削除されているため常に実行される）
            mock_analysis_service._adapter.generate_json.assert_called_once()
