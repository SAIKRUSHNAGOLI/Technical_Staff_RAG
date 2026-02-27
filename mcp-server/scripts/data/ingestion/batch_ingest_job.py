import logging
from datetime import datetime
from typing import Any

from scripts.data.ingestion.dependencies import create_ingester

logger = logging.getLogger(__name__)

__all__ = [
    "BatchIngestJob",
]


class BatchIngestJob:
    """
    特許データバッチ投入ジョブ

    このクラスは以下から呼び出される想定:
    - CLIスクリプト (run_batch_ingest.py)
    - Celery Worker
    - Azure Batch Jobs
    - Kubernetes Jobs
    """

    def __init__(
        self,
        prefix: str,
        container: str,
        batch_size: int = 1000,
        skip_existing: bool = True,
        max_files: int | None = None,
        force_reimport: bool = False,
        max_concurrent: int = 5,
        start_index: int | None = None,
        end_index: int | None = None,
    ):
        """
        コンストラクタ

        Args:
            prefix: 処理対象のプレフィックス（例: v2/xmls/）
            container: Blob Storageコンテナ名
            batch_size: Azure AI Searchへの一括登録サイズ
            skip_existing: 既存データをスキップするか
            max_files: 処理する最大ファイル数（テスト用）
            force_reimport: 強制再インポート
            max_concurrent: 最大並列処理数
            start_index: 処理開始ファイル番号（1始まり、包含的）
            end_index: 処理終了ファイル番号（1始まり、包含的）
        """
        self._prefix = prefix
        self._container = container
        self._batch_size = batch_size
        self._skip_existing = skip_existing
        self._max_files = max_files
        self._force_reimport = force_reimport
        self._max_concurrent = max_concurrent
        self._start_index = start_index
        self._end_index = end_index
        self._result: dict[str, Any] = {}

    async def run(self) -> bool:
        """
        ジョブを実行する

        Returns:
            True: 正常終了
            False: 異常終了
        """

        start_time = datetime.now()
        logger.info(f"Starting batch ingest job for prefix: {self._prefix}")

        try:
            ingester = create_ingester(
                container_name=self._container,
                prefix=self._prefix,
                batch_size=self._batch_size,
                skip_existing=self._skip_existing,
                max_files=self._max_files,
                force_reimport=self._force_reimport,
                max_concurrent=self._max_concurrent,
                start_index=self._start_index,
                end_index=self._end_index,
            )
            await ingester.run()

            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()

            logger.info(f"Successfully completed batch ingest job in {duration:.2f}s")

            self._result = {
                "prefix": self._prefix,
                "success": True,
                "duration_seconds": duration,
                "timestamp": end_time.isoformat(),
            }
            return True
        except Exception as e:
            logger.error(f"Error in batch ingest job: {e}", exc_info=True)
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()

            self._result = {
                "prefix": self._prefix,
                "success": False,
                "error": str(e),
                "error_type": type(e).__name__,
                "duration_seconds": duration,
                "timestamp": end_time.isoformat(),
            }
            return False

    def get_summary(self) -> dict[str, Any]:
        """
        ジョブ実行結果のサマリーを取得

        Returns:
            サマリー辞書（監視システム用）
        """
        return {
            "job_name": "patent_batch_ingest",
            "status": "success" if self._result.get("success") else "failed",
            "timestamp": datetime.now().isoformat(),
            "result": self._result,
        }
