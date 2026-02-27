from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.enums.extraction_method import ExtractionMethod
from app.enums.extraction_mode import ExtractionMode
from app.enums.import_status import ImportStatus
from app.enums.source_type import SourceType
from app.models.base_model import BaseModel

__all__ = [
    "PatentImportHistory",
]


class PatentImportHistory(BaseModel):
    """
    特許インポート履歴モデル

    特許PDFの解析・インポート処理の履歴を記録します。

    主な情報:
    - ソース情報（ローカル/GCS、パス）
    - 抽出設定（モード、温度パラメータ）
    - 処理結果（ステータス、エラー情報）
    - パフォーマンス（処理時間、PDFサイズ）
    - 抽出データ統計（請求項数、構成要素数）

    リレーション:
    - patent: 紐づく特許情報 (N:1、成功時のみ)
    """

    __tablename__ = "patent_import_histories"

    # 特許情報への参照（成功時のみ）
    patent_id = Column(
        Integer,
        ForeignKey("patents.id"),
        nullable=True,
        index=True,
        comment="特許ID（成功時のみ）",
    )
    patent_number = Column(
        String(50),
        nullable=False,
        index=True,
        comment="特許番号",
    )

    # ソース情報
    source_type = Column(
        SourceType.sa_enum_type(),
        nullable=False,
        index=True,
        comment="ソースタイプ（local/gcs）",
    )
    source_path = Column(
        String(1000),
        nullable=False,
        comment="ソースパス（ローカルパスまたはGCS blob名）",
    )

    # 抽出設定
    extraction_mode = Column(
        ExtractionMode.sa_enum_type(),
        nullable=False,
        index=True,
        comment="抽出モード（text/vision）",
    )
    extraction_method = Column(
        ExtractionMethod.sa_enum_type(),
        nullable=True,
        index=True,
        comment="実際の抽出方法（text_embedded/ocr/vision_api）",
    )
    temperature = Column(
        Float,
        nullable=False,
        default=0.0,
        comment="温度パラメータ（0.0-2.0）",
    )

    # 処理結果
    status = Column(
        ImportStatus.sa_enum_type(),
        nullable=False,
        index=True,
        comment="処理ステータス（success/error）",
    )
    is_overwrite = Column(
        Boolean,
        nullable=False,
        default=False,
        comment="上書きフラグ（False=新規登録、True=上書き）",
    )
    error_message = Column(
        Text,
        nullable=True,
        comment="エラーメッセージ",
    )

    # パフォーマンス情報
    pdf_size_bytes = Column(
        Integer,
        nullable=True,
        comment="PDFファイルサイズ（バイト）",
    )
    started_at = Column(
        DateTime(timezone=True),
        nullable=False,
        comment="処理開始時刻",
    )
    completed_at = Column(
        DateTime(timezone=True),
        nullable=True,
        comment="処理完了時刻",
    )
    processing_time_seconds = Column(
        Float,
        nullable=True,
        comment="処理時間（秒）",
    )

    # 抽出データ統計
    claims_count = Column(
        Integer,
        nullable=True,
        comment="抽出された請求項数",
    )
    claim_items_count = Column(
        Integer,
        nullable=True,
        comment="抽出された構成要素数",
    )

    # リレーションシップ
    patent = relationship(
        "Patent",
        foreign_keys=[patent_id],
    )

    def _get_key_fields(self) -> list[str]:
        """
        重要フィールドを取得する

        Returns:
            重要フィールド
        """
        return [
            "patent_number",
            "source_type",
            "extraction_mode",
            "status",
            "extraction_method",
        ]
