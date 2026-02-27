"""
特許データ投入処理パッケージ

Azure Blob StorageからXMLファイルを取得し、
パース・ベクトル化してAzure AI Searchに投入する機能を提供します。
"""

from scripts.data.ingestion.batch_ingest_job import BatchIngestJob
from scripts.data.ingestion.dependencies import create_ingester
from scripts.data.ingestion.patent_search_ingester import PatentSearchIngester

__all__ = [
    "BatchIngestJob",
    "PatentSearchIngester",
    "create_ingester",
]
