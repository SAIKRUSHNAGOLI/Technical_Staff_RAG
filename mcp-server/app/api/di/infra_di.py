"""
依存性注入（インフラ層）
"""

from fastapi import Depends
from sqlalchemy.orm import Session

from app.api.infra.adapters import (
    AzureAISearchAdapter,
    AzureBlobStorageAdapter,
    AzureOpenAIAdapter,
    BigQueryAdapter,
    RedisAdapter,
)
from app.api.infra.adapters.datastore_adapter import DatastoreAdapter
from app.api.infra.services import (
    PatentAnalysisService,
    PatentCacheService,
    PatentImageService,
)
from app.core.config import settings
from app.core.redis_util import get_redis
from app.database import get_db

__all__ = [
    "provide_datastore_adapter",
    "provide_azure_openai_adapter",
    "provide_azure_ai_search_adapter",
    "provide_azure_ai_search_adapter_for_clearance",
    "provide_azure_ai_search_adapter_for_whitespace",
    "provide_azure_blob_storage_adapter",
    "provide_bigquery_adapter",
    "provide_patent_analysis_service",
    "provide_patent_cache_service",
    "provide_patent_image_service",
]


def provide_datastore_adapter(
    db: Session = Depends(get_db),
) -> DatastoreAdapter:
    """
    データストアアダプターを提供する

    Args:
        db: データベースセッション

    Returns:
        データストアアダプター
    """
    return DatastoreAdapter(db_session=db)


def provide_azure_openai_adapter() -> AzureOpenAIAdapter:
    """
    Azure OpenAIアダプターを提供する

    Returns:
        Azure OpenAIアダプター
    """
    return AzureOpenAIAdapter()


def provide_azure_ai_search_adapter() -> AzureAISearchAdapter:
    """
    Azure AI Searchアダプターを提供する

    Returns:
        Azure AI Searchアダプター
    """
    return AzureAISearchAdapter()


def provide_azure_ai_search_adapter_for_clearance() -> AzureAISearchAdapter:
    """
    クリアランス用 Azure AI Searchアダプターを提供する

    Returns:
        クリアランス用 Azure AI Searchアダプター
    """
    return AzureAISearchAdapter(
        endpoint=settings.AZURE_SEARCH_ENDPOINT,
        api_key=settings.AZURE_SEARCH_API_KEY,
        index_name=settings.AZURE_SEARCH_CLEARANCE_INDEX_NAME,
    )


def provide_azure_ai_search_adapter_for_whitespace() -> AzureAISearchAdapter:
    """
    ホワイトスペース探索用 Azure AI Searchアダプターを提供する

    Returns:
        ホワイトスペース探索用 Azure AI Searchアダプター
    """
    return AzureAISearchAdapter(
        endpoint=settings.AZURE_SEARCH_ENDPOINT,
        api_key=settings.AZURE_SEARCH_API_KEY,
        index_name=settings.AZURE_SEARCH_WHITESPACE_INDEX_NAME,
    )


def provide_bigquery_adapter() -> BigQueryAdapter:
    """
    BigQueryアダプターを提供する

    Returns:
        BigQueryアダプター
    """
    return BigQueryAdapter()


def provide_patent_analysis_service(
    openai_adapter: AzureOpenAIAdapter = Depends(provide_azure_openai_adapter),
) -> PatentAnalysisService:
    """
    特許分析サービスを提供する

    Args:
        openai_adapter: OpenAIアダプター

    Returns:
        特許分析サービス
    """
    return PatentAnalysisService(openai_adapter=openai_adapter)


async def provide_patent_cache_service() -> PatentCacheService | None:
    """
    特許キャッシュサービスを提供する

    Returns:
        特許キャッシュサービス
    """
    redis_client = await get_redis()
    if redis_client:
        redis_adapter = RedisAdapter(redis_client=redis_client)
        return PatentCacheService(redis_adapter=redis_adapter)

    return None


def provide_azure_blob_storage_adapter() -> AzureBlobStorageAdapter:
    """
    Azure Blob Storageアダプターを提供する

    Returns:
        Azure Blob Storageアダプター
    """
    return AzureBlobStorageAdapter()


def provide_patent_image_service(
    blob_adapter: AzureBlobStorageAdapter = Depends(provide_azure_blob_storage_adapter),
) -> PatentImageService:
    """
    特許画像サービスを提供する

    Args:
        blob_adapter: Azure Blob Storageアダプター

    Returns:
        特許画像サービス
    """
    return PatentImageService(blob_adapter=blob_adapter)
