from typing import Optional

from pydantic import BaseModel, Field

__all__ = [
    "KeywordClearanceRequest",
    "KeywordSchema",
    "KeywordClearanceSchema",
]


class KeywordSchema(BaseModel):
    """
    キーワードスキーマ
    """

    base: str = Field(..., description="ベースキーワード")
    top_concept: list[str] = Field(
        default_factory=list, description="上位概念のリスト"
    )
    bottom_concept: list[str] = Field(
        default_factory=list, description="下位概念のリスト"
    )
    synonym: list[str] = Field(default_factory=list, description="同義語のリスト")


class KeywordClearanceSchema(BaseModel):
    """
    キーワードクリアランススキーマ
    """

    title: str = Field(..., description="記載名")
    category: str = Field(
        ...,
        description="カテゴリー（MOLECULAR_STRUCTURE, COMPOSITION, MORPHOLOGICAL_STRUCTURE, PROPERTY, PROCESS, OTHER）",
    )
    keyword: KeywordSchema = Field(..., description="キーワード情報")
    importance: float = Field(
        ..., ge=0.0, le=1.0, description="重要度（0.0-1.0）"
    )


class KeywordClearanceRequest(BaseModel):
    """
    リクエストデータ（キーワード特許クリアランス分析ツール）
    """

    invention_claims: str = Field(
        ...,
        description="発明製品の請求項（構成表）および要件（テキスト形式）",
        min_length=10,
    )
    keywords: list[KeywordClearanceSchema] = Field(
        ...,
        description="キーワード情報のリスト",
        min_length=1,
    )
    target_patent_numbers: Optional[list[str]] = Field(
        default=None,
        description="クリアランス対象特許番号リスト（例: ['JP2021-123456', 'JP2020-987654']）。省略時はベクトル検索で類似特許を自動抽出（最大1000件）",
        max_length=1000,
    )
    temperature: float = Field(
        default=0.1,
        ge=0.0,
        le=2.0,
        description="温度パラメータ（0.0-2.0、低いほど決定論的）",
    )
    use_latest_analysis: bool = Field(
        default=False,
        description="このパラメータは無視されます（後方互換性のため残しています）",
    )
