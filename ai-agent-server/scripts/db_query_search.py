# coding: utf-8
import os
import subprocess
import psycopg2
from psycopg2.extras import RealDictCursor
from typing import List, Dict, Any, Optional

# 設定を読み込む
try:
    from core.config import settings
except ImportError:
    # モジュールとして実行されない場合のフォールバック
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from core.config import settings

########################################################
# 定数系
########################################################

# 環境変数からPostgreSQL接続情報を取得（Local環境用）
DB_HOST = settings.DB_HOST or os.getenv("DB_HOST", "localhost")
DB_PORT = settings.DB_PORT or os.getenv("DB_PORT", "8757")
DB_NAME = settings.DB_NAME or os.getenv("DB_NAME", "patent-word-search-db")
DB_USER = settings.DB_USER or os.getenv("DB_USER", "postgres")
DB_PASSWORD = settings.DB_PASSWORD or os.getenv("DB_PASSWORD", "")
DB_TABLE = os.getenv("DB_TABLE", "bi_data_ver3")

# Azure Database for PostgreSQL接続情報（本番環境用）
AZURE_PG_HOST = settings.AZURE_PG_HOST or os.getenv("AZURE_PG_HOST")
AZURE_PG_PORT = settings.AZURE_PG_PORT or os.getenv("AZURE_PG_PORT", "5432")
AZURE_PG_DATABASE = settings.AZURE_PG_DATABASE or os.getenv("AZURE_PG_DATABASE", "patent-word-search-db")
AZURE_PG_USER = settings.AZURE_PG_USER or os.getenv("AZURE_PG_USER")

# 環境設定
APP_ENV = settings.APP_ENV or os.getenv("APP_ENV", "development")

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


