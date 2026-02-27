"""
依存関係のファクトリー関数

特許データ投入器の依存関係を提供する
"""

from azure.core.credentials import AzureKeyCredential
from azure.search.documents import SearchClient
from azure.storage.blob import BlobServiceClient, ContainerClient

from app.api.application.parsers.patent import JplatpatXmlParser
from app.api.infra.adapters import AzureOpenAIAdapter
from app.core.config import settings
from scripts.data.ingestion.patent_search_ingester import PatentSearchIngester

__all__ = [
    "create_ingester",
]


def provide_container_client(container_name: str) -> ContainerClient:
    """
    Azure Blob Storageコンテナクライアントを提供する

    Args:
        container_name: Blob Storageコンテナ名

    Returns:
        ContainerClient

    Raises:
        ValueError: AZURE_STORAGE_CONNECTION_STRINGが設定されていない場合
    """
    if not settings.AZURE_STORAGE_CONNECTION_STRING:
        raise ValueError("AZURE_STORAGE_CONNECTION_STRING is not set")

    blob_service_client = BlobServiceClient.from_connection_string(
        settings.AZURE_STORAGE_CONNECTION_STRING
    )
    return blob_service_client.get_container_client(container_name)


def provide_search_client() -> SearchClient:
    """
    Azure AI Searchクライアントを提供する

    Returns:
        SearchClient

    Raises:
        ValueError: 必須の環境変数が設定されていない場合
    """
    if not settings.AZURE_SEARCH_ENDPOINT:
        raise ValueError("AZURE_SEARCH_ENDPOINT is not set")

    if not settings.AZURE_SEARCH_API_KEY:
        raise ValueError("AZURE_SEARCH_API_KEY is not set")

    if not settings.AZURE_SEARCH_INDEX_NAME:
        raise ValueError("AZURE_SEARCH_INDEX_NAME is not set")

    return SearchClient(
        endpoint=settings.AZURE_SEARCH_ENDPOINT,
        index_name=settings.AZURE_SEARCH_INDEX_NAME,
        credential=AzureKeyCredential(settings.AZURE_SEARCH_API_KEY),
    )


def provide_openai_adapter() -> AzureOpenAIAdapter:
    """
    Azure OpenAI Adapterを提供する

    Returns:
        AzureOpenAIAdapter
    """
    return AzureOpenAIAdapter()


def provide_xml_parser() -> JplatpatXmlParser:
    """
    J-PlatPat XMLパーサーを提供する

    Returns:
        JplatpatXmlParser
    """
    return JplatpatXmlParser()


def create_ingester(
    container_name: str,
    prefix: str = "",
    batch_size: int = 1000,
    skip_existing: bool = False,
    max_files: int | None = None,
    force_reimport: bool = False,
    max_concurrent: int = 5,
    start_index: int | None = None,
    end_index: int | None = None,
) -> PatentSearchIngester:
    """
    PatentSearchIngesterインスタンスを生成する

    Args:
        container_name: Blob Storageコンテナ名
        prefix: XMLファイルのプレフィックス（フォルダ指定）
        batch_size: バッチサイズ
        skip_existing: 既存データをスキップ
        max_files: 処理する最大ファイル数（テスト用）
        force_reimport: 全ファイルを強制的に再処理
        max_concurrent: 最大並列処理数
        start_index: 処理開始ファイル番号（1始まり、包含的）
        end_index: 処理終了ファイル番号（1始まり、包含的）

    Returns:
        PatentSearchIngesterインスタンス
    """
    return PatentSearchIngester(
        container_client=provide_container_client(container_name),
        search_client=provide_search_client(),
        openai_adapter=provide_openai_adapter(),
        xml_parser=provide_xml_parser(),
        prefix=prefix,
        batch_size=batch_size,
        skip_existing=skip_existing,
        max_files=max_files,
        force_reimport=force_reimport,
        max_concurrent=max_concurrent,
        start_index=start_index,
        end_index=end_index,
    )
