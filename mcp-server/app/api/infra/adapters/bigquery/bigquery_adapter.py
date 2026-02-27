"""BigQuery Adapter"""

import logging
from typing import Any, Dict, List, Optional

from google.cloud import bigquery

logger = logging.getLogger(__name__)

__all__ = ["BigQueryAdapter"]


class BigQueryAdapter:
    """BigQuery アダプター"""

    # デフォルト設定
    DEFAULT_PROJECT_ID = "main-design-387806"
    DEFAULT_DATASET = "usage_analysis"
    DEFAULT_TABLE = "bi_data_ver3"

    # 検索対象カラムのリスト
    DEFAULT_TARGET_COLUMNS = [
        "material_text",  # 構成要素
        "example_name",  # 実施例
        "title",  # タイトル
        "claim_text",  # 請求項
        "usage_text",  # 使用用途
    ]

    # カラム名マッピング: 日本語名 → カラム名
    COLUMN_NAME_MAPPING = {
        "構成要素": "material_text",
        "素材": "material_text",
        "材料": "material_text",
        "実施例": "example_name",
        "タイトル": "title",
        "題名": "title",
        "名称": "title",
        "請求項": "claim_text",
        "クレーム": "claim_text",
        "使用用途": "usage_text",
        "用途": "usage_text",
    }

    def __init__(
        self,
        project_id: Optional[str] = None,
        dataset: Optional[str] = None,
        table: Optional[str] = None,
    ):
        """
        コンストラクタ

        Args:
            project_id: GCPプロジェクトID（Noneの場合はデフォルト値を使用）
            dataset: BigQueryデータセットID（Noneの場合はデフォルト値を使用）
            table: BigQueryテーブルID（Noneの場合はデフォルト値を使用）
        """
        self.project_id = project_id or self.DEFAULT_PROJECT_ID
        self.dataset = dataset or self.DEFAULT_DATASET
        self.table = table or self.DEFAULT_TABLE
        self.client = bigquery.Client(project=self.project_id)

    def search_keywords_with_column_mapping(
        self,
        keyword_column_mappings: List[Dict[str, Any]],
        keyword_match_mode: str = "OR",
        claim_date_from: Optional[str] = None,
        claim_date_to: Optional[str] = None,
        stage: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        キーワードごとに異なるカラムを指定して検索

        Args:
            keyword_column_mappings: キーワードとカラムのマッピングリスト
                例: [
                    {"keyword": "アルコール", "target_columns": ["claim_text"]},
                    {"keyword": "樹脂", "target_columns": ["material_text"]},
                ]
            keyword_match_mode: "AND" または "OR" （複数キーワードの結合方法）
            claim_date_from: 出願年From (YYYY-MM-DD形式)
            claim_date_to: 出願年To (YYYY-MM-DD形式)
            stage: 特許ステータス（無効/審査中/審査請求前/有効）

        Returns:
            検索結果のレコードリスト
        """
        if not keyword_column_mappings:
            raise ValueError("少なくとも1つのキーワード・カラムマッピングを指定してください")

        full_table = f"`{self.project_id}.{self.dataset}.{self.table}`"

        # 各キーワードの検索条件を生成
        keyword_conditions = []
        for mapping in keyword_column_mappings:
            keyword = mapping.get("keyword", "")
            target_columns = mapping.get("target_columns", self.DEFAULT_TARGET_COLUMNS)

            if not keyword:
                continue

            # SQLエスケープ
            safe_keyword = keyword.replace("'", "\\'")

            # 各カラムに対する検索条件（OR結合）
            column_conditions = []
            for col in target_columns:
                # LIKE検索（部分一致）
                column_conditions.append(f"{col} LIKE '%{safe_keyword}%'")

            # カラム条件をORで結合
            if column_conditions:
                keyword_condition = "(" + " OR ".join(column_conditions) + ")"
                keyword_conditions.append(keyword_condition)

        if not keyword_conditions:
            raise ValueError("有効なキーワードが見つかりませんでした")

        # キーワード条件をANDまたはORで結合
        keyword_match_operator = " AND " if keyword_match_mode.upper() == "AND" else " OR "
        where_clause = keyword_match_operator.join(keyword_conditions)

        # フィルタリング条件を追加
        filter_conditions = []

        # 出願年フィルタ
        if claim_date_from:
            filter_conditions.append(f"claim_date >= '{claim_date_from}'")
        if claim_date_to:
            filter_conditions.append(f"claim_date <= '{claim_date_to}'")

        # 特許ステータスフィルタ
        if stage:
            safe_stage = stage.replace("'", "\\'")
            filter_conditions.append(f"stage = '{safe_stage}'")

        # WHERE句を構築
        if filter_conditions:
            where_clause = f"({where_clause}) AND " + " AND ".join(filter_conditions)

        query = f"""
        SELECT *
        FROM {full_table}
        WHERE {where_clause}
        LIMIT 1000
        """

        logger.info("Executing BigQuery search query")

        try:
            # 実行
            query_job = self.client.query(query)
            result = query_job.result()

            # 結果を辞書形式で取得
            rows = [dict(row) for row in result]

            logger.info(f"BigQuery search completed: {len(rows)} results found")

            return rows

        except Exception as e:
            logger.error(f"BigQuery search error: {str(e)}", exc_info=True)
            raise
