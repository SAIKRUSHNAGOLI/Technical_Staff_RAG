"""
Hearing Dialogue Response Schema
"""

from pydantic import BaseModel


class HearingDialogueResponse(BaseModel):
    """ヒアリング対話レスポンス"""

    status: str
    agent_message: str
    is_hearing_complete: bool
    next_action: str  # "continue_hearing" or "proceed_to_instruction"
