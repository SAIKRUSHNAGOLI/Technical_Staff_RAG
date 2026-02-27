"""
Chat Response Schema
"""

from typing import Dict, List

from pydantic import BaseModel


class ChatResponse(BaseModel):
    """チャットレスポンス"""

    response: str
    status: str = "success"


class ChatHistoryResponse(BaseModel):
    """チャット履歴レスポンス"""

    history: List[Dict[str, str]]
    status: str = "success"


class ThreadTitleResponse(BaseModel):
    """スレッドタイトル生成レスポンス"""

    title: str
    status: str = "success"
