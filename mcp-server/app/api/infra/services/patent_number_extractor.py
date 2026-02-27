"""
PDF特許番号抽出器

PDFから特許番号を抽出する機能を提供します。
3段階フォールバックシステムにより、高精度・低コストで特許番号を抽出します。
"""

import logging
import os
import re
import uuid
from typing import Optional

import fitz
import pytesseract
from PIL import Image

logger = logging.getLogger(__name__)

__all__ = [
    "PatentNumberExtractor",
    "extract_patent_number_from_text",
]


def extract_patent_number_from_text(text: str) -> dict[str, str | None]:
    """
    テキストから特許番号を抽出（正規表現ベース）

    優先順位:
    1. Google Patents形式 (JP + 10-13桁数字 + Kind Code)
    2. 日本語公開形式 (特開YYYY-NNNNNN)
    3. 日本語登録形式 (特許NNNNNNN号)

    Args:
        text: 抽出対象テキスト

    Returns:
        {
            "patent_number": "特開2021-123456",  # 人間可読形式
            "patent_code": "JP2021123456A",      # Google Patents形式
            "kind_code": "A",                     # 公報種別
        }

    Examples:
        >>> extract_patent_number_from_text("JP2021123456A")
        {
            "patent_number": "特開2021-123456",
            "patent_code": "JP2021123456A",
            "kind_code": "A"
        }

        >>> extract_patent_number_from_text("特開2021-123456")
        {
            "patent_number": "特開2021-123456",
            "patent_code": "JP2021123456A",
            "kind_code": "A"
        }

        >>> extract_patent_number_from_text("特許7748603号")
        {
            "patent_number": "特許7748603号",
            "patent_code": "JP7748603B2",
            "kind_code": "B2"
        }
    """

    # パターン1: Google Patents形式 (JP + 7-13桁数字 + Kind Code)
    pattern_google = r"JP([0-9]{7,13})([A-Z][0-9]?)"
    match = re.search(pattern_google, text)
    if match:
        number = match.group(1)      # "2021123456"
        kind_code = match.group(2)   # "A"
        patent_code = f"JP{number}{kind_code}"  # "JP2021123456A"

        # 人間可読形式に変換
        if kind_code.startswith("A"):
            # 公開系: 特開{year}-{number}
            if len(number) >= 5:
                year = number[:4]       # "2021"
                pub_number = number[4:] # "123456"
                patent_number = f"特開{year}-{pub_number}"  # "特開2021-123456"
            else:
                patent_number = patent_code
        elif kind_code.startswith("B"):
            # 登録系: 特許{number}号
            patent_number = f"特許{number}号"  # "特許7748603号"
        else:
            patent_number = patent_code

        return {
            "patent_number": patent_number,
            "patent_code": patent_code,
            "kind_code": kind_code,
        }

    # パターン2: 日本語公開形式 (特開YYYY-NNNNNN)
    pattern_koukai = r"特開([0-9]{4})-?([0-9]{6,7})"
    match = re.search(pattern_koukai, text)
    if match:
        year = match.group(1)        # "2021"
        pub_number = match.group(2)  # "123456"
        patent_number = f"特開{year}-{pub_number}"  # "特開2021-123456"
        number = f"{year}{pub_number}"               # "2021123456"
        patent_code = f"JP{number}A"                 # "JP2021123456A"

        return {
            "patent_number": patent_number,
            "patent_code": patent_code,
            "kind_code": "A",
        }

    # パターン3: 日本語登録形式 (特許NNNNNNN号)
    pattern_tokkyou = r"特許([0-9]{7})号"
    match = re.search(pattern_tokkyou, text)
    if match:
        number = match.group(1)  # "7748603"
        patent_number = f"特許{number}号"  # "特許7748603号"
        patent_code = f"JP{number}B2"     # "JP7748603B2"（Kind Codeは推測）

        return {
            "patent_number": patent_number,
            "patent_code": patent_code,
            "kind_code": "B2",
        }

    # 全パターンマッチ失敗
    return {
        "patent_number": None,
        "patent_code": None,
        "kind_code": None,
    }


