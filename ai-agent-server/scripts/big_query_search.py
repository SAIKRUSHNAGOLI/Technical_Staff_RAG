from google.cloud import bigquery

########################################################
# 定数系
########################################################
PROJECT_ID = "main-design-387806"
DATASET = "usage_analysis"
TABLE = "bi_data_ver3"

# 検索対象カラムのリスト: 構成要素, 実施例, タイトル, 請求項, 使用用途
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

# カラム名 → 日本語名 (逆マッピング)
COLUMN_NAME_REVERSE_MAPPING = {
    "material_text": "構成要素",
    "example_name": "実施例",
    "title": "タイトル",
    "claim_text": "請求項",
    "usage_text": "使用用途",
}


def search_keywords_in_table(
    project_id: str,
    dataset_id: str,
    table_id: str,
    keywords: list[str],
    target_columns: list[str] | None = None,
    use_regex: bool = False,
    keyword_match_mode: str = "OR",
) -> list[dict]:
    """
    指定テーブル中の複数カラムから複数キーワードを検索する。

    Args:
        project_id: GCPプロジェクトID
        dataset_id: BigQueryデータセットID
        table_id: BigQueryテーブルID
        keywords: 検索キーワードのリスト
        target_columns: 検索対象カラムのリスト（Noneの場合はDEFAULT_TARGET_COLUMNSを使用）
        use_regex: True の場合は正規表現検索、False の場合は部分一致検索
        keyword_match_mode: "AND" または "OR" （複数キーワードの結合方法）

    Returns:
        検索結果のレコードリスト
    """
    client = bigquery.Client(project=project_id)

    if target_columns is None:
        target_columns = DEFAULT_TARGET_COLUMNS

    if not keywords:
        raise ValueError("少なくとも1つのキーワードを指定してください")

    if not target_columns:
        raise ValueError("少なくとも1つの検索対象カラムを指定してください")

    full_table = f"`{project_id}.{dataset_id}.{table_id}`"

    # 安全性のため、keyword を SQL エスケープする
    safe_keywords = [kw.replace("'", "\\'") for kw in keywords]

    # 各キーワードの検索条件を生成
    keyword_conditions = []
    for safe_keyword in safe_keywords:
        # 各カラムに対する検索条件（OR結合）
        column_conditions = []
        for col in target_columns:
            if use_regex:
                # 正規表現検索
                column_conditions.append(f"REGEXP_CONTAINS({col}, r'{safe_keyword}')")
            else:
                # LIKE検索（部分一致）
                column_conditions.append(f"{col} LIKE '%{safe_keyword}%'")

        # カラム条件をORで結合（いずれかのカラムにマッチすればOK）
        keyword_condition = "(" + " OR ".join(column_conditions) + ")"
        keyword_conditions.append(keyword_condition)

    # キーワード条件をANDまたはORで結合
    keyword_match_operator = " AND " if keyword_match_mode.upper() == "AND" else " OR "
    where_clause = keyword_match_operator.join(keyword_conditions)

    query = f"""
    SELECT *
    FROM {full_table}
    WHERE {where_clause}
    """

    # 実行
    query_job = client.query(query)
    result = query_job.result()

    # 結果を辞書形式で取得
    rows = [dict(row) for row in result]
    return rows


