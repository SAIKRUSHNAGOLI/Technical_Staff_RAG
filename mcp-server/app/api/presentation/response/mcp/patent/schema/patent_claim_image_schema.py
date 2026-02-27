from pydantic import BaseModel, Field

__all__ = [
    "PatentClaimImageSchema",
]


class PatentClaimImageSchema(BaseModel):
    """
    特許請求項画像スキーマ
    """

    claim_number: int = Field(..., description="請求項番号")
    filename: str = Field(..., description="ファイル名")
    category: str = Field(..., description="カテゴリ（Drawing、Formulaなど）")
    image_data: str = Field(..., description="画像データ（Base64エンコード文字列）")
    format: str = Field(default="TIFF", description="画像フォーマット（TIFF、PNGなど）")
