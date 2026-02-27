"""
特許ワード検索用DBのセットアップスクリプト

このスクリプトは以下を実行します：
1. PostgreSQLデータベースにテーブルを作成
2. CSVファイルからデータを読み込んでPostgreSQLに投入
"""

import csv
import os
import sys
from pathlib import Path
from typing import Optional

import psycopg2
from psycopg2 import sql
from psycopg2.extras import execute_batch

########################################################
# 定数系
########################################################

# データベース接続設定（docker-compose.ymlのpatent-word-search-db設定に合わせる）
DB_CONFIG = {
    "host": os.getenv("PATENT_WORD_SEARCH_DB_HOST", "localhost"),
    "port": os.getenv("PATENT_WORD_SEARCH_DB_PORT", "8757"),
    "database": os.getenv("PATENT_WORD_SEARCH_DB_NAME", "patent-word-search-db"),
    "user": os.getenv("PATENT_WORD_SEARCH_DB_USER", "postgres"),
    "password": os.getenv("PATENT_WORD_SEARCH_DB_PASSWORD", "postgres"),
}

# CSVファイルのパス
CSV_FILE_PATH = (
    Path(__file__).parent.parent
    / "data"
    / "bigquery_exports"
    / "bi_data_ver3_20251110_123623.csv"
)

# テーブル名
TABLE_NAME = "bi_data_ver3"

# バッチサイズ（一度に投入する行数）
BATCH_SIZE = 10000


def create_table(conn) -> None:
    """
    PostgreSQLにテーブルを作成する関数。

    Args:
        conn: PostgreSQL接続オブジェクト
    """
    print("=" * 80)
    print("テーブル作成開始")
    print("=" * 80)

    # テーブルが既に存在する場合は削除
    drop_table_sql = sql.SQL("DROP TABLE IF EXISTS {} CASCADE").format(
        sql.Identifier(TABLE_NAME)
    )

    # テーブル作成SQL
    create_table_sql = sql.SQL(
        """
        CREATE TABLE {} (
            custom_id TEXT,
            material_text TEXT,
            example_name TEXT,
            property_value TEXT,
            property_unit TEXT,
            gpatent_id TEXT,
            patent_id TEXT,
            publication_number TEXT,
            patent_url TEXT,
            claim_date TEXT,
            title TEXT,
            claim_person TEXT,
            fi TEXT,
            stage TEXT,
            claim_text TEXT,
            property_name TEXT,
            usage_text TEXT
        )
        """
    ).format(sql.Identifier(TABLE_NAME))

    # インデックス作成SQL（検索性能向上のため）
    # インデックス名はハイフンをアンダースコアに置換
    table_name_safe = TABLE_NAME.replace("-", "_")
    create_indexes_sql = [
        sql.SQL("CREATE INDEX IF NOT EXISTS {} ON {} (material_text)").format(
            sql.Identifier(f"idx_{table_name_safe}_material_text"), sql.Identifier(TABLE_NAME)
        ),
        sql.SQL("CREATE INDEX IF NOT EXISTS {} ON {} (example_name)").format(
            sql.Identifier(f"idx_{table_name_safe}_example_name"), sql.Identifier(TABLE_NAME)
        ),
        sql.SQL("CREATE INDEX IF NOT EXISTS {} ON {} (title)").format(
            sql.Identifier(f"idx_{table_name_safe}_title"), sql.Identifier(TABLE_NAME)
        ),
        sql.SQL("CREATE INDEX IF NOT EXISTS {} ON {} (claim_text)").format(
            sql.Identifier(f"idx_{table_name_safe}_claim_text"), sql.Identifier(TABLE_NAME)
        ),
        sql.SQL("CREATE INDEX IF NOT EXISTS {} ON {} (usage_text)").format(
            sql.Identifier(f"idx_{table_name_safe}_usage_text"), sql.Identifier(TABLE_NAME)
        ),
        sql.SQL("CREATE INDEX IF NOT EXISTS {} ON {} (stage)").format(
            sql.Identifier(f"idx_{table_name_safe}_stage"), sql.Identifier(TABLE_NAME)
        ),
        sql.SQL("CREATE INDEX IF NOT EXISTS {} ON {} (claim_date)").format(
            sql.Identifier(f"idx_{table_name_safe}_claim_date"), sql.Identifier(TABLE_NAME)
        ),
    ]

    try:
        with conn.cursor() as cur:
            # 既存テーブルの削除
            print(f"[1/3] 既存テーブル '{TABLE_NAME}' を削除中...")
            cur.execute(drop_table_sql)
            print(f"✓ 既存テーブルの削除が完了しました\n")

            # テーブル作成
            print(f"[2/3] テーブル '{TABLE_NAME}' を作成中...")
            cur.execute(create_table_sql)
            print(f"✓ テーブルの作成が完了しました\n")

            # インデックス作成
            print(f"[3/3] インデックスを作成中...")
            for index_sql in create_indexes_sql:
                cur.execute(index_sql)
            print(f"✓ インデックスの作成が完了しました\n")

            conn.commit()
            print("=" * 80)
            print("✓ テーブル作成が正常に完了しました！")
            print("=" * 80 + "\n")

    except Exception as e:
        conn.rollback()
        raise Exception(f"テーブル作成エラー: {str(e)}")


