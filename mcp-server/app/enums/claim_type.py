import enum

__all__ = [
    "ClaimType",
]


class ClaimType(str, enum.Enum):
    """
    請求項の種別

    特許請求項には独立請求項と従属請求項があります。
    """

    INDEPENDENT = "independent"  # 独立請求項
    DEPENDENT = "dependent"  # 従属請求項
