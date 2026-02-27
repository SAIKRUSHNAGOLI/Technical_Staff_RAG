from sqlalchemy import Column, Float, ForeignKey, Integer, LargeBinary, String
from sqlalchemy.orm import relationship

from app.models.base_model import BaseModel


class PatentClaimImage(BaseModel):
    """
    特許請求項画像モデル

    PDFから抽出された化学構造式などの画像を管理します。
    """

    __tablename__ = "patent_claim_images"

    id = Column(Integer, primary_key=True, index=True, comment="画像ID")
    patent_id = Column(
        Integer,
        ForeignKey("patents.id"),
        nullable=False,
        index=True,
        comment="特許ID",
    )
    claim_id = Column(
        Integer,
        ForeignKey("patent_claims.id"),
        nullable=True,
        index=True,
        comment="請求項ID",
    )
    claim_item_id = Column(
        Integer,
        ForeignKey("patent_claim_items.id"),
        nullable=True,
        comment="請求項構成要素ID",
    )
    image_data = Column(LargeBinary, nullable=False, comment="画像データ（バイナリ）")
    image_format = Column(
        String(10), nullable=False, comment="画像形式（png, jpeg, tiff等）"
    )
    page_number = Column(Integer, nullable=False, comment="ページ番号")
    position_x = Column(Float, nullable=False, comment="X座標")
    position_y = Column(Float, nullable=False, comment="Y座標")
    width = Column(Float, nullable=False, comment="画像幅（ピクセル）")
    height = Column(Float, nullable=False, comment="画像高さ（ピクセル）")
    reference_tag = Column(
        String(50),
        nullable=True,
        index=True,
        comment="参照タグ（[化1], [化2], [図1]等）",
    )

    # リレーション
    patent = relationship("Patent", back_populates="claim_images")
    claim = relationship("PatentClaim", back_populates="images")
    claim_item = relationship("PatentClaimItem", back_populates="images")

    def __repr__(self) -> str:
        return (
            f"<PatentClaimImage(id={self.id}, "
            f"patent_id={self.patent_id}, "
            f"reference_tag={self.reference_tag}, "
            f"page={self.page_number})>"
        )

    @classmethod
    def _get_key_fields(cls) -> list[str]:
        """
        キーフィールドを返す（ユニーク制約用）

        Returns:
            キーフィールド
        """
        # 画像は重複して登録される可能性があるため、空リストを返す
        return []