def search_keywords_with_column_mapping(
    project_id: str,
    dataset_id: str,
    table_id: str,
    keyword_column_mappings: list[dict],
    keyword_match_mode: str = "OR",
    # Ver.2で追加: フィルタリング条件
    claim_date_from: str | None = None,
    claim_date_to: str | None = None,
    stage: str | None = None,
) -> list[dict]:
    """
    キーワードごとに異なるカラムを指定して検索し、
    さらに出願年と特許ステータスでフィルタリングする（Ver.2）。

    Args:
        project_id: GCPプロジェクトID
        dataset_id: BigQueryデータセットID
        table_id: BigQueryテーブルID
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
    client = bigquery.Client(project=project_id)

    if not keyword_column_mappings:
        raise ValueError(
            "少なくとも1つのキーワード・カラムマッピングを指定してください"
        )

    full_table = f"`{project_id}.{dataset_id}.{table_id}`"

    # 各キーワードの検索条件を生成
    keyword_conditions = []
    for mapping in keyword_column_mappings:
        keyword = mapping.get("keyword")
        target_columns = mapping.get("target_columns", DEFAULT_TARGET_COLUMNS)
        use_regex = mapping.get("use_regex", False)

        if not keyword:
            continue

        # 安全性のため、keyword を SQL エスケープする
        safe_keyword = keyword.replace("'", "\\'")

        # このキーワードに対する各カラムの検索条件（OR結合）
        column_conditions = []
        for col in target_columns:
            if use_regex:
                # 正規表現検索
                column_conditions.append(f"REGEXP_CONTAINS({col}, r'{safe_keyword}')")
            else:
                # LIKE検索（部分一致）
                column_conditions.append(f"{col} LIKE '%{safe_keyword}%'")

        # カラム条件をORで結合（いずれかのカラムにマッチすればOK）
        keyword_condition = "(" + " OR ".join(column_conditions) + ")"
        keyword_conditions.append(keyword_condition)

    if not keyword_conditions:
        raise ValueError("有効なキーワードが見つかりませんでした")

    # キーワード条件をANDまたはORで結合
    keyword_match_operator = " AND " if keyword_match_mode.upper() == "AND" else " OR "
    where_clause = keyword_match_operator.join(keyword_conditions)

    # フィルタリング条件を追加（Ver.2）
    filtering_conditions = []

    # 出願年フィルタ（PARSE_DATE関数で日付フォーマットを変換して比較）
    # claim_date: YYYY/MM/DD形式、claim_date_from/to: YYYY-MM-DD形式
    # 注: claim_dateがNULLや不正な形式の場合を考慮し、SAFE.PARSE_DATEを使用
    if claim_date_from and claim_date_to:
        # 両方指定された場合は範囲検索
        # NULLチェックを追加し、SAFE.PARSE_DATEでエラーを安全に処理
        filtering_conditions.append(
            f"claim_date IS NOT NULL AND "
            f"SAFE.PARSE_DATE('%Y/%m/%d', claim_date) IS NOT NULL AND "
            f"SAFE.PARSE_DATE('%Y/%m/%d', claim_date) BETWEEN "
            f"PARSE_DATE('%Y-%m-%d', '{claim_date_from}') AND PARSE_DATE('%Y-%m-%d', '{claim_date_to}')"
        )
    elif claim_date_from:
        # Fromのみ指定された場合
        filtering_conditions.append(
            f"claim_date IS NOT NULL AND "
            f"SAFE.PARSE_DATE('%Y/%m/%d', claim_date) IS NOT NULL AND "
            f"SAFE.PARSE_DATE('%Y/%m/%d', claim_date) >= PARSE_DATE('%Y-%m-%d', '{claim_date_from}')"
        )
    elif claim_date_to:
        # Toのみ指定された場合
        filtering_conditions.append(
            f"claim_date IS NOT NULL AND "
            f"SAFE.PARSE_DATE('%Y/%m/%d', claim_date) IS NOT NULL AND "
            f"SAFE.PARSE_DATE('%Y/%m/%d', claim_date) <= PARSE_DATE('%Y-%m-%d', '{claim_date_to}')"
        )

    # 特許ステータスフィルタ（LIKE検索で部分一致）
    if stage:
        safe_stage = stage.replace("'", "\\'")
        # LIKE検索を使用（「有効（特許権存続中）」のようなバリエーションに対応）
        filtering_conditions.append(f"stage LIKE '%{safe_stage}%'")

    # WHERE句を統合
    if filtering_conditions:
        where_clause = f"({where_clause}) AND ({' AND '.join(filtering_conditions)})"

    query = f"""
    SELECT *
    FROM {full_table}
    WHERE {where_clause}
    """

    # デバッグ用: クエリをログ出力
    print("=" * 80)
    print("Generated BigQuery SQL (search_keywords_with_column_mapping):")
    print(query)
    print("=" * 80)

    # 実行
    query_job = client.query(query)
    result = query_job.result()

    # 結果を辞書形式で取得
    rows = [dict(row) for row in result]
    return rows


# --- 使用例: メインスクリプト ---
if __name__ == "__main__":
    # 例1: 複数キーワードをAND検索（すべてのキーワードを含むレコード）
    print("=== 例1: AND検索 ===")
    keyword_list = ["ポリマー", "耐熱性"]
    results = search_keywords_in_table(
        project_id=PROJECT_ID,
        dataset_id=DATASET,
        table_id=TABLE,
        keywords=keyword_list,
        keyword_match_mode="AND",
    )
    print(f"検索結果: {len(results)}件")
    for rec in results[:3]:  # 最初の3件を表示
        print(rec)

    print("\n=== 例2: OR検索 ===")
    # 例2: 複数キーワードをOR検索（いずれかのキーワードを含むレコード）
    keyword_list = ["ポリマー", "樹脂"]
    results = search_keywords_in_table(
        project_id=PROJECT_ID,
        dataset_id=DATASET,
        table_id=TABLE,
        keywords=keyword_list,
        keyword_match_mode="OR",
    )
    print(f"検索結果: {len(results)}件")
    for rec in results[:3]:
        print(rec)

    print("\n=== 例3: 特定カラムのみを検索 ===")
    # 例3: 特定のカラムのみを検索
    keyword_list = ["電池"]
    target_columns = ["title", "usage_text"]  # タイトルと使用用途のみ
    results = search_keywords_in_table(
        project_id=PROJECT_ID,
        dataset_id=DATASET,
        table_id=TABLE,
        keywords=keyword_list,
        target_columns=target_columns,
    )
    print(f"検索結果: {len(results)}件")
    for rec in results[:3]:
        print(rec)

    print("\n=== 例4: 正規表現検索 ===")
    # 例4: 正規表現検索
    keyword_list = [r"ポリ(エチレン|プロピレン)"]
    results = search_keywords_in_table(
        project_id=PROJECT_ID,
        dataset_id=DATASET,
        table_id=TABLE,
        keywords=keyword_list,
        use_regex=True,
    )
    print(f"検索結果: {len(results)}件")
    for rec in results[:3]:
        print(rec)

    print("\n=== 例5: キーワードごとに異なるカラムを指定 ===")
    # 例5: キーワードごとに異なるカラムを指定して検索
    keyword_column_mappings = [
        {"keyword": "アルコール", "target_columns": ["claim_text"]},
        {"keyword": "樹脂", "target_columns": ["material_text"]},
    ]
    results = search_keywords_with_column_mapping(
        project_id=PROJECT_ID,
        dataset_id=DATASET,
        table_id=TABLE,
        keyword_column_mappings=keyword_column_mappings,
        keyword_match_mode="AND",
    )
    print(f"検索結果: {len(results)}件")
    print("検索条件: アルコールは請求項に、樹脂は構成要素に含まれるレコード")
    for rec in results[:3]:
        print(rec)
