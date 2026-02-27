from sqlalchemy import Column, Date, String, Text
from sqlalchemy.orm import relationship

from app.models.base_model import BaseModel

__all__ = [
    "Patent",
]


class Patent(BaseModel):
    """
    特許情報モデル

    特許PDFから抽出された特許の基本情報を格納します。

    主な情報:
    - 特許番号、発明の名称、全体概要
    - 出願日、公開日、登録日
    - 出願人、発明者

    リレーション:
    - claims: 特許請求項のリスト (1:N)
    - import_histories: インポート履歴のリスト (1:N)
    """

    __tablename__ = "patents"

    patent_code = Column(
        String(50),
        unique=True,
        nullable=False,
        index=True,
        comment="特許コード",
    )
    patent_number = Column(
        String(50),
        nullable=False,
        index=True,
        comment="特許番号",
    )
    kind_code = Column(String(10), comment="公報種別コード（A1, A2, B2等）")
    title = Column(String(500), nullable=False, comment="発明の名称")
    summary = Column(Text, comment="全体の概要")
    application_date = Column(Date, comment="出願日")
    publication_date = Column(Date, comment="公開日")
    registration_date = Column(Date, comment="登録日")
    applicant = Column(String(500), comment="出願人")
    inventor = Column(String(500), comment="発明者")

    # リレーションシップ
    claims = relationship(
        "PatentClaim",
        back_populates="patent",
        cascade="all, delete-orphan",
    )
    claim_images = relationship(
        "PatentClaimImage",
        back_populates="patent",
        cascade="all, delete-orphan",
    )
    import_histories = relationship(
        "PatentImportHistory",
        back_populates="patent",
        foreign_keys="[PatentImportHistory.patent_id]",
    )

    def _get_key_fields(self) -> list[str]:
        """
        重要フィールドを取得する

        Returns:
            重要フィールド
        """
        return [
            "patent_code",
            "patent_number",
            "title",
        ]
