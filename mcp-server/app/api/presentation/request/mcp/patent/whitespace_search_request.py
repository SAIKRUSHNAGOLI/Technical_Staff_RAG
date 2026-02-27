from pydantic import BaseModel, Field

__all__ = [
    "WhitespaceSearchRequest",
]


class WhitespaceSearchRequest(BaseModel):
    """
    リクエストデータ（特許類似検索ツール）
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
    enable_reranking: bool = Field(
        default=True,
        description="LLMによる再ランキングを有効化（精度向上、処理時間増加）",
    )
    reranking_count: int = Field(
        default=100,
        ge=1,
        le=200,
        description="再ランキング対象件数（1-200件、デフォルト100件）",
    )
    reranking_batch_size: int = Field(
        default=20,
        ge=1,
        le=50,
        description="再ランキングのバッチサイズ（1-50件、デフォルト20件）",
    )
