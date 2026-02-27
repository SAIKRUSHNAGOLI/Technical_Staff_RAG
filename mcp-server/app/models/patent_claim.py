from sqlalchemy import ARRAY, Column, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.enums.claim_type import ClaimType
from app.models.base_model import BaseModel

__all__ = [
    "PatentClaim",
]


class PatentClaim(BaseModel):
    """
    特許請求項モデル

    特許の個々の請求項情報を格納します。

    主な情報:
    - 請求項番号、請求項全文
    - 請求項種別（独立請求項/従属請求項）
    - 従属元請求項番号リスト
    - 請求項概要

    リレーション:
    - patent: 紐づく特許情報 (N:1)
    - claim_items: 構成要素のリスト (1:N)
    """

    __tablename__ = "patent_claims"

    patent_id = Column(
        Integer,
        ForeignKey("patents.id"),
        nullable=False,
        index=True,
        comment="特許ID",
    )
    claim_number = Column(String(20), nullable=False, comment="請求項番号")
    claim_text = Column(Text, nullable=False, comment="請求項全文")
    claim_type = Column(
        Enum(ClaimType, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        comment="請求項種別",
    )
    dependent_claim_numbers = Column(ARRAY(String), comment="従属元請求項番号リスト")
    summary = Column(Text, comment="請求項概要")

    # リレーションシップ
    patent = relationship(
        "Patent",
        back_populates="claims",
    )
    claim_items = relationship(
        "PatentClaimItem",
        back_populates="claim",
        cascade="all, delete-orphan",
    )
    images = relationship(
        "PatentClaimImage",
        back_populates="claim",
        cascade="all, delete-orphan",
    )

    def _get_key_fields(self) -> list[str]:
        """
        重要フィールドを取得する

        Returns:
            重要フィールド
        """
        return [
            "patent_id",
            "claim_number",
            "claim_type",
        ]
