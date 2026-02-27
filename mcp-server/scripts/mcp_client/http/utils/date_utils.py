"""
日付関連のユーティリティ関数
"""

from datetime import date, datetime

__all__ = [
    "parse_iso_date",
]


def parse_iso_date(date_str: str | None) -> date | None:
    """
    日付文字列を日付オブジェクトに変換する

    - ISO 8601形式の日付文字列を日付オブジェクトに変換する

    Args:
        date_str: 日付文字列

    Returns:
        dateオブジェクト、変換できない場合はNone

    Examples:
        >>> parse_iso_date("2023-12-25")
        date(2023, 12, 25)
        >>> parse_iso_date(None)
        None
        >>> parse_iso_date("invalid")
        None
    """

    if not date_str:
        return None
    try:
        return datetime.strptime(date_str, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None
