"""
特許ファイル名バリデーター

特許PDFファイル名の命名規則をチェックする機能を提供します。
"""

import logging
import re
from typing import TypedDict

logger = logging.getLogger(__name__)

__all__ = [
    "PatentFilenameValidator",
    "validate_patent_filename",
]


class ValidationResult(TypedDict):
    """
    バリデーション結果

    Attributes:
        is_valid: 有効なファイル名かどうか
        patent_code: 抽出された特許コード（例: JP2021123456A）
        warning: 警告メッセージ（バリデーション失敗時）
    """

    is_valid: bool
    patent_code: str | None
    warning: str | None


def validate_patent_filename(filename: str) -> ValidationResult:
    """
    特許ファイル名の命名規則をチェックする

    推奨形式: JP{number}{kind_code}.pdf
    例: JP2021123456A.pdf, JP7748603B2.pdf

    Args:
        filename: ファイル名

    Returns:
        ValidationResult辞書

    Examples:
        >>> validate_patent_filename("JP2021123456A.pdf")
        {
            "is_valid": True,
            "patent_code": "JP2021123456A",
            "warning": None
        }

        >>> validate_patent_filename("invalid_file.pdf")
        {
            "is_valid": False,
            "patent_code": None,
            "warning": "ファイル名が推奨形式に従っていません: invalid_file.pdf"
        }
    """

    # パターン: JP + 7-13桁数字 + Kind Code + .pdf
    pattern = r"^(JP[0-9]{7,13}[A-Z][0-9]?)\.pdf$"
    match = re.match(pattern, filename, re.IGNORECASE)

    if match:
        patent_code = match.group(1).upper()  # "JP2021123456A"
        return {
            "is_valid": True,
            "patent_code": patent_code,
            "warning": None,
        }

    # バリデーション失敗
    warning_message = (
        f"ファイル名が推奨形式に従っていません: {filename} "
        f"(推奨形式: JP{{number}}{{kind_code}}.pdf、例: JP2021123456A.pdf)"
    )

    return {
        "is_valid": False,
        "patent_code": None,
        "warning": warning_message,
    }


class PatentFilenameValidator:
    """
    特許ファイル名バリデーター（クラス版）

    ファイル名の命名規則をチェックし、警告ログを出力します。

    Examples:
        >>> validator = PatentFilenameValidator()
        >>> result = validator.validate("JP2021123456A.pdf")
        >>> print(result["is_valid"])
        True

        >>> validator.validate_with_logging("invalid_file.pdf")
        # WARNING ログが出力される
    """

    def validate(self, filename: str) -> ValidationResult:
        """
        ファイル名をバリデートする

        Args:
            filename: ファイル名

        Returns:
            ValidationResult辞書
        """
        return validate_patent_filename(filename)

    def validate_with_logging(self, filename: str) -> ValidationResult:
        """
        ファイル名をバリデートし、警告ログを出力する

        Args:
            filename: ファイル名

        Returns:
            ValidationResult辞書
        """
        result = self.validate(filename)

        if not result["is_valid"]:
            logger.warning(result["warning"])

        return result

    def get_patent_code_from_filename(self, filename: str) -> str | None:
        """
        ファイル名から特許コードを抽出する（バリデーション付き）

        Args:
            filename: ファイル名

        Returns:
            特許コード（バリデーション失敗時はNone）
        """
        result = self.validate_with_logging(filename)
        return result["patent_code"]
