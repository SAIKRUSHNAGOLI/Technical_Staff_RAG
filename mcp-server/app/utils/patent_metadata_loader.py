"""
特許メタデータCSVローダー

CSVファイルから特許メタデータを読み込み、特許番号による高速検索を提供します。
"""

import csv
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

from app.api.infra.services.patent_number_extractor import (
    extract_patent_number_from_text,
)

logger = logging.getLogger(__name__)

__all__ = ["PatentMetadataLoader"]


class PatentMetadataLoader:
    """
    特許メタデータCSVローダー

    CSVファイルから特許メタデータを読み込み、
    特許番号（patent_code）による高速検索を提供します。

    Examples:
        >>> loader = PatentMetadataLoader("クリアランス特許メタデータ.csv")
        >>> metadata = loader.get_metadata("JP2025036041A")
        >>> print(metadata["出願人/権利者"])
        "長春人造樹脂廠股▲分▼有限公司"

    Attributes:
        csv_path (str): CSVファイルのパス
        metadata_cache (dict[str, dict]): 特許番号をキーとするメタデータキャッシュ
        total_records (int): 読み込んだレコード数
    """

    def __init__(self, csv_path: str):
        """
        コンストラクタ

        Args:
            csv_path: CSVファイルのパス

        Raises:
            FileNotFoundError: CSVファイルが存在しない場合
            ValueError: CSVファイルのフォーマットが不正な場合
        """
        self.csv_path = csv_path
        self.metadata_cache: dict[str, dict] = {}
        self.total_records = 0

        # CSVファイルの存在確認
        if not Path(csv_path).exists():
            raise FileNotFoundError(f"CSVファイルが見つかりません: {csv_path}")

        # メタデータを読み込み
        self._load_metadata()

        logger.info(
            f"特許メタデータを読み込みました: {self.total_records}件 (キャッシュ: {len(self.metadata_cache)}件)"
        )

    def _load_metadata(self) -> None:
        """
        CSVファイルを読み込んでキャッシュに格納する

        CSVの「文献番号」「公開番号」「登録番号」から patent_code を生成し、
        インメモリキャッシュに格納します。

        Raises:
            ValueError: CSVファイルのフォーマットが不正な場合
        """
        try:
            with open(self.csv_path, "r", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)

                # ヘッダー検証
                if not reader.fieldnames:
                    raise ValueError("CSVファイルにヘッダーがありません")

                required_fields = ["文献番号"]
                for field in required_fields:
                    if field not in reader.fieldnames:
                        raise ValueError(f"必須カラム '{field}' が見つかりません")

                for row in reader:
                    self.total_records += 1

                    # 文献番号と公開番号の両方でキャッシュ
                    # （同一特許が複数の番号を持つ場合に対応）
                    patent_codes = set()

                    # 文献番号から patent_code を生成
                    if row.get("文献番号"):
                        patent_code = self._convert_to_patent_code(row["文献番号"])
                        if patent_code:
                            patent_codes.add(patent_code)

                    # 公開番号から patent_code を生成
                    if row.get("公開番号"):
                        patent_code = self._convert_to_patent_code(row["公開番号"])
                        if patent_code:
                            patent_codes.add(patent_code)

                    # 登録番号から patent_code を生成
                    if row.get("登録番号"):
                        patent_code = self._convert_to_patent_code(row["登録番号"])
                        if patent_code:
                            patent_codes.add(patent_code)

                    # 各 patent_code でキャッシュに登録
                    for patent_code in patent_codes:
                        if patent_code:
                            self.metadata_cache[patent_code] = row

        except Exception as e:
            logger.error(f"CSV読み込みエラー: {self.csv_path}, {e}")
            raise

    def get_metadata(self, patent_code: str) -> Optional[dict]:
        """
        特許番号からメタデータを取得する

        Args:
            patent_code: 特許番号（例: JP2025036041A）

        Returns:
            マッチしたメタデータ行、または None

        Examples:
            >>> loader = PatentMetadataLoader("metadata.csv")
            >>> metadata = loader.get_metadata("JP2025036041A")
            >>> metadata["出願人/権利者"]
            "長春人造樹脂廠股▲分▼有限公司"
        """
        return self.metadata_cache.get(patent_code)

    def _convert_to_patent_code(self, japanese_number: str) -> str:
        """
        日本語特許番号を patent_code に変換する

        Args:
            japanese_number: 日本語特許番号（例: "特開2025-036041"）

        Returns:
            patent_code（例: "JP2025036041A"）、変換失敗時は空文字列

        Examples:
            >>> loader = PatentMetadataLoader("metadata.csv")
            >>> loader._convert_to_patent_code("特開2025-036041")
            "JP2025036041A"
            >>> loader._convert_to_patent_code("特許7759425号")
            "JP7759425B2"
            >>> loader._convert_to_patent_code("特許7748603")
            "JP7748603B2"
        """
        if not japanese_number:
            return ""

        try:
            # CSVの「文献番号」には「号」がない場合があるため、補完する
            normalized_number = japanese_number.strip()
            if normalized_number.startswith("特許") and not normalized_number.endswith("号"):
                normalized_number = normalized_number + "号"

            result = extract_patent_number_from_text(normalized_number)
            patent_code = result.get("patent_code", "")
            return patent_code if patent_code else ""
        except Exception as e:
            logger.warning(
                f"特許番号変換エラー: {japanese_number}, {e}"
            )
            return ""

    def parse_date(self, date_str: str) -> Optional[str]:
        """
        日付文字列を ISO 8601 形式に変換する

        Args:
            date_str: 日付文字列（例: "2024/03/25"）

        Returns:
            ISO 8601 形式の日付文字列（例: "2024-03-25T00:00:00Z"）、
            変換失敗時は None

        Examples:
            >>> loader = PatentMetadataLoader("metadata.csv")
            >>> loader.parse_date("2024/03/25")
            "2024-03-25T00:00:00Z"
            >>> loader.parse_date("")
            None
            >>> loader.parse_date("invalid")
            None
        """
        if not date_str or date_str.strip() == "":
            return None

        try:
            # YYYY/MM/DD 形式をパース
            dt = datetime.strptime(date_str.strip(), "%Y/%m/%d")
            # ISO 8601 形式に変換（UTC タイムゾーン）
            return dt.isoformat() + "Z"
        except Exception as e:
            logger.warning(f"日付パースエラー: {date_str}, {e}")
            return None

    def get_stats(self) -> dict:
        """
        統計情報を取得する

        Returns:
            統計情報の辞書

        Examples:
            >>> loader = PatentMetadataLoader("metadata.csv")
            >>> stats = loader.get_stats()
            >>> stats["total_records"]
            961
            >>> stats["cached_patent_codes"]
            961
        """
        return {
            "csv_path": self.csv_path,
            "total_records": self.total_records,
            "cached_patent_codes": len(self.metadata_cache),
        }
