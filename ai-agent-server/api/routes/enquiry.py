"""
Enquiry API - Coordinates FAQ search workflow
"""
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
import logging

from services.enquiry_service import stream_answer

router = APIRouter(prefix="/enquiry", tags=["Enquiry"])
logger = logging.getLogger(__name__)


class EnquiryRequest(BaseModel):
    question: str = Field(..., min_length=10, max_length=1000)
    userId: str
    userName: str


class SourceQA(BaseModel):
    question: str
    answer: str
    similarity: float


class EnquiryResponse(BaseModel):
    answer: str


@router.post("/answer")
async def answer_enquiry(request: EnquiryRequest):
    """
    Process enquiry and stream answer using FAQ search
    """
    logger.info(f"[Enquiry] Started processing question from user: {request.userId}")
    logger.debug(f"[Enquiry] Question: {request.question[:100]}...")
    
    return StreamingResponse(stream_answer(request.question, request.userId), media_type="text/plain")
