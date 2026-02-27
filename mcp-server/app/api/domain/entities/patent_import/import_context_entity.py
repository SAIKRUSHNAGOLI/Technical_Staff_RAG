from pydantic import BaseModel, Field

from app.enums import ExtractionMethod, ExtractionMode, SourceType

__all__ = [
    "PatentImportContextEntity",
]


class PatentImportContextEntity(BaseModel):
    """
    特許インポートコンテキストエンティティ

    特許データのインポートに関する基本情報を表します。
    """

    patent_id: int | None = Field(
        default=None,
        description="特許ID（成功時のみ設定される）",
    )
    patent_number: str = Field(
        ...,
        description="特許番号",
    )
    source_type: SourceType = Field(
        ...,
        description="ソースタイプ",
    )
    source_path: str = Field(
        ...,
        description="ソースパス",
    )
    extraction_mode: ExtractionMode | None = Field(
        default=None,
        description="抽出モード（text/vision）PDFの場合のみ使用",
    )
    extraction_method: ExtractionMethod | None = Field(
        default=None,
        description="抽出方法（PDFの場合のみ使用）",
    )
    temperature: float = Field(
        ...,
        description="温度パラメータ（0.0-2.0）",
    )
