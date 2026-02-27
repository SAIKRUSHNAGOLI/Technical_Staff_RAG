from pydantic import BaseModel, Field

from app.enums import ExtractionMethod

from .schema import ClaimExtractSchema

__all__ = [
    "ClaimExtractResponse",
]


class ClaimExtractResponse(BaseModel):
    """
    レスポンスデータ（特許請求項抽出ツール）
    """

    patent_code: str | None = Field(default=None, description="特許コード")
    patent_number: str | None = Field(default=None, description="特許番号")
    kind_code: str | None = Field(
        default=None,
        description="公報種別コード（A1, A2, B2等）",
    )
    title: str | None = Field(default=None, description="発明の名称")
    application_date: str | None = Field(
        default=None,
        description="出願日（YYYY-MM-DD）",
    )
    publication_date: str | None = Field(
        default=None,
        description="公開日（YYYY-MM-DD）",
    )
    registration_date: str | None = Field(
        default=None,
        description="登録日（YYYY-MM-DD）",
    )
    applicant: str | None = Field(default=None, description="出願人")
    inventor: str | None = Field(default=None, description="発明者")
    claims: list[ClaimExtractSchema] = Field(
        default_factory=list,
        description="請求項のリスト",
    )
    summary: str | None = Field(default=None, description="全体の概要")
    extraction_method: ExtractionMethod | None = Field(
        default=None,
        description="抽出方法（text_embedded/ocr/vision_api）",
    )
