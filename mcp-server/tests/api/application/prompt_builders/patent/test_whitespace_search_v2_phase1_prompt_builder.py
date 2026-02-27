from app.api.application.prompt_builders.patent import (
    WhitespaceSearchV2Phase1PromptBuilder,
)


class TestWhitespaceSearchV2Phase1PromptBuilder:
    """
    テストクラス（特許ホワイトスペース探索 Ver.2 Phase1 プロンプトビルダー）

    テスト内容:
    - システムプロンプトが正しく生成されるか
    - ユーザープロンプトが正しく生成されるか
    """

    def test_build_system_prompt(self) -> None:
        """
        正常系-システムプロンプト生成

        Verifies that:
            - システムプロンプトが文字列として返されること
            - 期待される内容が含まれていること
        """

        builder = WhitespaceSearchV2Phase1PromptBuilder()
        system_prompt = builder.build_system_prompt()

        assert isinstance(system_prompt, str)
        assert len(system_prompt) > 0
        assert "構成要件" in system_prompt
        assert "○" in system_prompt or "△" in system_prompt or "×" in system_prompt
        assert "JSON" in system_prompt

    def test_build_user_prompt(self) -> None:
        """
        正常系-ユーザープロンプト生成

        Verifies that:
            - ユーザープロンプトが正しく生成されること
            - 仮請求項と特許情報が含まれること
        """

        builder = WhitespaceSearchV2Phase1PromptBuilder()
        provisional_claims = [
            "【請求項1】画像認識技術を用いた自動運転システム",
            "【請求項2】前記画像認識技術は、深層学習モデルを使用する",
        ]
        patents = [
            {
                "patent_number": "JP2024-123456",
                "title": "AI搭載の自動運転システム",
                "abstract": "人工知能を活用した高精度な自動運転制御システム",
                "claims": "【請求項1】画像認識モジュールと制御モジュールを備える自動運転システム",
            },
            {
                "patent_number": "JP2024-234567",
                "title": "深層学習による物体検出装置",
                "abstract": "深層学習を用いた物体検出技術",
                "claims": "【請求項1】ニューラルネットワークを用いた物体検出装置",
            },
        ]

        prompt = builder.build_user_prompt(
            provisional_claims=provisional_claims, patents=patents
        )

        # 検証: 必要な要素が含まれているか
        assert isinstance(prompt, str)
        assert len(prompt) > 0
        assert "【請求項1】画像認識技術を用いた自動運転システム" in prompt
        assert "【請求項2】前記画像認識技術は、深層学習モデルを使用する" in prompt
        assert "JP2024-123456" in prompt
        assert "JP2024-234567" in prompt
        assert "AI搭載の自動運転システム" in prompt
        assert "深層学習による物体検出装置" in prompt

    def test_build_user_prompt_empty_patents(self) -> None:
        """
        正常系-空の特許リスト

        Verifies that:
            - 空の特許リストでも正しくプロンプトが生成されること
        """

        builder = WhitespaceSearchV2Phase1PromptBuilder()
        provisional_claims = ["テスト請求項"]
        patents = []

        prompt = builder.build_user_prompt(
            provisional_claims=provisional_claims, patents=patents
        )

        assert isinstance(prompt, str)
        assert "テスト請求項" in prompt
