from pydantic import BaseModel, Field

__all__ = [
    "WhitespaceClearanceRequest",
]


class WhitespaceClearanceRequest(BaseModel):
    """
    リクエストデータ（ホワイトスペース / クリアランス分析ツール）
    """

    provisional_claims: list[str] = Field(
        ...,
        description="仮請求項リスト",
        min_length=1,
    )
    target_patent_numbers: list[str] = Field(
        ...,
        description="比較対象特許番号リスト（例: ['JP2021-123456', 'JP2020-987654']）",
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
