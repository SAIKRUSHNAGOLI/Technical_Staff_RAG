from pydantic import BaseModel, Field

__all__ = [
    "KeywordClearanceResponse",
    "SummaryTableItemSchema",
    "ClaimEvaluationItemSchema",
    "ClaimItemEvaluationSchema",
]


class SummaryTableItemSchema(BaseModel):
    """
    対比表（サマリー表）項目スキーマ
    """

    patent_number: str = Field(..., description="特許番号")
    patent_code: str = Field(..., description="特許コード")
    patent_title: str = Field(..., description="特許の名称")
    overall_judgment: str = Field(
        ..., description="総合判定（○/△/×）"
    )
    judgment_reason: str = Field(
        ..., description="総合判定理由"
    )
    matched_keywords: list[str] = Field(
        default_factory=list, description="一致したキーワードのリスト"
    )
    matched_locations: list[str] = Field(
        default_factory=list, description="キーワードが含まれていた箇所のリスト"
    )
    google_patents_url: str = Field(
        default="", description="Google Patents URL"
    )
    importance_score: float = Field(
        default=0.0, description="重要度スコア（一致したキーワードの重要度の合計）"
    )


class ClaimItemEvaluationSchema(BaseModel):
    """
    構成要件ごとの評価スキーマ
    """

    item_number: str = Field(..., description="構成要件番号")
    item_description: str = Field(..., description="構成要件の説明")
    evaluation: str = Field(..., description="評価基準（○/△/×）")
    base_keyword: str = Field(..., description="ベースキーワード")
    matched_word: str = Field(
        ..., description="請求項の要件に含まれている具体的なキーワード"
    )
    explanation: str = Field(
        ...,
        description="説明（○の場合: 含まれている特許箇所、△の場合: 何のワードが含まれていないので判定できないか、×の場合: 記載なし）",
    )


class ClaimEvaluationItemSchema(BaseModel):
    """
    請求項ごとの評価スキーマ
    """

    patent_number: str = Field(..., description="特許番号")
    claim_number: str = Field(..., description="請求項番号")
    claim_content: str = Field(..., description="請求項内容")
    claim_item_evaluations: list[ClaimItemEvaluationSchema] = Field(
        default_factory=list, description="構成要件ごとの評価リスト"
    )


class KeywordClearanceResponse(BaseModel):
    """
    レスポンスデータ（キーワード特許クリアランス分析ツール）
    """

    summary_table: list[SummaryTableItemSchema] = Field(
        default_factory=list,
        description="対比表（サマリー表）",
    )
    claim_evaluations: list[ClaimEvaluationItemSchema] = Field(
        default_factory=list,
        description="請求項・構成要件ごとの評価リスト",
    )
    total_patents: int = Field(
        default=0,
        description="分析した特許の総数",
    )
    match_count: int = Field(
        default=0,
        description="一致可能性あり（○）の特許数",
    )
    uncertain_count: int = Field(
        default=0,
        description="不確実（△）の特許数",
    )
    mismatch_count: int = Field(
        default=0,
        description="不一致（×）の特許数",
    )