class PatentNumberExtractor:
    """
    PDF特許番号抽出器（3段階フォールバック）

    PDFから特許番号を抽出する機能を提供します。

    フォールバック順序:
        Layer 1: ファイル名推定（補助的）
        Layer 2: PyMuPDF + 正規表現（優先）
        Layer 3: Tesseract OCR + 正規表現

    Examples:
        >>> extractor = PatentNumberExtractor()
        >>> result = await extractor.extract_patent_number(
        ...     pdf_binary=pdf_content,
        ...     filename="JP2021123456.pdf"
        ... )
        >>> print(result["patent_code"])
        "JP2021123456A"
    """

    def __init__(self):
        """
        コンストラクタ
        """
        pass

    async def extract_patent_number(
        self,
        pdf_binary: bytes,
        filename: Optional[str] = None,
    ) -> dict[str, str | None]:
        """
        PDFから特許番号を抽出（3段階フォールバック）

        Args:
            pdf_binary: PDFファイルのバイナリデータ
            filename: ファイル名（オプション）

        Returns:
            {
                "patent_number": "特開2021-123456",   # 人間可読形式
                "patent_code": "JP2021123456A",       # Google Patents形式
                "kind_code": "A",                      # 公報種別
                "extraction_method": "pymupdf",        # 抽出方法
                "confidence": "high"                   # 信頼度
            }

        Raises:
            なし（エラー時もNoneを返して処理続行）
        """

        try:
            # Layer 1: ファイル名から推定（補助的）
            if filename:
                result = self._extract_from_filename(filename)
                if result["patent_code"]:
                    result["extraction_method"] = "filename"
                    result["confidence"] = "low"
                    logger.info(
                        f"特許番号抽出成功 (filename): {result['patent_code']}"
                    )
                    return result

            # Layer 2: PyMuPDF埋め込みテキスト + 正規表現
            text = self._extract_text_with_pymupdf(pdf_binary)
            if text and len(text.strip()) > 100:
                result = self._extract_from_text(text)
                if result["patent_code"]:
                    result["extraction_method"] = "pymupdf"
                    result["confidence"] = "high"
                    logger.info(
                        f"特許番号抽出成功 (pymupdf): {result['patent_code']}"
                    )
                    return result

            # Layer 3: Tesseract OCR + 正規表現
            try:
                text = self._extract_text_with_ocr(pdf_binary)
                if text:
                    result = self._extract_from_text(text)
                    if result["patent_code"]:
                        result["extraction_method"] = "ocr"
                        result["confidence"] = "medium"
                        logger.info(
                            f"特許番号抽出成功 (ocr): {result['patent_code']}"
                        )
                        return result
            except Exception as e:
                logger.warning(f"Tesseract OCR失敗: {e}")

            # 抽出失敗 - 詳細ログを出力
            pdf_size_kb = len(pdf_binary) / 1024
            logger.error(
                f"特許番号の抽出に失敗しました: "
                f"filename={filename}, "
                f"pdf_size={pdf_size_kb:.2f}KB, "
                f"layers_tried=['filename', 'pymupdf', 'tesseract_ocr']"
            )

            # JSON形式の構造化ログ（監視システム用）
            logger.error(
                "extraction_failed",
                extra={
                    "event": "patent_number_extraction_failed",
                    "filename": filename or "unknown",
                    "pdf_size_kb": pdf_size_kb,
                    "layers_attempted": ["filename", "pymupdf", "tesseract_ocr"],
                },
            )

            return {
                "patent_number": None,
                "patent_code": None,
                "kind_code": None,
                "extraction_method": "failed",
                "confidence": "none"
            }

        except Exception as e:
            # 予期しないエラー
            logger.exception(f"特許番号抽出中に予期しないエラーが発生: {e}")

            # 仮のpatent_code生成（処理続行）
            fallback_code = f"UNKNOWN_{uuid.uuid4().hex[:8]}"
            return {
                "patent_number": fallback_code,
                "patent_code": fallback_code,
                "kind_code": None,
                "extraction_method": "error_fallback",
                "confidence": "none"
            }

    def _extract_from_filename(self, filename: str) -> dict:
        """
        ファイル名から特許番号を抽出（Layer 1）

        Args:
            filename: ファイル名（例: "JP2021123456.pdf"）

        Returns:
            {
                "patent_number": "JP2021123456A",
                "patent_code": "JP2021123456A",
                "kind_code": "A",
            }
        """
        basename = os.path.splitext(filename)[0]  # 拡張子を削除

        # 正規表現: JP + 数字 + (Kind Code)
        match = re.search(r"(JP[0-9]{10,13})([A-Z][0-9]?)?", basename)
        if match:
            number = match.group(1)              # "JP2021123456"
            kind_code = match.group(2) or "A"    # "A"（デフォルト）
            patent_code = f"{number}{kind_code}" # "JP2021123456A"

            # 既存の変換関数を使用して正しいフォーマットに変換
            return extract_patent_number_from_text(patent_code)

        return {"patent_number": None, "patent_code": None, "kind_code": None}

    def _extract_text_with_pymupdf(self, pdf_binary: bytes) -> str:
        """
        PyMuPDFでテキスト抽出（Layer 2）

        最初の5ページのみ処理（特許番号は表紙にある）

        Args:
            pdf_binary: PDFファイルのバイナリデータ

        Returns:
            抽出テキスト
        """
        doc = fitz.open(stream=pdf_binary, filetype="pdf")
        text = ""

        # 最初の5ページのみ（特許番号は表紙にある）
        for page_num, page in enumerate(doc, start=1):
            if page_num > 5:
                break
            text += page.get_text()

        doc.close()
        return text.strip()

    def _extract_text_with_ocr(self, pdf_binary: bytes) -> str:
        """
        Tesseract OCRでテキスト抽出（Layer 3）

        最初の5ページのみ処理（800dpi超高解像度）

        Args:
            pdf_binary: PDFファイルのバイナリデータ

        Returns:
            抽出テキスト
        """
        doc = fitz.open(stream=pdf_binary, filetype="pdf")
        text = ""

        # 最初の5ページのみ（Vision API削除後の精度向上のため拡大）
        for page_num, page in enumerate(doc, start=1):
            if page_num > 5:
                break

            # 800dpi超高解像度でピクセルマップ取得（精度向上）
            pix = page.get_pixmap(dpi=800)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)

            # Tesseract OCR実行
            text += pytesseract.image_to_string(
                img,
                lang="eng+jpn",        # 英語+日本語
                config="--psm 6 --oem 3"  # ページセグメンテーションモード6、OCRエンジンモード3
            )

        doc.close()
        return text.strip()

    def _extract_from_text(self, text: str) -> dict:
        """
        テキストから正規表現で特許番号を抽出

        Args:
            text: 抽出対象テキスト

        Returns:
            {
                "patent_number": "特開2021-123456",
                "patent_code": "JP2021123456A",
                "kind_code": "A",
            }
        """
        return extract_patent_number_from_text(text)
