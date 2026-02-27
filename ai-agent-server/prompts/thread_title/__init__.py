"""
スレッドタイトル生成プロンプト（AI Agent 別）
"""
from .chat_ai import get_chat_ai_title_prompt
from .patent_search import get_patent_search_title_prompt
from .patent_word_search import get_patent_word_search_title_prompt
from .patent_structure_table import get_patent_structure_table_title_prompt
from .patent_clearance import get_patent_clearance_title_prompt
from .patent_whitespace import get_patent_whitespace_title_prompt

__all__ = [
    "get_chat_ai_title_prompt",
    "get_patent_search_title_prompt",
    "get_patent_word_search_title_prompt",
    "get_patent_structure_table_title_prompt",
    "get_patent_clearance_title_prompt",
    "get_patent_whitespace_title_prompt",
]
