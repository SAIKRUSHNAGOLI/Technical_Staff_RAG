from app.api.application.prompt_builders.patent import FeatureEvaluationPromptBuilder
from app.enums import ProductFeatureCategory


class TestFeatureEvaluationPromptBuilder:
    """
    テストクラス（製品特徴評価プロンプトビルダー）

    テスト内容:
    - システムプロンプトが正しく生成されるか
    - ユーザープロンプトが正しく生成されるか
    - カテゴリリストが動的に処理されるか
    """

    def test_build_system_prompt_default_categories(self) -> None:
        """
        正常系-システムプロンプト生成（デフォルトカテゴリ）

        Verifies that:
            - システムプロンプトが文字列として返されること
            - デフォルトのカテゴリが含まれていること
        """

        builder = FeatureEvaluationPromptBuilder()
        system_prompt = builder.build_system_prompt()

        assert isinstance(system_prompt, str)
        assert len(system_prompt) > 0

        # デフォルトカテゴリの確認
        assert "分子構造" in system_prompt
        assert "組成" in system_prompt
        assert "形態・外見構造" in system_prompt
        assert "物性・特性" in system_prompt
        assert "製法" in system_prompt
        assert "その他" in system_prompt

        # プロンプトの重要要素が含まれているか
        assert "特許" in system_prompt
        assert "JSON" in system_prompt
        assert "match_score" in system_prompt

    def test_build_system_prompt_custom_categories(self) -> None:
        """
        正常系-システムプロンプト生成（カスタムカテゴリ）

        Verifies that:
            - カスタムカテゴリを指定できること
            - 指定したカテゴリが含まれること
        """

        builder = FeatureEvaluationPromptBuilder()
        custom_categories = ["カテゴリA", "カテゴリB", "カテゴリC"]
        system_prompt = builder.build_system_prompt(categories=custom_categories)

        assert isinstance(system_prompt, str)
        assert "カテゴリA" in system_prompt
        assert "カテゴリB" in system_prompt
        assert "カテゴリC" in system_prompt

    def test_build_user_prompt_basic(self) -> None:
        """
        正常系-ユーザープロンプト生成（基本）

        Verifies that:
            - ユーザープロンプトが正しく生成されること
            - 入力データが含まれること
        """

        builder = FeatureEvaluationPromptBuilder()
        invention_claims = "感光性ポリイミド前駆体組成物であって..."
        claim_number = "1"
        claim_content = "ポリイミド前駆体と光酸発生剤を含む組成物"

        user_prompt = builder.build_user_prompt(
            invention_claims=invention_claims,
            claim_number=claim_number,
            claim_content=claim_content,
        )

        assert isinstance(user_prompt, str)
        assert len(user_prompt) > 0

        # 入力データの確認
        assert invention_claims in user_prompt
        assert claim_number in user_prompt
        assert claim_content in user_prompt

        # デフォルトカテゴリの確認
        assert "分子構造" in user_prompt
        assert "組成" in user_prompt

    def test_build_user_prompt_custom_categories(self) -> None:
        """
        正常系-ユーザープロンプト生成（カスタムカテゴリ）

        Verifies that:
            - カスタムカテゴリでプロンプトが生成されること
        """

        builder = FeatureEvaluationPromptBuilder()
        invention_claims = "テスト請求項"
        claim_number = "1"
        claim_content = "テスト内容"
        custom_categories = ["テストカテゴリ1", "テストカテゴリ2"]

        user_prompt = builder.build_user_prompt(
            invention_claims=invention_claims,
            claim_number=claim_number,
            claim_content=claim_content,
            categories=custom_categories,
        )

        assert "テストカテゴリ1" in user_prompt
        assert "テストカテゴリ2" in user_prompt

    def test_build_user_prompt_long_text(self) -> None:
        """
        正常系-長いテキストの処理

        Verifies that:
            - 長いテキストも正しくプロンプトに含まれること
        """

        builder = FeatureEvaluationPromptBuilder()

        # 長いテキストを生成
        long_claims = "長い請求項テキスト " * 100
        long_content = "長い内容テキスト " * 100

        user_prompt = builder.build_user_prompt(
            invention_claims=long_claims,
            claim_number="1",
            claim_content=long_content,
        )

        # 長いテキストが含まれていることを確認
        assert long_claims in user_prompt
        assert long_content in user_prompt

    def test_build_prompts_consistency(self) -> None:
        """
        正常系-プロンプトの一貫性

        Verifies that:
            - システムプロンプトとユーザープロンプトのカテゴリが一致すること
        """

        builder = FeatureEvaluationPromptBuilder()
        categories = ProductFeatureCategory.values()

        system_prompt = builder.build_system_prompt(categories=categories)
        user_prompt = builder.build_user_prompt(
            invention_claims="test",
            claim_number="1",
            claim_content="test",
            categories=categories,
        )

        # すべてのカテゴリが両方のプロンプトに含まれているか
        for category in categories:
            assert category in system_prompt
            assert category in user_prompt

    def test_build_prompt_with_special_characters(self) -> None:
        """
        正常系-特殊文字を含むテキスト

        Verifies that:
            - 特殊文字を含むテキストが正しく処理されること
        """

        builder = FeatureEvaluationPromptBuilder()

        invention_claims = "特許請求項「…」、\n改行あり\tタブあり"
        claim_content = "化学式：CH₃、温度：25℃、記号：±、©"

        user_prompt = builder.build_user_prompt(
            invention_claims=invention_claims,
            claim_number="1",
            claim_content=claim_content,
        )

        # 特殊文字が保持されているか
        assert "「…」" in user_prompt
        assert "CH₃" in user_prompt
        assert "25℃" in user_prompt
        assert "±" in user_prompt

    def test_empty_categories_list(self) -> None:
        """
        異常系-空のカテゴリリスト

        Verifies that:
            - 空のカテゴリリストでもエラーが発生しないこと
        """

        builder = FeatureEvaluationPromptBuilder()

        # 空リストでもプロンプトは生成される
        system_prompt = builder.build_system_prompt(categories=[])
        user_prompt = builder.build_user_prompt(
            invention_claims="test",
            claim_number="1",
            claim_content="test",
            categories=[],
        )

        assert isinstance(system_prompt, str)
        assert isinstance(user_prompt, str)
