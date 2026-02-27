from pydantic import BaseModel, Field

from .schema import ClaimSchema

__all__ = [
    "ClaimCreateResponse",
]


class ClaimCreateResponse(BaseModel):
    """
    レスポンスデータ（特許請求項作成ツール）
    """

    patent_number: str | None = Field(
        default=None, description="特許番号（新規作成のため通常はnull）"
    )
    title: str | None = Field(default=None, description="発明の名称")
    claims: list[ClaimSchema] = Field(
        default_factory=list,
        description="作成された請求項のリスト",
    )
    summary: str | None = Field(default=None, description="全体の概要")
