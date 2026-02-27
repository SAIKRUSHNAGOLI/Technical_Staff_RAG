"""
Patent Clearance Response Schemas
"""

from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class PatentClearanceResponse(BaseModel):
    """特許クリアランス実行レスポンス"""

    status: str = Field(..., description="ステータス (completed or error)")
    message: str = Field(..., description="メッセージ")
    task_id: str = Field(..., description="タスクID", serialization_alias="taskId")
    thread_id: str = Field(
        ..., description="スレッドID", serialization_alias="threadId"
    )
    # 新スキーマ対応
    analysis_results: Optional[Dict[str, Any]] = Field(
        None,
        description="分析結果のJSONデータ (MCP Server の items をそのまま返す)",
        serialization_alias="analysisResults",
    )
    total_patents: Optional[int] = Field(
        None, description="分析した特許の総数", serialization_alias="totalPatents"
    )
    high_risk_count: Optional[int] = Field(
        None,
        description="高一致性特許の数（スコア70以上）",
        serialization_alias="highRiskCount",
    )
    # 後方互換性
    csv_content: Optional[str] = Field(
        None,
        description="Base64エンコードされたCSVファイル（オプション、後方互換性のため）",
        serialization_alias="csvContent",
    )
    error_message: Optional[str] = Field(
        None, description="エラーメッセージ", serialization_alias="errorMessage"
    )

    class Config:
        populate_by_name = True  # フィールド名とaliasの両方を受け付ける
        json_schema_extra = {
            "example": {
                "status": "completed",
                "message": "特許クリアランス分析が完了しました。5件中2件の高一致性特許が見つかりました。",
                "taskId": "patent_clearance_1234567890",
                "threadId": "thread_abc123",
                "csvContent": "54WC6aCb55Wq5Y+377yM54WC6aCb5ZCN77yM5L615a6z44K544Kz44Ki77yM6KaB57SE77yMR29vZ2xlIFBhdGVudHMgVVJMCkpQMjAyMS0xMjM0NTYs6auY5by35bqm5qiJ6ISC57WE5oiQ54mp...",
                "totalPatents": 5,
                "highRiskCount": 2,
                "errorMessage": None,
            }
        }


class PatentClearanceTaskResponse(BaseModel):
    """特許クリアランスタスク取得レスポンス"""

    task_id: str = Field(..., description="タスクID")
    status: str = Field(..., description="ステータス")
    invention_claims: str = Field(..., description="発明製品の説明テキスト")
    target_patent_numbers: list[str] = Field(
        ..., description="クリアランス対象特許番号リスト"
    )
    csv_content: Optional[str] = Field(
        None, description="Base64エンコードされたCSVファイル"
    )
    total_patents: Optional[int] = Field(None, description="分析した特許の総数")
    high_risk_count: Optional[int] = Field(None, description="高一致性特許の数")
    error_message: Optional[str] = Field(None, description="エラーメッセージ")
    processing_time_ms: Optional[int] = Field(None, description="処理時間（ミリ秒）")

    class Config:
        json_schema_extra = {
            "example": {
                "task_id": "patent_clearance_1234567890",
                "status": "COMPLETED",
                "invention_claims": "本発明は、高強度かつ耐熱性に優れた樹脂組成物に関する。",
                "target_patent_numbers": ["JP2021-123456", "JP2020-987654"],
                "csv_content": "54WC6aCb55Wq5Y+377yM54WC6aCb5ZCN...",
                "total_patents": 2,
                "high_risk_count": 1,
                "error_message": None,
                "processing_time_ms": 45000,
            }
        }
