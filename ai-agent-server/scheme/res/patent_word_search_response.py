"""
Patent Word Search Response Schemas
"""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel


class PatentWordSearchExecuteResponse(BaseModel):
    """
    特許ワード検索実行レスポンス（ヒアリング方式）
    """

    status: str
    message: str
    task_id: str
    thread_id: str


class PatentWordSearchDialogueResponse(BaseModel):
    """
    特許ワード検索ヒアリング対話レスポンス
    """

    status: str  # "hearing" | "searching" | "completed"
    agent_message: str
    is_hearing_complete: bool
    next_action: str  # "continue_hearing" | "start_search" | "show_results"


class PatentWordSearchDirectSearchResponse(BaseModel):
    """
    特許ワード検索直接検索レスポンス（ヒアリングなし）
    """

    status: str  # "searching" | "completed" | "error"
    message: str
    task_id: str
    thread_id: str
    result_count: Optional[int] = None
    results: Optional[List[Dict[str, Any]]] = None
    error: Optional[str] = None


class PatentWordSearchTaskResponse(BaseModel):
    """
    特許ワード検索タスク取得レスポンス
    """

    task_id: str
    thread_id: str
    user_id: str
    status: str
    keywords: List[str]
    keyword_match_mode: str
    target_columns: List[str]
    result_count: Optional[int] = None
    results: Optional[List[Dict[str, Any]]] = None
    error: Optional[str] = None
