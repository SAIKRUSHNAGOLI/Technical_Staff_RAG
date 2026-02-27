"""
Patent Search Service

特許検索式生成のビジネスロジックを提供するサービス層（関数型）
MCP Server を呼び出して検索式を生成
"""

import logging
import os
from typing import Dict

import httpx
from dotenv import load_dotenv

# 環境変数を読み込み
load_dotenv()

# ログ設定
logger = logging.getLogger(__name__)

# MCP Server設定
MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://localhost:8030")


async def call_mcp_patent_search_generate_query(
    invention_description: str, search_type: str
) -> Dict[str, str]:
    """
    MCP Serverのpatent_search_generate_query REST APIを呼び出す

    Args:
        invention_description: 発明内容
        search_type: 検索タイプ（J_PLATPAT / GOOGLE_PATENTS / PATENT_SQUARE）

    Returns:
        検索式データ {"search_query": str, "search_type": str, "status": str}

    Raises:
        httpx.HTTPError: MCP Server呼び出しエラー
        Exception: その他のエラー
    """
    logger.info(
        f"Calling MCP Server patent-search/generate-search-query API (search_type={search_type})"
    )

    payload = {
        "invention_description": invention_description,
        "search_type": search_type,
    }

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{MCP_SERVER_URL}/api/v1/mcp/patent-search/generate-search-query",
                json=payload,
                headers={"Content-Type": "application/json"},
            )

            response.raise_for_status()

            result = response.json()

            logger.info(f"MCP Server response received")

            return result

    except httpx.TimeoutException as e:
        logger.error(f"MCP Server timeout: {str(e)}")
        raise Exception(
            "処理がタイムアウトしました。時間をおいて再度お試しください。"
        ) from e
    except httpx.HTTPError as e:
        logger.error(f"MCP Server HTTP error: {str(e)}")
        raise Exception(
            "MCP Serverへの接続に失敗しました。時間をおいて再度お試しください。"
        ) from e
    except Exception as e:
        logger.error(f"MCP Server call error: {str(e)}", exc_info=True)
        raise


async def generate_search_query(invention_description: str, search_type: str) -> str:
    """
    特許検索式を生成する

    Args:
        invention_description: 発明内容
        search_type: 検索タイプ（J_PLATPAT / GOOGLE_PATENTS / PATENT_SQUARE）

    Returns:
        生成された検索式

    Raises:
        ValueError: サポートされていない検索タイプの場合
    """
    logger.info(f"Generating patent search query for type: {search_type}")

    # MCP Serverを呼び出し
    result = await call_mcp_patent_search_generate_query(
        invention_description=invention_description,
        search_type=search_type,
    )

    # レスポンスから検索式を抽出
    search_query = result.get("search_query", "")

    if not search_query:
        logger.warning("MCP Server returned empty search query")
        raise ValueError("検索式の生成に失敗しました。")

    logger.info(
        f"Patent search query generated successfully (length: {len(search_query)})"
    )
    return search_query
