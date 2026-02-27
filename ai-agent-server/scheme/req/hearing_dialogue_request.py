"""
Hearing Dialogue Request Schema
"""

from pydantic import BaseModel


class HearingDialogueRequest(BaseModel):
    """ヒアリング対話リクエスト"""

    task_id: str
    user_message: str
    thread_id: str
    user_id: str
