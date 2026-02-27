from pydantic import BaseModel, Field

from app.api.domain.entities.patent.clearance import ComparisonTableEntity

__all__ = [
    "BasePatentItemEntity",
]


class BasePatentItemEntity(BaseModel):
    """
    特許項目基底エンティティ
    """

    patent_number: str = Field(..., description="特許番号")
    patent_code: str = Field(..., description="特許コード（例: JP7748603）")
    patent_title: str = Field(..., description="特許の名称")
    summary: str = Field(..., description="要約説明")
    google_patents_url: str = Field(
        default="",
        description="Google Patents URL（存在する場合）",
    )
    comparison_tables: list[ComparisonTableEntity] = Field(
        default_factory=list,
        description="詳細対比表",
    )
