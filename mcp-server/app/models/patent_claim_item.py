from sqlalchemy import ARRAY, Column, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.models.base_model import BaseModel

__all__ = [
    "PatentClaimItem",
]


class PatentClaimItem(BaseModel):
    """
    特許請求項構成要素モデル

    請求項を構成する個々の要素を格納します。

    主な情報:
    - 構成要素番号（例: 1, 1-1, 1-2）
    - 構成要素の説明
    - 参照符号のリスト（図面の符号）

    リレーション:
    - claim: 紐づく請求項情報 (N:1)
    """

    __tablename__ = "patent_claim_items"

    claim_id = Column(
        Integer,
        ForeignKey("patent_claims.id"),
        nullable=False,
        index=True,
        comment="請求項ID",
    )
    item_number = Column(String(20), nullable=False, comment="構成要素番号")
    description = Column(Text, nullable=False, comment="構成要素の説明")
    reference_numbers = Column(ARRAY(String), comment="参照符号のリスト")

    # リレーションシップ
    claim = relationship(
        "PatentClaim",
        back_populates="claim_items",
    )
    images = relationship(
        "PatentClaimImage",
        back_populates="claim_item",
        cascade="all, delete-orphan",
    )

    def _get_key_fields(self) -> list[str]:
        """
        重要フィールドを取得する

        Returns:
            重要フィールド
        """
        return [
            "claim_id",
            "item_number",
        ]
