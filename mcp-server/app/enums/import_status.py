from app.enums.base_enum import BaseEnum

__all__ = [
    "ImportStatus",
]


class ImportStatus(BaseEnum):
    """
    インポート処理ステータス
    """

    SUCCESS = "success"  # 成功
    ERROR = "error"  # エラー
    SKIPPED = "skipped"  # スキップ（既存データあり）

    @classmethod
    def sa_enum_name(cls) -> str:
        return "importstatus"
