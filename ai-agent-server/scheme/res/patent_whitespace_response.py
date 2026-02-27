"""
Patent Whitespace Response Schemas
"""

from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class PatentWhitespaceSearchResponse(BaseModel):
    """Phase 1: 類似特許探索レスポンス"""

    status: str = Field(..., description="ステータス (phase1_completed or error)")
    message: str = Field(..., description="メッセージ")
    task_id: str = Field(..., description="タスクID", serialization_alias="taskId")
    thread_id: str = Field(
        ..., description="スレッドID", serialization_alias="threadId"
    )
    similar_patents: Optional[Dict[str, Any]] = Field(
        None,
        description="類似特許リスト（JSON形式）",
        serialization_alias="similarPatents",
    )
    total_count: Optional[int] = Field(
        None, description="取得した類似特許の総数", serialization_alias="totalCount"
    )
    error_message: Optional[str] = Field(
        None, description="エラーメッセージ", serialization_alias="errorMessage"
    )

    class Config:
        populate_by_name = True
        json_schema_extra = {
            "example": {
                "status": "phase1_completed",
                "message": "類似特許1000件を発見しました。新規性評価を実行しますか？",
                "taskId": "patent_whitespace_1234567890",
                "threadId": "thread_abc123",
                "similarPatents": {
                    "patents": [
                        {
                            "patent_number": "JP2024-123456",
                            "title": "高強度樹脂組成物",
                            "summary": "本発明は...",
                            "claims": "請求項1...",
                            "similarity_score": 0.89,
                        }
                    ],
                    "total_count": 1000,
                },
                "totalCount": 1000,
                "errorMessage": None,
            }
        }


class PatentWhitespaceClearanceResponse(BaseModel):
    """Phase 2: 新規性評価レスポンス"""

    status: str = Field(..., description="ステータス (completed or error)")
    message: str = Field(..., description="メッセージ")
    task_id: str = Field(..., description="タスクID", serialization_alias="taskId")
    thread_id: str = Field(
        ..., description="スレッドID", serialization_alias="threadId"
    )
    novelty_analysis: Optional[Dict[str, Any]] = Field(
        None,
        description="新規性評価結果（JSON形式）",
        serialization_alias="noveltyAnalysis",
    )
    total_patents: Optional[int] = Field(
        None, description="分析した特許の総数", serialization_alias="totalPatents"
    )
    high_novelty_count: Optional[int] = Field(
        None,
        description="高新規性特許の数（スコア70以上）",
        serialization_alias="highNoveltyCount",
    )
    low_novelty_count: Optional[int] = Field(
        None,
        description="低新規性特許の数（スコア30未満）",
        serialization_alias="lowNoveltyCount",
    )
    error_message: Optional[str] = Field(
        None, description="エラーメッセージ", serialization_alias="errorMessage"
    )

    class Config:
        populate_by_name = True
        json_schema_extra = {
            "example": {
                "status": "completed",
                "message": "新規性評価が完了しました。",
                "taskId": "patent_whitespace_1234567890",
                "threadId": "thread_abc123",
                "noveltyAnalysis": {
                    "items": [
                        {
                            "patent_number": "JP2021-123456",
                            "patent_title": "高強度樹脂組成物",
                            "novelty_score": 85,
                            "comparison_tables": [],
                        }
                    ],
                    "total_patents": 1000,
                    "high_novelty_count": 750,
                    "low_novelty_count": 50,
                },
                "totalPatents": 1000,
                "highNoveltyCount": 750,
                "lowNoveltyCount": 50,
                "errorMessage": None,
            }
        }


class PatentWhitespaceTaskResponse(BaseModel):
    """特許ホワイトスペース探索タスク取得レスポンス"""

    task_id: str = Field(..., description="タスクID")
    status: str = Field(..., description="ステータス")
    provisional_claims: list[str] = Field(..., description="仮請求項リスト")
    similar_patents: Optional[Dict[str, Any]] = Field(
        None, description="類似特許リスト（JSON形式）"
    )
    novelty_analysis: Optional[Dict[str, Any]] = Field(
        None, description="新規性評価結果（JSON形式）"
    )
    total_patents: Optional[int] = Field(None, description="分析した特許の総数")
    high_novelty_count: Optional[int] = Field(
        None, description="高新規性特許の数（スコア70以上）"
    )
    low_novelty_count: Optional[int] = Field(
        None, description="低新規性特許の数（スコア30未満）"
    )
    error_message: Optional[str] = Field(None, description="エラーメッセージ")
    processing_time_ms: Optional[int] = Field(None, description="処理時間（ミリ秒）")

    class Config:
        json_schema_extra = {
            "example": {
                "task_id": "patent_whitespace_1234567890",
                "status": "COMPLETED",
                "provisional_claims": [
                    "本発明は、高強度かつ耐熱性に優れた樹脂組成物に関する。",
                ],
                "similar_patents": {"patents": [], "total_count": 1000},
                "novelty_analysis": {"items": [], "total_patents": 1000},
                "total_patents": 1000,
                "high_novelty_count": 750,
                "low_novelty_count": 50,
                "error_message": None,
                "processing_time_ms": 120000,
            }
        }
