"""
特許ホワイトスペース探索 Ver.2 のエンティティ
"""

from pydantic import BaseModel

__all__ = [
    "ProvisionalClaimItemEntity",
    "ProvisionalClaimEntity",
    "ComparisonResultEntity",
    "DetailedComparisonResultEntity",
    "PatentComparisonEntity",
    "PatentDetailedComparisonEntity",
    "WhitespaceSearchV2Phase1Entity",
    "WhitespaceSearchV2Phase2Entity",
]


class ProvisionalClaimItemEntity(BaseModel):
    """仮請求項の構成要件エンティティ"""

    item_number: str  # 構成要件番号（"1", "2", "3"など）
    item_description: str  # 構成要件の説明


class ProvisionalClaimEntity(BaseModel):
    """仮請求項エンティティ"""

    claim_number: str  # 請求項番号
    claim_content: str  # 請求項の内容
    claim_items: list[ProvisionalClaimItemEntity]  # 構成要件リスト


class ComparisonResultEntity(BaseModel):
    """比較結果エンティティ（Phase 1用）"""

    claim_number: str  # 請求項番号
    claim_item_number: str  # 構成要件番号
    judgment: str  # 判定（"○" | "△" | "×"）
    reference_location: str  # 記載場所


class DetailedComparisonResultEntity(BaseModel):
    """詳細比較結果エンティティ（Phase 2用）"""

    claim_number: str  # 請求項番号
    claim_item_number: str  # 構成要件番号
    judgment: str  # 判定（"○" | "△" | "×"）
    score: int  # スコア（0-100%）
    reference_location: str  # 記載場所
    rationale: str  # 根拠


class PatentComparisonEntity(BaseModel):
    """特許比較エンティティ（Phase 1用）"""

    patent_number: str  # 特許番号
    patent_title: str  # 特許の名称
    comparison_results: list[ComparisonResultEntity]  # 比較結果リスト


class PatentDetailedComparisonEntity(BaseModel):
    """特許詳細比較エンティティ（Phase 2用）"""

    patent_number: str  # 特許番号
    patent_title: str  # 特許の名称
    comparison_results: list[DetailedComparisonResultEntity]  # 詳細比較結果リスト


class WhitespaceSearchV2Phase1Entity(BaseModel):
    """ホワイトスペース探索 Ver.2 Phase 1 エンティティ"""

    provisional_claims: list[ProvisionalClaimEntity]  # 仮請求項リスト
    patents: list[PatentComparisonEntity]  # 特許比較リスト
    total_count: int  # 取得した特許の総数


class WhitespaceSearchV2Phase2Entity(BaseModel):
    """ホワイトスペース探索 Ver.2 Phase 2 エンティティ"""

    provisional_claims: list[ProvisionalClaimEntity]  # 仮請求項リスト
    patents: list[PatentDetailedComparisonEntity]  # 特許詳細比較リスト
    total_count: int  # 分析した特許の総数
    match_count: int  # 一致（○）の数
    uncertain_count: int  # 不確実（△）の数
    mismatch_count: int  # 不一致（×）の数
