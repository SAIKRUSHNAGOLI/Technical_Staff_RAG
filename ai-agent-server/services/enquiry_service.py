"""
Enquiry Service - Handles FAQ search business logic
"""
import httpx
import logging

from core.config import settings

logger = logging.getLogger(__name__)


async def stream_answer(question: str, user_id: str):
    """
    Stream answer from MCP Server FAQ search
    
    Args:
        question: User's question
        user_id: User ID for logging
        
    Yields:
        Streamed text chunks from MCP Server
    """
    try:
        logger.info(f"[Enquiry] Calling MCP Server at {settings.MCP_SERVER_URL}")
        async with httpx.AsyncClient(timeout=60.0) as client:
            async with client.stream(
                "POST",
                f"{settings.MCP_SERVER_URL}/api/v1/rag/faq/search",
                json={
                    "question": question,
                    "top_k": 5,
                },
            ) as response:
                response.raise_for_status()
                async for chunk in response.aiter_text():
                    yield chunk
        
        logger.info(f"[Enquiry] Successfully streamed answer from MCP Server")
    
    except httpx.HTTPStatusError as e:
        logger.error(f"[Enquiry] MCP Server returned error: {e.response.status_code}")
        yield f"Error: MCP Server returned {e.response.status_code}"
    except httpx.RequestError as e:
        logger.error(f"[Enquiry] Failed to connect to MCP Server: {str(e)}")
        yield "Error: MCP Server is not available"
    except Exception as e:
        logger.error(f"[Enquiry] Unexpected error: {str(e)}", exc_info=True)
        yield f"Error: {str(e)}"
