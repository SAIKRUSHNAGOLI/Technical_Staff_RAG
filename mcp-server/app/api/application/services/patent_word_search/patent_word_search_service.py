"""Patent Word Search Service"""

import logging
from typing import Any, Dict, List, Optional

from app.api.infra.adapters.bigquery import BigQueryAdapter

logger = logging.getLogger(__name__)

__all__ = ["PatentWordSearchService"]


class PatentWordSearchService:
    """特許ワード検索サービス"""

    def __init__(self, bigquery_adapter: BigQueryAdapter):
        """
        コンストラクタ

        Args:
            bigquery_adapter: BigQueryアダプター
        """
        self._bigquery_adapter = bigquery_adapter

    async def search_keywords(
        self,
        keyword_column_mappings: List[Dict[str, Any]],
        keyword_match_mode: str = "OR",
        claim_date_from: Optional[str] = None,
        claim_date_to: Optional[str] = None,
        stage: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        キーワード検索を実行

        Args:
            keyword_column_mappings: キーワード・カラムマッピングリスト
                例: [
                    {"keyword": "アルコール", "target_columns": ["claim_text"]},
                    {"keyword": "樹脂", "target_columns": ["material_text"]},
                ]
            keyword_match_mode: キーワードマッチモード（AND または OR）
            claim_date_from: 出願年From（YYYY-MM-DD形式）
            claim_date_to: 出願年To（YYYY-MM-DD形式）
            stage: 特許ステータス（無効/審査中/審査請求前/有効）

        Returns:
            検索結果のレコードリスト
        """
        logger.info(
            f"Executing patent word search: {len(keyword_column_mappings)} keyword mappings, "
            f"match_mode={keyword_match_mode}"
        )

        # BigQueryアダプターを使って検索を実行
        results = self._bigquery_adapter.search_keywords_with_column_mapping(
            keyword_column_mappings=keyword_column_mappings,
            keyword_match_mode=keyword_match_mode,
            claim_date_from=claim_date_from,
            claim_date_to=claim_date_to,
            stage=stage,
        )

        logger.info(f"Patent word search completed: {len(results)} results found")

        return results
