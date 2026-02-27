"""Chat AI Generate Title Request Schema"""

from typing import Dict, List

from pydantic import BaseModel, Field


class GenerateTitleRequest(BaseModel):
    """スレッドタイトル生成リクエスト"""

    messages: List[Dict[str, str]] = Field(
        ..., description="会話履歴（直近6件）", min_length=1
    )
    agent_type: str = Field(
        default="CHAT_AI",
        description="AI Agent タイプ",
        pattern="^(CHAT_AI|PATENT_SEARCH|PATENT_WORD_SEARCH|PATENT_STRUCTURE_TABLE|PATENT_CLEARANCE|PATENT_WHITESPACE|PATENT_WHITESPACE_V2)$",
    )

    class Config:
        json_schema_extra = {
            "example": {
                "messages": [
                    {"sender": "user", "content": "バイオマスプラスチックについて教えてください"},
                    {"sender": "ai", "content": "バイオマスプラスチックは、植物由来の原料から作られる..."},
                    {"sender": "user", "content": "どのような用途がありますか？"},
                ],
                "agent_type": "CHAT_AI",
            }
        }
