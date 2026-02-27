from enum import Enum

from sqlalchemy.dialects.postgresql import ENUM as PG_ENUM

__all__ = [
    "BaseEnum",
]


class BaseEnum(str, Enum):
    """
    Enum基底クラス

    SQLAlchemyとの統合を提供します。
    """

    @classmethod
    def sa_enum_type(cls) -> PG_ENUM:
        """
        SQLAlchemy Enum型を取得します。

        Returns:
            Enum型
        """
        return PG_ENUM(
            *[e.value for e in cls],
            name=cls.sa_enum_name(),
            create_type=False,
            checkfirst=True,
        )

    @classmethod
    def sa_enum_name(cls) -> str:
        """
        SQLAlchemy Enum名を取得します。

        Returns:
            Enum名

        Raises:
            NotImplementedError: サブクラスで実装されていない場合
        """
        raise NotImplementedError("Subclasses must implement sa_enum_name")
