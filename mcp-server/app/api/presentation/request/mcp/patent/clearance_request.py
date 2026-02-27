from pydantic import BaseModel, Field

__all__ = [
    "ClearanceRequest",
]


class ClearanceRequest(BaseModel):
    """
    リクエストデータ（特許クリアランス分析ツール）
    """

    invention_claims: str = Field(
        ...,
        description="発明製品の請求項（構成表）および要件（テキスト形式）",
        min_length=10,
    )
    target_patent_numbers: list[str] = Field(
        ...,
        description="クリアランス対象特許番号リスト（例: ['JP2021-123456', 'JP2020-987654']）",
        min_length=1,
        max_length=20,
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
