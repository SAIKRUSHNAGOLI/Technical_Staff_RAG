from enum import Enum

__all__ = [
    "VisionDetail",
]


class VisionDetail(str, Enum):
    """
    Vision API詳細度
    """

    LOW = "low"  # 低解像度（高速・低コスト）
    HIGH = "high"  # 高解像度（高品質）
    AUTO = "auto"  # 自動選択
