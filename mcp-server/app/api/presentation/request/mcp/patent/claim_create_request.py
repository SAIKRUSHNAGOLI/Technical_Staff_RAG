from pydantic import BaseModel, Field

__all__ = [
    "ClaimCreateRequest",
]


class ClaimCreateRequest(BaseModel):
    """
    リクエストデータ（特許請求項作成ツール）
    """

    patent_numbers: list[str] = Field(
        ...,
        description="参考特許番号のリスト（例: ['JP2021-123456', 'JP2020-987654']）",
        min_length=1,
    )
    invention_description: str = Field(
        ...,
        description="新規発明の詳細説明（技術内容、特徴、効果など）",
        min_length=10,
    )
    invention_title: str | None = Field(
        default=None,
        description="発明の名称（オプション）",
    )
    temperature: float = Field(
        default=0.1,
        ge=0.0,
        le=2.0,
        description="温度パラメータ（0.0-2.0、低いほど決定論的）",
    )
