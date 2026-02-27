from app.api.application.prompt_builders.patent import (
    WhitespaceSearchV2Phase2PromptBuilder,
)


class TestWhitespaceSearchV2Phase2PromptBuilder:
    """
    テストクラス（特許ホワイトスペース探索 Ver.2 Phase2 プロンプトビルダー）

    テスト内容:
    - システムプロンプトが正しく生成されるか
    - ユーザープロンプトが正しく生成されるか
    - Step1の比較表が正しく含まれるか
    """

    def test_build_system_prompt(self) -> None:
        """
        正常系-システムプロンプト生成

        Verifies that:
            - システムプロンプトが文字列として返されること
            - 期待される内容が含まれていること
        """

        builder = WhitespaceSearchV2Phase2PromptBuilder()
        system_prompt = builder.build_system_prompt()

        assert isinstance(system_prompt, str)
        assert len(system_prompt) > 0
        assert "Step1" in system_prompt
        assert "スコア" in system_prompt
        assert "根拠" in system_prompt
        assert "JSON" in system_prompt

    def test_build_user_prompt(self) -> None:
        """
        正常系-ユーザープロンプト生成

        Verifies that:
            - ユーザープロンプトが正しく生成されること
            - Step1の比較表が含まれること
        """

        builder = WhitespaceSearchV2Phase2PromptBuilder()
        provisional_claims = [
            "【請求項1】画像認識技術を用いた自動運転システム",
        ]
        patents = [
            {
                "patent_number": "JP2024-123456",
                "title": "AI搭載の自動運転システム",
                "abstract": "人工知能を活用した高精度な自動運転制御システム",
                "claims": "【請求項1】画像認識モジュールと制御モジュールを備える自動運転システム",
            },
        ]
        step1_comparison_table = {
            "provisional_claims": [
                {
                    "claim_number": "1",
                    "claim_content": "画像認識技術を用いた自動運転システム",
                    "claim_items": [
                        {
                            "item_number": "1",
                            "item_description": "画像認識技術を用いた自動運転システム",
                        }
                    ],
                }
            ],
            "patents": [
                {
                    "patent_number": "JP2024-123456",
                    "patent_title": "AI搭載の自動運転システム",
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
            "total_count": 1,
        }

        prompt = builder.build_user_prompt(
            provisional_claims=provisional_claims,
            patents=patents,
            step1_comparison_table=step1_comparison_table,
        )

        # 検証: 必要な要素が含まれているか
        assert isinstance(prompt, str)
        assert len(prompt) > 0
        assert "JP2024-123456" in prompt
        assert "AI搭載の自動運転システム" in prompt
        assert "○" in prompt
        assert "請求項1、段落[0010]" in prompt

    def test_build_user_prompt_with_step1_table(self) -> None:
        """
        正常系-Step1比較表を含むプロンプト生成

        Verifies that:
            - Step1の比較表が正しく含まれること
        """

        builder = WhitespaceSearchV2Phase2PromptBuilder()
        provisional_claims = ["テスト請求項"]
        patents = [
            {
                "patent_number": "JP2024-999999",
                "title": "テスト特許",
                "abstract": "テスト要約",
                "claims": "テスト請求項",
            },
        ]
        step1_comparison_table = {
            "provisional_claims": [],
            "patents": [],
            "total_count": 0,
        }

        prompt = builder.build_user_prompt(
            provisional_claims=provisional_claims,
            patents=patents,
            step1_comparison_table=step1_comparison_table,
        )

        assert isinstance(prompt, str)
        assert "テスト請求項" in prompt
