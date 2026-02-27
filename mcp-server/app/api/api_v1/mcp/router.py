"""
MCP統合ルーター

各ツール種別のサブルーターを統合し、
MCPプロトコルでアクセス可能なエンドポイントを提供します。
"""

from fastapi import APIRouter

from app.api.api_v1.mcp.routers.chat_ai import router as chat_ai_router
from app.api.api_v1.mcp.routers.patent import router as patent_router
from app.api.api_v1.mcp.routers.patent_search import router as patent_search_router
from app.api.api_v1.mcp.routers.patent_word_search import (
    router as patent_word_search_router,
)
from app.api.api_v1.mcp.routers.text import router as text_router

router = APIRouter()

# チャットAIツール
router.include_router(
    chat_ai_router,
    prefix="/chat-ai",
    tags=["チャットAIツール"],
)

# テキスト処理ツール
router.include_router(
    text_router,
    prefix="/text",
    tags=["テキスト処理ツール"],
)

# 特許検索ツール
router.include_router(
    patent_search_router,
    prefix="/patent-search",
    tags=["特許検索ツール"],
)

# 特許ワード検索ツール
router.include_router(
    patent_word_search_router,
    prefix="/patent-word-search",
    tags=["特許ワード検索ツール"],
)

# 特許関連ツール
router.include_router(
    patent_router,
    prefix="/patent",
    tags=["特許関連ツール"],
)
