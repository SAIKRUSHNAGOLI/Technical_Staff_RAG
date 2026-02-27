"""
Keyword Clearance Response Schemas
"""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class KeywordClearanceResponse(BaseModel):
    """キーワード特許クリアランス実行レスポンス"""

    status: str = Field(..., description="ステータス (completed or error)")
    message: str = Field(..., description="メッセージ")
    task_id: str = Field(..., description="タスクID", serialization_alias="taskId")
    thread_id: str = Field(
        ..., description="スレッドID", serialization_alias="threadId"
    )
    summary_table: Optional[List[Dict[str, Any]]] = Field(
        None,
        description="対比表（サマリー表）データ",
        serialization_alias="summaryTable",
    )
    claim_evaluations: Optional[List[Dict[str, Any]]] = Field(
        None,
        description="請求項・構成要件ごとの評価リスト",
        serialization_alias="claimEvaluations",
    )
    total_patents: Optional[int] = Field(
        None, description="分析した特許の総数", serialization_alias="totalPatents"
    )
    match_count: Optional[int] = Field(
        None,
        description="一致可能性あり（○）の特許数",
        serialization_alias="matchCount",
    )
    uncertain_count: Optional[int] = Field(
        None,
        description="不確実（△）の特許数",
        serialization_alias="uncertainCount",
    )
    mismatch_count: Optional[int] = Field(
        None,
        description="不一致（×）の特許数",
        serialization_alias="mismatchCount",
    )
    error_message: Optional[str] = Field(
        None, description="エラーメッセージ", serialization_alias="errorMessage"
    )

    class Config:
        populate_by_name = True  # フィールド名とaliasの両方を受け付ける
        json_schema_extra = {
            "example": {
                "status": "completed",
                "message": "キーワード特許クリアランス分析が完了しました。5件中2件の一致可能性あり（○）の特許が見つかりました。",
                "taskId": "keyword_clearance_1234567890",
                "threadId": "thread_abc123",
                "summaryTable": [
                    {
                        "patent_number": "JP2021-123456",
                        "patent_code": "JP2021123456",
                        "patent_title": "高強度樹脂組成物",
                        "overall_judgment": "○",
                        "judgment_reason": "ポリアミドが請求項1に含まれている",
                        "matched_keywords": ["ポリアミド"],
                        "matched_locations": ["請求項1"],
                        "google_patents_url": "https://patents.google.com/patent/JP2021123456",
                        "importance_score": 0.8,
                    }
                ],
                "claimEvaluations": [],
                "totalPatents": 5,
                "matchCount": 2,
                "uncertainCount": 1,
                "mismatchCount": 2,
                "errorMessage": None,
            }
        }


class KeywordClearanceTaskResponse(BaseModel):
    """キーワード特許クリアランスタスク取得レスポンス"""

    task_id: str = Field(..., description="タスクID")
    status: str = Field(..., description="ステータス")
    keywords: list[dict] = Field(..., description="キーワード情報のリスト")
    target_patent_numbers: list[str] = Field(
        ..., description="クリアランス対象特許番号リスト"
    )
    summary_table: Optional[List[Dict[str, Any]]] = Field(
        None, description="対比表（サマリー表）データ"
    )
    claim_evaluations: Optional[List[Dict[str, Any]]] = Field(
        None, description="請求項・構成要件ごとの評価リスト"
    )
    total_patents: Optional[int] = Field(None, description="分析した特許の総数")
    match_count: Optional[int] = Field(None, description="一致可能性あり（○）の特許数")
    uncertain_count: Optional[int] = Field(None, description="不確実（△）の特許数")
    mismatch_count: Optional[int] = Field(None, description="不一致（×）の特許数")
    error_message: Optional[str] = Field(None, description="エラーメッセージ")
    processing_time_ms: Optional[int] = Field(None, description="処理時間（ミリ秒）")

    class Config:
        json_schema_extra = {
            "example": {
                "task_id": "keyword_clearance_1234567890",
                "status": "COMPLETED",
                "keywords": [
                    {
                        "title": "分子構造",
                        "category": "MOLECULAR_STRUCTURE",
                        "keyword": {
                            "base": "ポリアミド",
                            "top_concept": ["ポリマー"],
                            "bottom_concept": [],
                            "synonym": ["PA"],
                        },
                        "importance": 0.8,
                    }
                ],
                "target_patent_numbers": ["JP2021-123456"],
                "summary_table": [],
                "claim_evaluations": [],
                "total_patents": 1,
                "match_count": 1,
                "uncertain_count": 0,
                "mismatch_count": 0,
                "error_message": None,
                "processing_time_ms": 30000,
            }
        }
