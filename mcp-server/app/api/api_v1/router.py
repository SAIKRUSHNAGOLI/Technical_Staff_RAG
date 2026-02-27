from fastapi import APIRouter

from .mcp import router as mcp_router
from .rag.faq_search import router as faq_router

router = APIRouter(tags=["api_v1"])

# サブルーターを追加する
router.include_router(mcp_router, prefix="/mcp")
router.include_router(faq_router, prefix="/rag")
