"""
型定義（特許クリアランス分析）

クリアランス分析で使用するデータ構造を定義するTypedDictを提供します。
"""

from typing import TypedDict

__all__ = [
    "PatentClaimImage",
    "PatentClearanceData",
]


class PatentClaimImage(TypedDict, total=False):
    """
    特許請求項の画像データ

    Attributes:
        claim_number: 請求項番号
        filename: ファイル名
        category: カテゴリ（例: "化学式"）
        blob_path: Blob Storageのパス
        base64_data: Base64エンコードされた画像データ（オプション）
    """

    claim_number: int
    filename: str
    category: str
    blob_path: str
    base64_data: str  # オプション


class PatentClearanceData(TypedDict, total=False):
    """
    クリアランス分析用の特許データ

    クリアランス分析で使用する特許データの構造を定義します。
    total=Falseにより、全てのフィールドがオプショナルになります。
    これにより、部分的なデータでも型チェックが通ります。

    Attributes:
        patent_number: 特許番号（人間可読形式、例: 特開2005-132889）
        patent_code: 特許番号（正規化形式、例: JP2005132889）
        title: 発明の名称
        abstract: 要約
        claims: 請求項
        description: 詳細な説明
        applicant: 出願人
        inventor: 発明者
        application_date: 出願日
        publication_date: 公開日
        registration_date: 登録日
        kind_code: 種別コード（例: "B2"）
        claim_images: 請求項に関連する画像データのリスト
        claims_detail: 請求項詳細（請求項番号、テキスト、構成要件を含む）
    """

    # 必須フィールド
    patent_number: str
    patent_code: str

    # 基本情報
    title: str
    abstract: str
    claims: str
    description: str

    # 拡張メタデータ
    applicant: str
    inventor: str
    application_date: str
    publication_date: str
    registration_date: str
    kind_code: str

    # 画像データ
    claim_images: list[PatentClaimImage]

    # 請求項詳細（構成要件を含む）
    claims_detail: list[dict]
