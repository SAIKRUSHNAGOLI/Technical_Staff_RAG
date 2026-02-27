from app.enums import ProductFeatureCategory


class TestProductFeatureCategory:
    """
    テストクラス（製品特徴カテゴリEnum）

    テスト内容:
    - Enumの値が正しく定義されているか
    - values()メソッドが正しく動作するか
    - names()メソッドが正しく動作するか
    """

    def test_enum_values(self) -> None:
        """
        正常系-Enum値の確認

        Verifies that:
            - すべてのカテゴリが正しく定義されていること
            - 値が期待通りの日本語文字列であること
        """

        assert ProductFeatureCategory.MOLECULAR_STRUCTURE.value == "分子構造"
        assert ProductFeatureCategory.COMPOSITION.value == "組成"
        assert ProductFeatureCategory.MORPHOLOGY.value == "形態・外見構造"
        assert ProductFeatureCategory.PROPERTIES.value == "物性・特性"
        assert ProductFeatureCategory.MANUFACTURING.value == "製法"
        assert ProductFeatureCategory.OTHER.value == "その他"

    def test_values_method(self) -> None:
        """
        正常系-values()メソッド

        Verifies that:
            - values()メソッドがすべてのカテゴリ値をリストで返すこと
            - 正しい数のカテゴリが返されること
            - すべての値が文字列であること
        """

        values = ProductFeatureCategory.values()

        assert isinstance(values, list)
        assert len(values) == 6
        assert "分子構造" in values
        assert "組成" in values
        assert "形態・外見構造" in values
        assert "物性・特性" in values
        assert "製法" in values
        assert "その他" in values

        # すべて文字列であること
        for value in values:
            assert isinstance(value, str)

    def test_names_method(self) -> None:
        """
        正常系-names()メソッド

        Verifies that:
            - names()メソッドがすべてのカテゴリ名をリストで返すこと
            - 正しい数のカテゴリ名が返されること
        """

        names = ProductFeatureCategory.names()

        assert isinstance(names, list)
        assert len(names) == 6
        assert "MOLECULAR_STRUCTURE" in names
        assert "COMPOSITION" in names
        assert "MORPHOLOGY" in names
        assert "PROPERTIES" in names
        assert "MANUFACTURING" in names
        assert "OTHER" in names

    def test_enum_iteration(self) -> None:
        """
        正常系-Enumのイテレーション

        Verifies that:
            - Enumがイテレート可能であること
            - すべてのメンバーが取得できること
        """

        members = list(ProductFeatureCategory)

        assert len(members) == 6
        assert ProductFeatureCategory.MOLECULAR_STRUCTURE in members
        assert ProductFeatureCategory.COMPOSITION in members
        assert ProductFeatureCategory.MORPHOLOGY in members
        assert ProductFeatureCategory.PROPERTIES in members
        assert ProductFeatureCategory.MANUFACTURING in members
        assert ProductFeatureCategory.OTHER in members

    def test_enum_comparison(self) -> None:
        """
        正常系-Enumの比較

        Verifies that:
            - 同じEnum値が等しいこと
            - 異なるEnum値が等しくないこと
        """

        assert (
            ProductFeatureCategory.MOLECULAR_STRUCTURE
            == ProductFeatureCategory.MOLECULAR_STRUCTURE
        )
        assert (
            ProductFeatureCategory.MOLECULAR_STRUCTURE
            != ProductFeatureCategory.COMPOSITION
        )

    def test_enum_str_inheritance(self) -> None:
        """
        正常系-str型の継承

        Verifies that:
            - Enumがstrを継承していること
            - 文字列として使用できること
        """

        category = ProductFeatureCategory.MOLECULAR_STRUCTURE

        # str型として使用可能
        assert isinstance(category, str)
        assert category.value == "分子構造"

        # 文字列連結が可能（.valueを使用）
        result = f"カテゴリ: {category.value}"
        assert result == "カテゴリ: 分子構造"

        # Enum自体の比較
        assert category == ProductFeatureCategory.MOLECULAR_STRUCTURE
