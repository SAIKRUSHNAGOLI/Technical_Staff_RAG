from pydantic import BaseModel, Field

from app.enums import ExtractionMethod

from .claim_entity import ClaimEntity

__all__ = [
    "ClaimTableEntity",
]


class ClaimTableEntity(BaseModel):
    """
    請求項表（構成表）エンティティ

    特許の請求項とその構成要素を階層構造で表現します。

    階層構造:
        ClaimTableEntity（構成表）
          └─ claims: list[ClaimEntity]（請求項のリスト）
               └─ claim_items: list[ClaimItemEntity]（構成要素のリスト）

    使用パターン:
        1. シンプルな分析（独立請求項1つのみ）:
           - claims リストに1つの ClaimEntity
           - 侵害分析の基本形

        2. 詳細な分析（複数の請求項を扱う場合）:
           - claims リストに複数の ClaimEntity
           - 複数の独立請求項や従属請求項を含む場合
           - 請求項ごとに構成要素をグループ化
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
    claims: list[ClaimEntity] = Field(
        default_factory=list,
        description="請求項のリスト",
    )
    summary: str | None = Field(default=None, description="全体の概要")
    extraction_method: ExtractionMethod | None = Field(
        default=None,
        description="実際の抽出方法（text_embedded/ocr/vision_api）",
    )
