"""
AI Agent Type Enum

System Server と同期した AI Agent の種類を定義
"""
from enum import Enum


class AIAgentType(str, Enum):
    """AI Agent の種類"""

    CHAT_AI = "CHAT_AI"  # 通常のチャットAI
    PATENT_SEARCH = "PATENT_SEARCH"  # 特許検索式作成AI Agent
    PATENT_WORD_SEARCH = "PATENT_WORD_SEARCH"  # 特許ワード検索AI Agent
    PATENT_STRUCTURE_TABLE = "PATENT_STRUCTURE_TABLE"  # 特許の構成表作成AI Agent
    PATENT_CLEARANCE = "PATENT_CLEARANCE"  # 特許クリアランス（対比表チェック）AI Agent
    PATENT_WHITESPACE = "PATENT_WHITESPACE"  # 特許ホワイトスペース探索AI Agent
    PATENT_WHITESPACE_V2 = "PATENT_WHITESPACE_V2"  # 特許ホワイトスペース探索AI Agent Ver.2
    KEYWORD_CLEARANCE = "KEYWORD_CLEARANCE"  # キーワード特許クリアランスAI Agent
