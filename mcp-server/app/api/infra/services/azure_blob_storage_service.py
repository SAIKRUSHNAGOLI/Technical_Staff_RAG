import logging

from app.api.infra.adapters import AzureBlobStorageAdapter

__all__ = [
    "AzureBlobStorageService",
]

logger = logging.getLogger(__name__)


class AzureBlobStorageService:
    """
    Azure Blob Storage サービス

    - Azure Blob Storage関連のビジネスロジックを実装する
    - アダプタを使用して、ファイル操作を実行する
    """

    def __init__(self, azure_blob_storage_adapter: AzureBlobStorageAdapter):
        """
        コンストラクタ

        Args:
            azure_blob_storage_adapter: Azure Blob Storage アダプター
        """
        self._adapter = azure_blob_storage_adapter

    async def download_xml(self, blob_name: str) -> bytes:
        """
        XMLファイルをダウンロードする

        Args:
            blob_name: Blob Storage内のXMLファイルパス（例: "patents/sample.xml"）

        Returns:
            XMLファイルのバイナリデータ

        Raises:
            FileNotFoundError: ファイルが存在しない場合
            ValueError: XMLファイルでない場合
            Exception: その他のエラー
        """

        # ファイル名がXMLかチェック
        if not blob_name.lower().endswith(".xml"):
            raise ValueError(f"File is not an XML: {blob_name}")

        try:
            logger.info(f"Downloading XML from Azure Blob Storage: {blob_name}")
            xml_binary = self._adapter.get_blob(blob_name)
            # XMLの基本的な検証（"<?xml" または "<" で始まる）
            if not (
                xml_binary.startswith(b"<?xml") or xml_binary.strip().startswith(b"<")
            ):
                raise ValueError(f"Downloaded file is not a valid XML: {blob_name}")

            logger.info(
                f"Successfully downloaded XML: {blob_name} ({len(xml_binary)} bytes)"
            )
            return xml_binary
        except FileNotFoundError:
            logger.error(f"XML file not found in Azure Blob Storage: {blob_name}")
            raise
        except ValueError:
            logger.error(f"Invalid XML file: {blob_name}")
            raise
        except Exception as e:
            logger.error(f"Failed to download XML {blob_name}: {e}")
            raise

    async def list_xml_files(self, prefix: str = "") -> list[str]:
        """
        XMLファイルのリストを取得する

        Args:
            prefix: ファイルパスのプレフィックス（例: "patents/"）

        Returns:
            XMLファイル名のリスト

        Raises:
            Exception: Azure Storageエラー
        """

        try:
            logger.info(f"Listing XML files with prefix: {prefix}")
            all_blobs = self._adapter.list_blobs(prefix=prefix)
            # XMLファイルのみをフィルタリング
            xml_files = [
                blob_name
                for blob_name in all_blobs
                if blob_name.lower().endswith(".xml")
            ]

            logger.info(f"Found {len(xml_files)} XML files with prefix: {prefix}")
            return xml_files
        except Exception as e:
            logger.error(f"Failed to list XML files with prefix {prefix}: {e}")
            raise

    def check_file_exists(self, blob_name: str) -> bool:
        """
        ファイルの存在確認を行う

        Args:
            blob_name: ファイルパス

        Returns:
            True: ファイルが存在する, False: ファイルが存在しない
        """
        return self._adapter.blob_exists(blob_name)
