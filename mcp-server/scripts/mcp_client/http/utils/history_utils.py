"""
特許インポート履歴記録のユーティリティ関数
"""

import json
from datetime import datetime
from pathlib import Path

from app.api.domain.entities.patent_import import (
    ImportMetricsEntity,
    ImportResultEntity,
    PatentImportContextEntity,
)
from app.models.patent_import_history import PatentImportHistory

__all__ = [
    "create_history_record",
    "save_error_to_file",
]


def create_history_record(
    context: PatentImportContextEntity,
    result: ImportResultEntity,
    metrics: ImportMetricsEntity,
) -> PatentImportHistory:
    """
    特許インポート履歴レコードを作成する

    Args:
        context: インポートコンテキスト情報
        result: インポート結果情報
        metrics: インポートメトリクス情報

    Returns:
        PatentImportHistory: 履歴レコード

    Examples:
        >>> context = PatentImportContextEntity(
        ...     patent_id=1,
        ...     patent_number="JP2023123456",
        ...     source_type=SourceType.LOCAL_PDF,
        ...     source_path="/path/to/pdf",
        ...     extraction_mode=ExtractionMode.TEXT,
        ...     temperature=0.1,
        ...     mcp_server_url="http://localhost:8000",
        ... )
        >>> result = ImportResultEntity(
        ...     status=ImportStatus.SUCCESS,
        ...     is_overwrite=False,
        ...     error_message=None,
        ... )
        >>> metrics = ImportMetricsEntity(
        ...     pdf_size_bytes=1024,
        ...     started_at=datetime.now(),
        ...     completed_at=datetime.now(),
        ...     processing_time_seconds=1.5,
        ...     claims_count=3,
        ...     claim_items_count=10,
        ... )
        >>> history = create_history_record(context, result, metrics)
    """
    return PatentImportHistory(
        patent_id=context.patent_id,
        patent_number=context.patent_number,
        source_type=context.source_type,
        source_path=context.source_path,
        extraction_mode=context.extraction_mode,
        extraction_method=context.extraction_method,
        temperature=context.temperature,
        status=result.status,
        is_overwrite=result.is_overwrite,
        error_message=result.error_message,
        pdf_size_bytes=metrics.pdf_size_bytes,
        started_at=metrics.started_at,
        completed_at=metrics.completed_at,
        processing_time_seconds=metrics.processing_time_seconds,
        claims_count=metrics.claims_count,
        claim_items_count=metrics.claim_items_count,
    )


def save_error_to_file(
    error_list: list[dict[str, str]],
    output_dir: Path = Path("."),
) -> Path:
    """
    エラーリストをJSONL形式でファイルに保存する

    Args:
        error_list: エラー情報のリスト
            [{"path": "...", "error": "...", "timestamp": "..."}, ...]
        output_dir: 出力ディレクトリ

    Returns:
        Path: 保存したファイルのパス

    Examples:
        >>> errors = [
        ...     {"path": "test.pdf", "error": "File not found", "timestamp": "2024-01-01T00:00:00"}
        ... ]
        >>> file_path = save_error_to_file(errors)
        >>> print(file_path)
        failed_patents_20240101_000000.jsonl
    """

    # ファイル名生成（タイムスタンプ付き）
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_path = output_dir / f"failed_patents_{timestamp}.jsonl"

    # JSONL形式で保存
    output_dir.mkdir(parents=True, exist_ok=True)
    with open(file_path, "w", encoding="utf-8") as f:
        for error_entry in error_list:
            f.write(json.dumps(error_entry, ensure_ascii=False) + "\n")

    return file_path