def get_azure_ad_token() -> str:
    """
    Azure AD認証トークンを取得する関数。

    環境に応じて認証方法を切り替えます：
    - 開発環境（APP_ENV=development）: DefaultAzureCredential（個人アカウント）またはAzure CLI
    - 本番環境（APP_ENV=production）: ClientSecretCredential（Service Principal）

    Returns:
        str: Azure AD認証トークン

    Raises:
        RuntimeError: トークンの取得に失敗した場合
    """
    # 本番環境ではService Principalを使用
    if APP_ENV.lower() == "production":
        try:
            from azure.identity import ClientSecretCredential

            # Service Principal認証情報を取得
            tenant_id = settings.AZURE_TENANT_ID or os.getenv("AZURE_TENANT_ID")
            client_id = settings.AZURE_CLIENT_ID or os.getenv("AZURE_CLIENT_ID")
            client_secret = settings.AZURE_CLIENT_SECRET or os.getenv("AZURE_CLIENT_SECRET")

            if not all([tenant_id, client_id, client_secret]):
                raise RuntimeError(
                    "本番環境ではService Principal認証情報が必要です。\n"
                    "以下の環境変数を設定してください:\n"
                    "  - AZURE_TENANT_ID\n"
                    "  - AZURE_CLIENT_ID\n"
                    "  - AZURE_CLIENT_SECRET"
                )

            credential = ClientSecretCredential(
                tenant_id=tenant_id,
                client_id=client_id,
                client_secret=client_secret
            )
            token = credential.get_token("https://ossrdbms-aad.database.windows.net/.default")
            return token.token
        except ImportError:
            raise RuntimeError(
                "azure-identity パッケージがインストールされていません。\n"
                "以下のコマンドでインストールしてください:\n"
                "  uv add azure-identity"
            )
        except Exception as e:
            raise RuntimeError(f"Azure AD認証トークンの取得に失敗しました: {str(e)}")

    # 開発環境ではDefaultAzureCredentialまたはAzure CLIを使用
    # 方法1: azure-identityライブラリを使用（推奨）
    try:
        from azure.identity import DefaultAzureCredential
        credential = DefaultAzureCredential()
        token = credential.get_token("https://ossrdbms-aad.database.windows.net/.default")
        return token.token
    except ImportError:
        pass  # 次の方法を試す
    except Exception as e:
        pass  # 次の方法を試す

    # 方法2: Azure CLIを使用（フォールバック）
    try:
        result = subprocess.run(
            [
                "az",
                "account",
                "get-access-token",
                "--resource",
                "https://ossrdbms-aad.database.windows.net",
                "--query",
                "accessToken",
                "--output",
                "tsv",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        token = result.stdout.strip()
        if token:
            return token
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass  # 次の方法を試す

    raise RuntimeError(
        "Azure AD認証トークンの取得に失敗しました。\n"
        "以下のいずれかの方法で認証を設定してください：\n"
        "1. Azure CLIでログイン: az login\n"
        "2. azure-identityが使用できる環境を設定\n"
        "3. Service Principal認証情報を設定（本番環境）"
    )


def get_db_connection():
    """
    PostgreSQL データベース接続を取得する（Local/Azure自動切り替え）

    環境に応じて接続先を切り替えます：
    - 開発環境（APP_ENV=development）: 常にLocal PostgreSQLに接続
    - 本番環境（APP_ENV=production）: AZURE_PG_HOSTが設定されている場合はAzure Database for PostgreSQLに接続

    Returns:
        psycopg2.connection: PostgreSQL接続オブジェクト

    Raises:
        Exception: データベース接続エラー
    """
    try:
        # 開発環境の場合は常にLocal PostgreSQLに接続
        if APP_ENV.lower() == "development":
            conn = psycopg2.connect(
                host=DB_HOST,
                port=DB_PORT,
                database=DB_NAME,
                user=DB_USER,
                password=DB_PASSWORD,
            )
            print(f"✓ Local PostgreSQL に接続しました（開発環境）: {DB_HOST}:{DB_PORT}")
            return conn

        # 本番環境の場合、AZURE_PG_HOSTが設定されている場合はAzure Database for PostgreSQLに接続
        if APP_ENV.lower() == "production" and AZURE_PG_HOST:
            # Azure AD認証トークンを取得
            token = get_azure_ad_token()

            conn = psycopg2.connect(
                host=AZURE_PG_HOST,
                port=AZURE_PG_PORT,
                database=AZURE_PG_DATABASE,
                user=AZURE_PG_USER,
                password=token,
                sslmode="require",  # Azure Database for PostgreSQL は SSL 必須
            )
            print(
                f"✓ Azure Database for PostgreSQL に接続しました（本番環境）: {AZURE_PG_HOST}"
            )
            return conn

        # 本番環境でAZURE_PG_HOSTが設定されていない場合、またはその他の環境の場合はLocal PostgreSQLに接続
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            database=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD,
        )
        print(f"✓ Local PostgreSQL に接続しました: {DB_HOST}:{DB_PORT}")
        return conn

    except psycopg2.Error as e:
        raise Exception(f"データベース接続エラー: {e}")


def search_keywords_in_table_from_db(
    keywords: List[str],
    target_columns: Optional[List[str]] = None,
    use_regex: bool = False,
    keyword_match_mode: str = "OR",
) -> List[Dict]:
    """
    指定テーブル中の複数カラムから複数キーワードを検索する（PostgreSQL版）。

    Args:
        keywords: 検索キーワードのリスト
        target_columns: 検索対象カラムのリスト（Noneの場合はDEFAULT_TARGET_COLUMNSを使用）
        use_regex: True の場合は正規表現検索、False の場合は部分一致検索
        keyword_match_mode: "AND" または "OR" （複数キーワードの結合方法）

    Returns:
        検索結果のレコードリスト
    """
    if target_columns is None:
        target_columns = DEFAULT_TARGET_COLUMNS

    if not keywords:
        raise ValueError("少なくとも1つのキーワードを指定してください")

    if not target_columns:
        raise ValueError("少なくとも1つの検索対象カラムを指定してください")

    # 安全性のため、keyword を SQL エスケープする
    safe_keywords = [kw.replace("'", "''") for kw in keywords]

    # 各キーワードの検索条件を生成
    keyword_conditions = []
    for safe_keyword in safe_keywords:
        # 各カラムに対する検索条件（OR結合）
        column_conditions = []
        for col in target_columns:
            if use_regex:
                # 正規表現検索（PostgreSQL: ~ 演算子）
                column_conditions.append(f"{col} ~ '{safe_keyword}'")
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
    FROM {DB_TABLE}
    WHERE {where_clause}
    """

    # データベース接続
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)

    try:
        # 実行
        cursor.execute(query)
        rows = cursor.fetchall()

        # 結果を辞書形式で取得
        results = [dict(row) for row in rows]
        return results
    finally:
        cursor.close()
        conn.close()


def search_keywords_with_column_mapping_from_db(
    keyword_column_mappings: List[Dict[str, Any]],
    keyword_match_mode: str = "OR",
    # Ver.2で追加: フィルタリング条件
    claim_date_from: Optional[str] = None,
    claim_date_to: Optional[str] = None,
    stage: Optional[str] = None,
) -> List[Dict]:
    """
    キーワードごとに異なるカラムを指定して検索し、
    さらに出願年と特許ステータスでフィルタリングする（Ver.2）。
    PostgreSQL版。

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
        raise ValueError(
            "少なくとも1つのキーワード・カラムマッピングを指定してください"
        )

    # 各キーワードの検索条件を生成
    keyword_conditions = []
    for mapping in keyword_column_mappings:
        keyword = mapping.get("keyword")
        target_columns = mapping.get("target_columns", DEFAULT_TARGET_COLUMNS)
        use_regex = mapping.get("use_regex", False)

        if not keyword:
            continue

        # 安全性のため、keyword を SQL エスケープする（PostgreSQLでは ' を '' にエスケープ）
        safe_keyword = keyword.replace("'", "''")

        # このキーワードに対する各カラムの検索条件（OR結合）
        column_conditions = []
        for col in target_columns:
            if use_regex:
                # 正規表現検索（PostgreSQL: ~ 演算子）
                column_conditions.append(f"{col} ~ '{safe_keyword}'")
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

    # 出願年フィルタ（TO_DATE関数で日付フォーマットを変換して比較）
    # claim_date: YYYY/MM/DD形式、claim_date_from/to: YYYY-MM-DD形式
    # 注: claim_dateがNULLや不正な形式の場合を考慮
    if claim_date_from and claim_date_to:
        # 両方指定された場合は範囲検索
        # PostgreSQLでは日付変換エラーを回避するためTRY_CASTやCASEを使うが、
        # ここではTO_DATEを使用し、不正な形式の場合は除外される
        safe_claim_date_from = claim_date_from.replace("'", "''")
        safe_claim_date_to = claim_date_to.replace("'", "''")
        filtering_conditions.append(
            f"claim_date IS NOT NULL AND "
            f"claim_date != '' AND "
            f"TO_DATE(claim_date, 'YYYY/MM/DD') BETWEEN "
            f"DATE '{safe_claim_date_from}' AND DATE '{safe_claim_date_to}'"
        )
    elif claim_date_from:
        # Fromのみ指定された場合
        safe_claim_date_from = claim_date_from.replace("'", "''")
        filtering_conditions.append(
            f"claim_date IS NOT NULL AND "
            f"claim_date != '' AND "
            f"TO_DATE(claim_date, 'YYYY/MM/DD') >= DATE '{safe_claim_date_from}'"
        )
    elif claim_date_to:
        # Toのみ指定された場合
        safe_claim_date_to = claim_date_to.replace("'", "''")
        filtering_conditions.append(
            f"claim_date IS NOT NULL AND "
            f"claim_date != '' AND "
            f"TO_DATE(claim_date, 'YYYY/MM/DD') <= DATE '{safe_claim_date_to}'"
        )

    # 特許ステータスフィルタ（LIKE検索で部分一致）
    if stage:
        safe_stage = stage.replace("'", "''")
        # LIKE検索を使用（「有効（特許権存続中）」のようなバリエーションに対応）
        filtering_conditions.append(f"stage LIKE '%{safe_stage}%'")

    # WHERE句を統合
    if filtering_conditions:
        where_clause = f"({where_clause}) AND ({' AND '.join(filtering_conditions)})"

    query = f"""
    SELECT *
    FROM {DB_TABLE}
    WHERE {where_clause}
    """

    # デバッグ用: クエリをログ出力
    print("=" * 80)
    print("Generated PostgreSQL SQL (search_keywords_with_column_mapping_from_db):")
    print(query)
    print("=" * 80)

    # データベース接続
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)

    try:
        # 実行
        cursor.execute(query)
        rows = cursor.fetchall()

        # 結果を辞書形式で取得
        results = [dict(row) for row in rows]
        return results
    finally:
        cursor.close()
        conn.close()


