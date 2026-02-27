"""
Patent Word Search Request Schemas
"""

from typing import List, Optional

from pydantic import BaseModel


class KeywordColumnMapping(BaseModel):
    """
    キーワード・カラムマッピング
    """

    keyword: str
    target_columns: Optional[List[str]] = None


class PatentWordSearchExecuteRequest(BaseModel):
    """
    特許ワード検索実行リクエスト（ヒアリング方式）
    """

    task_id: str
    thread_id: str
    user_id: str
    user_message: str


class PatentWordSearchDialogueRequest(BaseModel):
    """
    特許ワード検索ヒアリング対話リクエスト
    """

    task_id: str
    thread_id: str
    user_id: str
    user_message: str


class PatentWordSearchDirectSearchRequest(BaseModel):
    """
    特許ワード検索直接検索リクエスト（ヒアリングなし）
    """

    task_id: str
    thread_id: str
    user_id: str
    keyword_column_mappings: List[KeywordColumnMapping]
    keyword_match_mode: str  # "AND" | "OR"
    # Ver.2で追加: フィルタリング条件
    claim_date_from: Optional[str] = None  # 出願年From (YYYY-MM-DD形式)
    claim_date_to: Optional[str] = None  # 出願年To (YYYY-MM-DD形式)
    stage: Optional[str] = None  # 特許ステータス（無効/審査中/審査請求前/有効）
