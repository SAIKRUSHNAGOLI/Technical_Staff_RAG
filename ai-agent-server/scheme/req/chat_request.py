"""
Chat Request Schema
"""

from typing import Dict, List, Optional

from pydantic import BaseModel

from app_types import AIAgentType


class ChatRequest(BaseModel):
    """チャットリクエスト"""

    message: str
    reset_history: Optional[bool] = False


class ThreadTitleRequest(BaseModel):
    """スレッドタイトル生成リクエスト"""

    messages: List[Dict[str, str]]  # [{"sender": "user/ai", "content": "..."}]
    agent_type: Optional[AIAgentType] = AIAgentType.CHAT_AI  # デフォルトは CHAT_AI
