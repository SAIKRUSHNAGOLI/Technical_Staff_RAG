from pydantic import BaseModel, Field

__all__ = [
    "WhitespaceSearchV2Phase2Request",
]


class WhitespaceSearchV2Phase2Request(BaseModel):
    """
    リクエストデータ（特許ホワイトスペース探索 Ver.2 - Phase 2）
    """

    provisional_claims: list[str] = Field(
        ...,
        description="仮請求項リスト（申請予定の特許の請求項内容）",
        min_length=1,
    )
    target_patent_numbers: list[str] = Field(
        ...,
        description="対象特許番号リスト（最大20件）",
        min_length=1,
        max_length=20,
    )
    step1_comparison_table: dict = Field(
        ...,
        description="Step1の比較表結果（構成要件分解・判定・記載場所を含む）",
    )
    temperature: float = Field(
        default=0.1,
        ge=0.0,
        le=1.0,
        description="温度パラメータ（0.0-1.0、デフォルト0.1）",
    )
