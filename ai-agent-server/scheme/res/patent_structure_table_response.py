"""
Patent Structure Table Response Schemas
"""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class PatentStructureTableExtractResponse(BaseModel):
    """特許構成表抽出レスポンス"""

    status: str = Field(..., description="ステータス (completed or error)")
    message: str = Field(..., description="メッセージ")
    task_id: str = Field(..., description="タスクID", serialization_alias="taskId")
    thread_id: str = Field(
        ..., description="スレッドID", serialization_alias="threadId"
    )
    structured_data: Optional[Dict[str, Any]] = Field(
        None, description="構造化データ", serialization_alias="structuredData"
    )
    error_message: Optional[str] = Field(
        None, description="エラーメッセージ", serialization_alias="errorMessage"
    )

    class Config:
        populate_by_name = True  # フィールド名とaliasの両方を受け付ける
        json_schema_extra = {
            "example": {
                "status": "completed",
                "message": "特許請求項の抽出が完了しました",
                "taskId": "patent_structure_table_1234567890",
                "threadId": "thread_abc123",
                "structuredData": {
                    "patent_number": "JP2021-123456",
                    "title": "半導体装置",
                    "claims": [
                        {
                            "claim_number": "1",
                            "claim_items": [
                                {
                                    "item_number": "1",
                                    "description": "基板（10）と、",
                                    "reference_numbers": ["10"],
                                }
                            ],
                            "summary": "半導体装置に関する請求項",
                        }
                    ],
                    "summary": "本発明は半導体装置に関する。",
                },
                "errorMessage": None,
            }
        }


class PatentStructureTableTaskResponse(BaseModel):
    """特許構成表タスク取得レスポンス"""

    task_id: str = Field(..., description="タスクID")
    status: str = Field(..., description="ステータス")
    filename: str = Field(..., description="ファイル名")
    file_size_bytes: int = Field(..., description="ファイルサイズ（バイト）")
    patent_number: Optional[str] = Field(None, description="特許番号")
    title: Optional[str] = Field(None, description="発明の名称")
    claims: Optional[List[Dict[str, Any]]] = Field(None, description="請求項データ")
    summary: Optional[str] = Field(None, description="全体の概要")
    error_message: Optional[str] = Field(None, description="エラーメッセージ")
    processing_time_ms: Optional[int] = Field(None, description="処理時間（ミリ秒）")

    class Config:
        json_schema_extra = {
            "example": {
                "task_id": "patent_structure_table_1234567890",
                "status": "COMPLETED",
                "filename": "patent.pdf",
                "file_size_bytes": 1048576,
                "patent_number": "JP2021-123456",
                "title": "半導体装置",
                "claims": [],
                "summary": "本発明は半導体装置に関する。",
                "error_message": None,
                "processing_time_ms": 5000,
            }
        }