# --- 使用例: メインスクリプト ---
if __name__ == "__main__":
    # 例1: 複数キーワードをAND検索（すべてのキーワードを含むレコード）
    print("=== 例1: AND検索 ===")
    keyword_list = ["ポリマー", "耐熱性"]
    results = search_keywords_in_table_from_db(
        keywords=keyword_list,
        keyword_match_mode="AND",
    )
    print(f"検索結果: {len(results)}件")
    for rec in results[:3]:  # 最初の3件を表示
        print(rec)

    print("\n=== 例2: OR検索 ===")
    # 例2: 複数キーワードをOR検索（いずれかのキーワードを含むレコード）
    keyword_list = ["ポリマー", "樹脂"]
    results = search_keywords_in_table_from_db(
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
    results = search_keywords_in_table_from_db(
        keywords=keyword_list,
        target_columns=target_columns,
    )
    print(f"検索結果: {len(results)}件")
    for rec in results[:3]:
        print(rec)

    print("\n=== 例4: 正規表現検索 ===")
    # 例4: 正規表現検索
    keyword_list = [r"ポリ(エチレン|プロピレン)"]
    results = search_keywords_in_table_from_db(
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
    results = search_keywords_with_column_mapping_from_db(
        keyword_column_mappings=keyword_column_mappings,
        keyword_match_mode="AND",
    )
    print(f"検索結果: {len(results)}件")
    print("検索条件: アルコールは請求項に、樹脂は構成要素に含まれるレコード")
    for rec in results[:3]:
        print(rec)

    print("\n=== 例6: フィルタリング条件付き検索（Ver.2） ===")
    # 例6: 出願年と特許ステータスでフィルタリング
    keyword_column_mappings = [
        {"keyword": "アルコール", "target_columns": ["claim_text"]},
    ]
    results = search_keywords_with_column_mapping_from_db(
        keyword_column_mappings=keyword_column_mappings,
        keyword_match_mode="AND",
        claim_date_from="2020-01-01",
        claim_date_to="2023-12-31",
        stage="有効",
    )
    print(f"検索結果: {len(results)}件")
    print("検索条件: 2020-2023年、有効な特許")
    for rec in results[:3]:
        print(rec)
