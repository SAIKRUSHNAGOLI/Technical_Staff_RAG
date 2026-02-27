"""
Patent Structure Table Request Schemas
"""

from pydantic import BaseModel, Field


class PatentStructureTableExtractRequest(BaseModel):
    """特許構成表抽出リクエスト"""

    task_id: str = Field(..., description="タスクID")
    thread_id: str = Field(..., description="スレッドID")
    user_id: str = Field(..., description="ユーザーID")
    pdf_content: str = Field(..., description="Base64エンコードされたPDFデータ")
    filename: str = Field(..., description="ファイル名")

    class Config:
        json_schema_extra = {
            "example": {
                "task_id": "patent_structure_table_1234567890",
                "thread_id": "thread_abc123",
                "user_id": "user_xyz789",
                "pdf_content": "JVBERi0xLjQKJeLjz9MKMSAwIG9iago8PC...",
                "filename": "patent.pdf",
            }
        }
