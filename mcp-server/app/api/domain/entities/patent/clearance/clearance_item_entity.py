from pydantic import BaseModel, Field

from .comparison_table_entity import ComparisonTableEntity

__all__ = [
    "ClearanceItemEntity",
]


class ClearanceItemEntity(BaseModel):
    """
    クリアランス対比表項目エンティティ

    一致可能性分析結果の1行を表します。
    """

    patent_number: str = Field(..., description="特許番号")
    patent_code: str = Field(..., description="特許コード（統一形式、例: JP7748603）")
    patent_title: str = Field(..., description="特許の名称")
    infringement_score: int = Field(
        ...,
        ge=0,
        le=100,
        description="一致可能性（0-100のパーセント値）",
    )
    summary: str = Field(..., description="要約説明")
    google_patents_url: str = Field(
        default="",
        description="Google Patents URL（存在する場合）",
    )
    comparison_tables: list[ComparisonTableEntity] = Field(
        default_factory=list,
        description="詳細対比表のリスト",
    )
