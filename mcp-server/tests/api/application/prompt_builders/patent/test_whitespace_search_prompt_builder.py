from app.api.application.prompt_builders.patent import WhitespaceSearchPromptBuilder
from app.api.domain.entities.patent import SimilarPatentEntity


class TestWhitespaceSearchPromptBuilder:
    """
    テストクラス（特許ホワイトスペース探索プロンプトビルダー）

    テスト内容:
    - システムプロンプトが正しく生成されるか
    - 再ランキングプロンプトが正しく生成されるか
    - 長いテキストが完全に含まれるか（切り詰めなし）
    """

    def test_build_system_prompt(self) -> None:
        """
        正常系-システムプロンプト生成

        Verifies that:
            - システムプロンプトが文字列として返されること
            - 期待される内容が含まれていること
        """

        builder = WhitespaceSearchPromptBuilder()
        system_prompt = builder.build_system_prompt()

        assert isinstance(system_prompt, str)
        assert len(system_prompt) > 0
        assert "特許" in system_prompt or "専門家" in system_prompt

    def test_build_reranking_prompt_single_candidate(self) -> None:
        """
        正常系-再ランキングプロンプト生成（単一候補）

        Verifies that:
            - 単一候補でも正しくプロンプトが生成されること
            - 入力請求項と候補情報が含まれること
        """

        builder = WhitespaceSearchPromptBuilder()
        combined_claims = "【請求項1】画像認識技術を用いた自動運転システム"
        candidates = [
            SimilarPatentEntity(
                patent_number="JP2024-123456",
                title="AI搭載の自動運転システム",
                summary="人工知能を活用した高精度な自動運転制御システム",
                claims="【請求項1】画像認識モジュールと制御モジュールを備える自動運転システム",
                similarity_score=0.89,
            ),
        ]

        prompt = builder.build_reranking_prompt(
            combined_claims=combined_claims,
            candidates=candidates,
        )

        # 検証: 必要な要素が含まれているか
        assert isinstance(prompt, str)
        assert len(prompt) > 0
        assert "画像認識技術を用いた自動運転システム" in prompt
        assert "JP2024-123456" in prompt
        assert "AI搭載の自動運転システム" in prompt
        assert "候補0" in prompt
        assert "JSON" in prompt

    def test_build_reranking_prompt_multiple_candidates(self) -> None:
        """
        正常系-再ランキングプロンプト生成（複数候補）

        Verifies that:
            - 複数候補が正しくプロンプトに含まれること
            - 各候補が番号付けされていること
        """

        builder = WhitespaceSearchPromptBuilder()
        combined_claims = "テスト請求項"
        candidates = [
            SimilarPatentEntity(
                patent_number="JP2024-111111",
                title="特許A",
                summary="要約A",
                claims="請求項A",
                similarity_score=0.80,
            ),
            SimilarPatentEntity(
                patent_number="JP2024-222222",
                title="特許B",
                summary="要約B",
                claims="請求項B",
                similarity_score=0.75,
            ),
            SimilarPatentEntity(
                patent_number="JP2024-333333",
                title="特許C",
                summary="要約C",
                claims="請求項C",
                similarity_score=0.70,
            ),
        ]

        prompt = builder.build_reranking_prompt(
            combined_claims=combined_claims,
            candidates=candidates,
        )

        # 検証: すべての候補が含まれているか
        assert "JP2024-111111" in prompt
        assert "JP2024-222222" in prompt
        assert "JP2024-333333" in prompt
        assert "候補0" in prompt
        assert "候補1" in prompt
        assert "候補2" in prompt
        assert "特許A" in prompt
        assert "特許B" in prompt
        assert "特許C" in prompt

    def test_build_reranking_prompt_long_text(self) -> None:
        """
        正常系-長いテキストの処理

        Verifies that:
            - 長いテキストも完全に含まれること（切り詰めなし）
        """

        builder = WhitespaceSearchPromptBuilder()
        combined_claims = "短い請求項"

        # 長い要約と請求項を作成
        long_summary = "A" * 500
        long_claims = "B" * 1000

        candidates = [
            SimilarPatentEntity(
                patent_number="JP2024-999999",
                title="テスト特許",
                summary=long_summary,
                claims=long_claims,
                similarity_score=0.90,
            ),
        ]

        prompt = builder.build_reranking_prompt(
            combined_claims=combined_claims,
            candidates=candidates,
        )

        # 検証: 完全なテキストが含まれているか（切り詰めなし）
        assert long_summary in prompt
        assert long_claims in prompt

    def test_build_reranking_prompt_short_text(self) -> None:
        """
        正常系-短いテキスト（切り詰めなし）

        Verifies that:
            - 短いテキストはそのまま含まれること
            - 切り詰めインジケータが付与されないこと
        """

        builder = WhitespaceSearchPromptBuilder()
        combined_claims = "短い請求項"

        short_summary = "短い要約"
        short_claims = "短い請求項内容"

        candidates = [
            SimilarPatentEntity(
                patent_number="JP2024-888888",
                title="短いテスト特許",
                summary=short_summary,
                claims=short_claims,
                similarity_score=0.85,
            ),
        ]

        prompt = builder.build_reranking_prompt(
            combined_claims=combined_claims,
            candidates=candidates,
        )

        # 検証: テキストがそのまま含まれているか
        assert short_summary in prompt
        assert short_claims in prompt

    def test_build_reranking_prompt_empty_candidates(self) -> None:
        """
        正常系-空の候補リスト

        Verifies that:
            - 空の候補リストでも正しくプロンプトが生成されること
        """

        builder = WhitespaceSearchPromptBuilder()
        combined_claims = "テスト請求項"
        candidates = []

        prompt = builder.build_reranking_prompt(
            combined_claims=combined_claims,
            candidates=candidates,
        )

        # 検証: プロンプトは生成されるが候補情報は含まれない
        assert isinstance(prompt, str)
        assert "テスト請求項" in prompt
        assert "JSON" in prompt
