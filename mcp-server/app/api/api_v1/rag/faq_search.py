"""FAQ Search API - RAG-based question answering"""

import logging
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import StreamingResponse

from app.api.application.services.ts_ai import FAQSearchService, get_faq_search_service
from app.api.presentation.request.mcp.faq_search_request import FAQSearchRequest

router = APIRouter(prefix="/faq", tags=["FAQ"])
logger = logging.getLogger(__name__)


@router.post("/search")
async def faq_search(
    request: FAQSearchRequest,
    service: FAQSearchService = Depends(get_faq_search_service),
):
    
    logger.info("FAQ search request received", extra={"top_k": request.top_k})
    
    try:
        return StreamingResponse(
            service.search_and_answer(
                question=request.question,
                top_k=min(request.top_k, 5),
            ),
            media_type="text/plain",
        )
    except Exception as e:
        logger.error(f"FAQ search failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"FAQ search failed: {str(e)}")

