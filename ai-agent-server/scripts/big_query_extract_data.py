"""
BigQueryから全データを取得してCSVファイルに保存するスクリプト
"""

import csv
import os
import sys
from datetime import datetime
from pathlib import Path

from google.api_core import exceptions
from google.cloud import bigquery

########################################################
# 定数系
########################################################
PROJECT_ID = "main-design-387806"
DATASET = "usage_analysis"
TABLE = "bi_data_ver3"

# 出力ディレクトリ
OUTPUT_DIR = Path(__file__).parent.parent / "data" / "bigquery_exports"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def extract_all_data_to_csv(
    project_id: str = PROJECT_ID,
    dataset_id: str = DATASET,
    table_id: str = TABLE,
    output_dir: Path = OUTPUT_DIR,
    batch_size: int = 10000,
) -> str:
    """
    BigQueryから全データを取得してCSVファイルに保存する関数。

    Args:
        project_id: GCPプロジェクトID
        dataset_id: BigQueryデータセットID
        table_id: BigQueryテーブルID
        output_dir: CSVファイルの出力ディレクトリ
        batch_size: バッチ処理のサイズ（メモリ効率のため）

    Returns:
        保存されたCSVファイルのパス
    """
    print("=" * 80)
    print("BigQuery データ抽出開始")
    print("=" * 80)
    print(f"プロジェクトID: {project_id}")
    print(f"データセットID: {dataset_id}")
    print(f"テーブルID: {table_id}")
    print(f"出力ディレクトリ: {output_dir}")
    print("=" * 80 + "\n")

    try:
        # 1. BigQueryクライアントの初期化
        print("[1/5] BigQueryクライアントを初期化中...")
        client = bigquery.Client(project=project_id)
        print("✓ クライアントの初期化に成功しました\n")

        # 2. テーブル情報の取得
        print("[2/5] テーブル情報を取得中...")
        dataset_ref = client.dataset(dataset_id)
        table_ref = dataset_ref.table(table_id)
        table = client.get_table(table_ref)
        print(f"✓ テーブル '{table.table_id}' へのアクセスに成功しました")
        print(f"  - スキーマ: {len(table.schema)} カラム")

        # 行数を取得
        row_count_query = f"""
        SELECT COUNT(*) as count
        FROM `{project_id}.{dataset_id}.{table_id}`
        """
        row_count_job = client.query(row_count_query)
        row_count_result = row_count_job.result()
        total_rows = list(row_count_result)[0]["count"]
        print(f"  - データ行数: {total_rows:,} 行\n")

        # 3. CSVファイル名の生成（タイムスタンプ付き）
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        csv_filename = f"{table_id}_{timestamp}.csv"
        csv_path = output_dir / csv_filename

        # 4. 全データを取得してCSVに書き込み
        print(f"[3/5] データを取得してCSVに書き込み中...")
        print(f"  出力ファイル: {csv_path}")

        # カラム名を取得
        column_names = [field.name for field in table.schema]

        # 全データを取得するクエリ
        query = f"""
        SELECT *
        FROM `{project_id}.{dataset_id}.{table_id}`
        ORDER BY 1
        """

        query_job = client.query(query)
        result = query_job.result()

        # CSVファイルに書き込み
        rows_written = 0
        with open(csv_path, "w", newline="", encoding="utf-8") as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=column_names)
            writer.writeheader()

            # バッチ処理で書き込み（メモリ効率のため）
            batch = []
            for row in result:
                batch.append(dict(row))
                rows_written += 1

                if len(batch) >= batch_size:
                    writer.writerows(batch)
                    print(f"  進行状況: {rows_written:,} / {total_rows:,} 行書き込み完了", end="\r")
                    batch = []

            # 残りのデータを書き込み
            if batch:
                writer.writerows(batch)

        print(f"\n✓ データの書き込みが完了しました: {rows_written:,} 行\n")

        # 5. ファイルサイズの確認
        print("[4/5] ファイル情報を確認中...")
        file_size = csv_path.stat().st_size
        file_size_mb = file_size / (1024 * 1024)
        print(f"✓ CSVファイルが正常に作成されました")
        print(f"  - ファイルパス: {csv_path}")
        print(f"  - ファイルサイズ: {file_size_mb:.2f} MB")
        print(f"  - 行数: {rows_written:,} 行")
        print(f"  - カラム数: {len(column_names)} カラム\n")

        print("=" * 80)
        print("✓ データ抽出が正常に完了しました！")
        print("=" * 80)

        return str(csv_path)

    except exceptions.NotFound as e:
        error_msg = f"リソースが見つかりません: {str(e)}"
        print(f"\n✗ エラー: {error_msg}")
        sys.exit(1)

    except exceptions.Forbidden as e:
        error_msg = f"アクセス権限がありません: {str(e)}"
        print(f"\n✗ エラー: {error_msg}")
        sys.exit(1)

    except exceptions.GoogleAPICallError as e:
        error_msg = f"Google API エラー: {str(e)}"
        print(f"\n✗ エラー: {error_msg}")
        sys.exit(1)

    except Exception as e:
        error_msg = f"予期しないエラー: {str(e)}"
        print(f"\n✗ エラー: {error_msg}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    """
    スクリプトを直接実行した場合の動作。
    デフォルト設定でBigQueryから全データを取得してCSVに保存します。
    """
    csv_path = extract_all_data_to_csv()
    print(f"\n保存先: {csv_path}")
    sys.exit(0)

