from pydantic import BaseModel, Field

from app.enums import ImportStatus

__all__ = [
    "ImportResultEntity",
]


class ImportResultEntity(BaseModel):
    """
    インポート結果エンティティ

    特許データのインポート結果情報を表します。
    """

    status: ImportStatus = Field(
        ...,
        description="処理ステータス（success/error）",
    )
    is_overwrite: bool = Field(
        ...,
        description="上書きフラグ",
    )
    error_message: str | None = Field(
        default=None,
        description="エラーメッセージ（エラー時のみ）",
    )