def load_csv_to_db(conn, csv_path: Path, batch_size: int = BATCH_SIZE) -> None:
    """
    CSVファイルからデータを読み込んでPostgreSQLに投入する関数。

    Args:
        conn: PostgreSQL接続オブジェクト
        csv_path: CSVファイルのパス
        batch_size: バッチサイズ
    """
    print("=" * 80)
    print("データ投入開始")
    print("=" * 80)
    print(f"CSVファイル: {csv_path}")
    print(f"バッチサイズ: {batch_size:,} 行")
    print("=" * 80 + "\n")

    if not csv_path.exists():
        raise FileNotFoundError(f"CSVファイルが見つかりません: {csv_path}")

    # CSVファイルの行数を取得（進捗表示用）
    print("[1/4] CSVファイルの行数を確認中...")
    with open(csv_path, "r", encoding="utf-8") as f:
        total_rows = sum(1 for _ in f) - 1  # ヘッダー行を除く
    print(f"✓ 総行数: {total_rows:,} 行\n")

    # カラム名を取得
    print("[2/4] CSVファイルのカラム名を取得中...")
    with open(csv_path, "r", encoding="utf-8") as f:
        reader = csv.reader(f)
        column_names = next(reader)  # ヘッダー行を読み込み
    print(f"✓ カラム数: {len(column_names)} カラム")
    print(f"  カラム名: {', '.join(column_names)}\n")

    # INSERT文の準備
    columns = [sql.Identifier(col) for col in column_names]
    insert_sql = sql.SQL("INSERT INTO {} ({}) VALUES ({})").format(
        sql.Identifier(TABLE_NAME),
        sql.SQL(", ").join(columns),
        sql.SQL(", ").join([sql.Placeholder()] * len(column_names)),
    )

    # データ投入（バッチ投入方式を使用）
    print("[3/4] データを投入中...")
    rows_inserted = 0
    error_count = 0

    try:
        with conn.cursor() as cur:
            # バッチ投入方式を使用（エラーハンドリングが堅牢）
            with open(csv_path, "r", encoding="utf-8", errors="replace") as f:
                reader = csv.DictReader(f)
                batch = []

                for row_num, row in enumerate(reader, start=1):
                    try:
                        values = [row.get(col, None) for col in column_names]
                        batch.append(values)

                        if len(batch) >= batch_size:
                            execute_batch(cur, insert_sql, batch)
                            conn.commit()
                            rows_inserted += len(batch)
                            if row_num % (batch_size * 10) == 0:
                                print(
                                    f"  進行状況: {rows_inserted:,} / {total_rows:,} 行投入完了 "
                                    f"({rows_inserted * 100 / total_rows:.1f}%) エラー: {error_count}件",
                                    end="\r",
                                )
                            batch = []
                    except Exception as row_error:
                        error_count += 1
                        if error_count <= 10:  # 最初の10件のエラーのみ表示
                            print(f"\n  ⚠ 行 {row_num} でエラー: {str(row_error)[:100]}")
                        elif error_count == 11:
                            print(f"\n  ⚠ 以降のエラーは表示を省略します...")
                        continue

                # 残りのデータを投入
                if batch:
                    execute_batch(cur, insert_sql, batch)
                    conn.commit()
                    rows_inserted += len(batch)

            # 投入された行数を取得
            cur.execute(sql.SQL("SELECT COUNT(*) FROM {}").format(sql.Identifier(TABLE_NAME)))
            rows_inserted = cur.fetchone()[0]

        print(f"\n✓ データの投入が完了しました: {rows_inserted:,} 行 (エラー: {error_count}件)\n")

        # 投入されたデータの確認
        print("[4/4] 投入されたデータを確認中...")
        with conn.cursor() as cur:
            cur.execute(sql.SQL("SELECT COUNT(*) FROM {}").format(sql.Identifier(TABLE_NAME)))
            count = cur.fetchone()[0]
            print(f"✓ テーブル内の行数: {count:,} 行\n")

        print("=" * 80)
        print("✓ データ投入が正常に完了しました！")
        print("=" * 80 + "\n")

    except Exception as e:
        conn.rollback()
        import traceback
        print(f"\n✗ データ投入エラー: {str(e)}")
        traceback.print_exc()
        raise Exception(f"データ投入エラー: {str(e)}")


def main() -> None:
    """
    メイン関数：テーブル作成とデータ投入を実行
    """
    print("=" * 80)
    print("特許ワード検索用DBセットアップ開始")
    print("=" * 80)
    print(f"データベース: {DB_CONFIG['database']}")
    print(f"ホスト: {DB_CONFIG['host']}:{DB_CONFIG['port']}")
    print(f"ユーザー: {DB_CONFIG['user']}")
    print("=" * 80 + "\n")

    # データベース接続
    try:
        print("[接続] PostgreSQLデータベースに接続中...")
        conn = psycopg2.connect(**DB_CONFIG)
        print("✓ データベース接続に成功しました\n")
    except Exception as e:
        print(f"✗ データベース接続エラー: {str(e)}")
        print("\nヒント:")
        print("  - docker-compose.ymlのpatent-word-search-dbが起動しているか確認してください")
        print("  - 環境変数で接続設定を変更できます:")
        print("    PATENT_WORD_SEARCH_DB_HOST=localhost")
        print("    PATENT_WORD_SEARCH_DB_PORT=8757")
        sys.exit(1)

    try:
        # テーブル作成
        create_table(conn)

        # データ投入
        load_csv_to_db(conn, CSV_FILE_PATH)

        print("=" * 80)
        print("✓ 全ての処理が正常に完了しました！")
        print("=" * 80)

    except Exception as e:
        print(f"\n✗ エラー: {str(e)}")
        import traceback

        traceback.print_exc()
        sys.exit(1)

    finally:
        conn.close()
        print("\nデータベース接続を閉じました")


if __name__ == "__main__":
    main()

