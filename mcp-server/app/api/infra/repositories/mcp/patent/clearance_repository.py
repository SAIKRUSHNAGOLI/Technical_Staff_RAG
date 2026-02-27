from app.api.application.repositories.mcp.patent import ClearanceRepositoryProtocol
from app.api.infra.repositories.mcp.patent.base_clearance_repository import (
    BaseClearanceRepository,
)

__all__ = [
    "ClearanceRepository",
]


class ClearanceRepository(BaseClearanceRepository, ClearanceRepositoryProtocol):
    """
    リポジトリ（特許クリアランス分析ツール）
    """

    # ベースクラスのメソッドをそのまま使用するため、固有の実装なし
    pass
