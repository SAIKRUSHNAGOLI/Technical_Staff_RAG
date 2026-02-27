from pydantic import BaseModel, Field

__all__ = [
    "WhitespaceSearchV2Phase1Request",
]


class WhitespaceSearchV2Phase1Request(BaseModel):
    """
    リクエストデータ（特許ホワイトスペース探索 Ver.2 - Phase 1）
    """

    provisional_claims: list[str] = Field(
        ...,
        description="仮請求項リスト（申請予定の特許の請求項内容）",
        min_length=1,
    )
    top: int = Field(
        default=1000,
        ge=1,
        le=1000,
        description="取得件数（1-1000件、デフォルト1000件）",
    )
