from pydantic import BaseModel, Field

__all__ = [
    "ClaimImageSchema",
]


class ClaimImageSchema(BaseModel):
    """
    請求項画像スキーマ

    - Azure AI Searchから取得した画像データ（クリアランス分析用）
    - PDFから抽出した画像データ（請求項抽出用）
    """

    # 共通フィールド
    image_data: str = Field(..., description="画像データ（Base64エンコード文字列）")
    image_format: str = Field(
        ..., description="画像カテゴリ（Drawing, ChemicalFormula等）"
    )
    reference_tag: str | None = Field(
        default=None,
        description="参照タグ（【化1】、【図1】等）",
    )

    # クリアランス分析用（Azure AI Searchから取得）
    filename: str | None = Field(
        default=None,
        description="画像ファイル名（例: 0007748603000001.tif）",
    )
    file_extension: str | None = Field(
        default=None,
        description="ファイル拡張子（tif, png, jpg等、MIMEタイプ判定用）",
    )

    # PDF抽出用（PDFから直接抽出した画像の位置情報）
    page_number: int | None = Field(default=None, description="PDFページ番号")
    position_x: float | None = Field(default=None, description="画像のX座標")
    position_y: float | None = Field(default=None, description="画像のY座標")
    width: float | None = Field(default=None, description="画像の幅")
    height: float | None = Field(default=None, description="画像の高さ")
