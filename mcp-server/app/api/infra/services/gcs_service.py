import logging

from app.api.infra.adapters import GCSAdapter

__all__ = [
    "GCSService",
]

logger = logging.getLogger(__name__)


class GCSService:
    """
    Google Cloud Storage サービス

    - GCS関連のビジネスロジックを実装
    - GCS Adapterを使用してファイル操作を実行
    """

    def __init__(self, gcs_adapter: GCSAdapter):
        """
        コンストラクタ

        Args:
            gcs_adapter: GCS アダプター
        """
        self._adapter = gcs_adapter

    async def download_pdf(self, blob_name: str) -> bytes:
        """
        PDFファイルをダウンロードする

        Args:
            blob_name: GCS内のPDFファイルパス（例: "patents/sample.pdf"）

        Returns:
            PDFファイルのバイナリデータ

        Raises:
            FileNotFoundError: ファイルが存在しない場合
            ValueError: PDFファイルでない場合
            Exception: その他のエラー
        """

        # ファイル名がPDFかチェック
        if not blob_name.lower().endswith(".pdf"):
            raise ValueError(f"File is not a PDF: {blob_name}")

        try:
            logger.info(f"Downloading PDF from GCS: {blob_name}")
            pdf_binary = self._adapter.get_blob(blob_name)
            # PDFのマジックナンバーをチェック（%PDF-）
            if not pdf_binary.startswith(b"%PDF-"):
                raise ValueError(f"Downloaded file is not a valid PDF: {blob_name}")

            logger.info(
                f"Successfully downloaded PDF: {blob_name} ({len(pdf_binary)} bytes)"
            )
            return pdf_binary
        except FileNotFoundError:
            logger.error(f"PDF file not found in GCS: {blob_name}")
            raise
        except ValueError:
            logger.error(f"Invalid PDF file: {blob_name}")
            raise
        except Exception as e:
            logger.error(f"Failed to download PDF {blob_name}: {e}")
            raise

    async def list_pdf_files(self, prefix: str = "") -> list[str]:
        """
        PDFファイルのリストを取得する

        Args:
            prefix: ファイルパスのプレフィックス（例: "patents/"）

        Returns:
            PDFファイル名のリスト

        Raises:
            Exception: GCSエラー
        """

        try:
            logger.info(f"Listing PDF files with prefix: {prefix}")
            all_blobs = self._adapter.list_blobs(prefix=prefix)
            # PDFファイルのみをフィルタリング
            pdf_files = [
                blob_name
                for blob_name in all_blobs
                if blob_name.lower().endswith(".pdf")
            ]

            logger.info(f"Found {len(pdf_files)} PDF files with prefix: {prefix}")
            return pdf_files
        except Exception as e:
            logger.error(f"Failed to list PDF files with prefix {prefix}: {e}")
            raise

    def check_file_exists(self, blob_name: str) -> bool:
        """
        ファイルの存在確認

        Args:
            blob_name: GCS内のファイルパス

        Returns:
            ファイルが存在する場合True、存在しない場合False
        """
        return self._adapter.blob_exists(blob_name)
