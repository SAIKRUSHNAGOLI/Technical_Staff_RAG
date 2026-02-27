import enum

__all__ = [
    "ProductFeatureCategory",
]


class ProductFeatureCategory(str, enum.Enum):
    """
    製品特徴カテゴリ

    開発製品の特徴を評価するためのカテゴリを定義します。
    特許クリアランス分析において、製品の特徴をカテゴリ別に整理して評価する際に使用します。
    """

    MOLECULAR_STRUCTURE = "分子構造"
    COMPOSITION = "組成"
    MORPHOLOGY = "形態・外見構造"
    PROPERTIES = "物性・特性"
    MANUFACTURING = "製法"
    OTHER = "その他"

    @classmethod
    def values(cls) -> list[str]:
        """
        全カテゴリ値をリストで取得

        Returns:
            カテゴリ値のリスト
        """
        return [item.value for item in cls]

    @classmethod
    def names(cls) -> list[str]:
        """
        全カテゴリ名をリストで取得

        Returns:
            カテゴリ名のリスト
        """
        return [item.name for item in cls]
