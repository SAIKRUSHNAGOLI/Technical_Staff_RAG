"""
Request Schemas
"""

from .chat_request import ChatRequest, ThreadTitleRequest
from .patent_search_request import PatentSearchRequest

__all__ = [
    "ChatRequest",
    "ThreadTitleRequest",
    "PatentSearchRequest",
]
