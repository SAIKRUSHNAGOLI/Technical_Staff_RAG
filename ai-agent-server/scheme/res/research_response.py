"""
Research Response Schema
"""

from typing import Any, Dict

from pydantic import BaseModel


class ResearchResponse(BaseModel):
    """研究レスポンス"""

    query: str
    summary: str
    results: list[Dict[str, Any]]
    metadata: Dict[str, Any]
