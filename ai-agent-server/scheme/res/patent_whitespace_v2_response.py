"""
Patent Whitespace V2 Response Schemas
"""

from typing import Any, Dict, Optional

from pydantic import BaseModel, ConfigDict, Field


class PatentWhitespaceV2Step1Response(BaseModel):
    """Step1: 概要リスト生成レスポンス"""

    status: str = Field(..., description="ステータス (step1_completed or error)")
    message: str = Field(..., description="メッセージ")
    task_id: str = Field(..., description="タスクID", serialization_alias="taskId")
    thread_id: str = Field(
        ..., description="スレッドID", serialization_alias="threadId"
    )
    comparison_table: Optional[Dict[str, Any]] = Field(
        None,
        description="比較表データ（JSON形式）",
        serialization_alias="comparisonTable",
    )
    total_count: Optional[int] = Field(
        None, description="取得した類似特許の総数", serialization_alias="totalCount"
    )
    error_message: Optional[str] = Field(
        None, description="エラーメッセージ", serialization_alias="errorMessage"
    )

    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "status": "step1_completed",
                "message": "概要リストが生成されました。詳細リストを生成しますか？",
                "taskId": "patent_whitespace_v2_1234567890",
                "threadId": "thread_abc123",
                "comparisonTable": {
                    "provisional_claims": [],
                    "patents": [],
                    "total_count": 1000,
                },
                "totalCount": 1000,
                "errorMessage": None,
            }
        },
    )


class PatentWhitespaceV2Step2Response(BaseModel):
    """Step2: 詳細リスト生成レスポンス"""

    status: str = Field(..., description="ステータス (step2_completed or error)")
    message: str = Field(..., description="メッセージ")
    task_id: str = Field(..., description="タスクID", serialization_alias="taskId")
    thread_id: str = Field(
        ..., description="スレッドID", serialization_alias="threadId"
    )
    detailed_comparison_table: Optional[Dict[str, Any]] = Field(
        None,
        description="詳細比較表データ（JSON形式）",
        serialization_alias="detailedComparisonTable",
    )
    total_patents: Optional[int] = Field(
        None, description="分析した特許の総数", serialization_alias="totalPatents"
    )
    match_count: Optional[int] = Field(
        None, description="一致（○）の数", serialization_alias="matchCount"
    )
    uncertain_count: Optional[int] = Field(
        None, description="不確実（△）の数", serialization_alias="uncertainCount"
    )
    mismatch_count: Optional[int] = Field(
        None, description="不一致（×）の数", serialization_alias="mismatchCount"
    )
    error_message: Optional[str] = Field(
        None, description="エラーメッセージ", serialization_alias="errorMessage"
    )

    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "status": "step2_completed",
                "message": "詳細リストが生成されました。",
                "taskId": "patent_whitespace_v2_1234567890",
                "threadId": "thread_abc123",
                "detailedComparisonTable": {
                    "provisional_claims": [],
                    "patents": [],
                    "total_count": 20,
                    "match_count": 5,
                    "uncertain_count": 10,
                    "mismatch_count": 5,
                },
                "totalPatents": 20,
                "matchCount": 5,
                "uncertainCount": 10,
                "mismatchCount": 5,
                "errorMessage": None,
            }
        },
    )


class PatentWhitespaceV2TaskResponse(BaseModel):
    """特許ホワイトスペース探索 Ver.2 タスク取得レスポンス"""

    task_id: str = Field(..., description="タスクID")
    status: str = Field(..., description="ステータス")
    provisional_claims: list[str] = Field(..., description="仮請求項リスト")
    comparison_table: Optional[Dict[str, Any]] = Field(
        None, description="比較表データ（JSON形式）"
    )
    detailed_comparison_table: Optional[Dict[str, Any]] = Field(
        None, description="詳細比較表データ（JSON形式）"
    )
    total_patents: Optional[int] = Field(None, description="分析した特許の総数")
    match_count: Optional[int] = Field(None, description="一致（○）の数")
    uncertain_count: Optional[int] = Field(None, description="不確実（△）の数")
    mismatch_count: Optional[int] = Field(None, description="不一致（×）の数")
    error_message: Optional[str] = Field(None, description="エラーメッセージ")
    processing_time_ms: Optional[int] = Field(None, description="処理時間（ミリ秒）")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "task_id": "patent_whitespace_v2_1234567890",
                "status": "STEP2_COMPLETED",
                "provisional_claims": [
                    "本発明は、高強度かつ耐熱性に優れた樹脂組成物に関する。",
                ],
                "comparison_table": {"provisional_claims": [], "patents": []},
                "detailed_comparison_table": {
                    "provisional_claims": [],
                    "patents": [],
                },
                "total_patents": 20,
                "match_count": 5,
                "uncertain_count": 10,
                "mismatch_count": 5,
                "error_message": None,
                "processing_time_ms": 120000,
            }
        },
    )
