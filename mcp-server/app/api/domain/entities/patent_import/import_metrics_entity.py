from datetime import datetime

from pydantic import BaseModel, Field

__all__ = [
    "ImportMetricsEntity",
]


class ImportMetricsEntity(BaseModel):
    """
    インポートメトリクスエンティティ

    特許データのインポート処理のパフォーマンス情報を表します。
    """

    pdf_size_bytes: int | None = Field(
        default=None,
        description="PDFファイルサイズ（バイト）",
    )
    started_at: datetime = Field(
        ...,
        description="処理開始時刻",
    )
    completed_at: datetime | None = Field(
        default=None,
        description="処理完了時刻",
    )
    processing_time_seconds: float | None = Field(
        default=None,
        description="処理時間（秒）",
    )
    claims_count: int | None = Field(
        default=None,
        description="抽出された請求項数",
    )
    claim_items_count: int | None = Field(
        default=None,
        description="抽出された構成要素数",
    )
