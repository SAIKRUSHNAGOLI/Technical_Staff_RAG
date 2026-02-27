"""
Research Request Schema
"""

from typing import List, Optional

from pydantic import BaseModel


class ResearchRequest(BaseModel):
    """研究リクエスト"""

    query: str
    max_results: Optional[int] = 10
    search_domains: Optional[List[str]] = None
    language: Optional[str] = "ja"
    enable_web_search: Optional[bool] = True
    enable_memory_search: Optional[bool] = True
