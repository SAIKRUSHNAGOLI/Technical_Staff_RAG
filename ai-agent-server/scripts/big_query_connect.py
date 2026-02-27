import sys

from google.api_core import exceptions
from google.cloud import bigquery

########################################################
# 定数系
########################################################
PROJECT_ID = "main-design-387806"
DATASET = "usage_analysis"
TABLE = "bi_data_ver3"


def test_bigquery_connection(
    project_id: str = PROJECT_ID, dataset_id: str = DATASET, table_id: str = TABLE
) -> dict:
    """
    BigQueryとの接続をテストする関数。

    以下の項目をテストします：
    1. BigQueryクライアントの初期化
    2. 基本的なクエリの実行（SELECT 1）
    3. 指定されたプロジェクトへのアクセス
    4. 指定されたデータセットへのアクセス
    5. 指定されたテーブルへのアクセス

    Args:
        project_id: GCPプロジェクトID
        dataset_id: BigQueryデータセットID
        table_id: BigQueryテーブルID

    Returns:
        テスト結果の辞書
        {
            "success": bool,
            "message": str,
            "details": {
                "client_initialized": bool,
                "basic_query_executed": bool,
                "project_accessible": bool,
                "dataset_accessible": bool,
                "table_accessible": bool,
                "table_row_count": int | None
            },
            "error": str | None
        }
    """
    result = {
        "success": False,
        "message": "",
        "details": {
            "client_initialized": False,
            "basic_query_executed": False,
            "project_accessible": False,
            "dataset_accessible": False,
            "table_accessible": False,
            "table_row_count": None,
        },
        "error": None,
    }

    try:
        # 1. BigQueryクライアントの初期化
        print(f"[1/5] BigQueryクライアントを初期化中... (Project: {project_id})")
        client = bigquery.Client(project=project_id)
        result["details"]["client_initialized"] = True
        print("✓ クライアントの初期化に成功しました")

        # 2. 基本的なクエリの実行
        print("\n[2/5] 基本クエリ（SELECT 1）を実行中...")
        query = "SELECT 1 as test"
        query_job = client.query(query)
        query_result = query_job.result()
        rows = list(query_result)
        if len(rows) > 0 and rows[0]["test"] == 1:
            result["details"]["basic_query_executed"] = True
            print("✓ 基本クエリの実行に成功しました")
        else:
            raise Exception("基本クエリの結果が期待値と異なります")

        # 3. プロジェクトへのアクセス
        print(f"\n[3/5] プロジェクト '{project_id}' へのアクセスを確認中...")
        datasets = list(client.list_datasets())
        result["details"]["project_accessible"] = True
        print(
            f"✓ プロジェクトへのアクセスに成功しました（データセット数: {len(datasets)}）"
        )

        # 4. データセットへのアクセス
        print(f"\n[4/5] データセット '{dataset_id}' へのアクセスを確認中...")
        dataset_ref = client.dataset(dataset_id)
        dataset = client.get_dataset(dataset_ref)
        result["details"]["dataset_accessible"] = True
        print(f"✓ データセット '{dataset.dataset_id}' へのアクセスに成功しました")

        # 5. テーブルへのアクセス
        print(f"\n[5/5] テーブル '{table_id}' へのアクセスを確認中...")
        table_ref = dataset.table(table_id)
        table = client.get_table(table_ref)
        result["details"]["table_accessible"] = True

        # テーブルの行数を取得
        row_count_query = f"""
        SELECT COUNT(*) as count
        FROM `{project_id}.{dataset_id}.{table_id}`
        """
        row_count_job = client.query(row_count_query)
        row_count_result = row_count_job.result()
        row_count = list(row_count_result)[0]["count"]
        result["details"]["table_row_count"] = row_count

        print(f"✓ テーブル '{table.table_id}' へのアクセスに成功しました")
        print(f"  - スキーマ: {len(table.schema)} カラム")
        print(f"  - データ行数: {row_count:,} 行")

        # 全て成功
        result["success"] = True
        result["message"] = "BigQueryへの接続テストが全て成功しました"

        print("\n" + "=" * 50)
        print("✓ 全ての接続テストに成功しました！")
        print("=" * 50)

    except exceptions.NotFound as e:
        result["error"] = f"リソースが見つかりません: {str(e)}"
        result["message"] = "接続テスト失敗: リソースが見つかりません"
        print(f"\n✗ エラー: {result['error']}")

    except exceptions.Forbidden as e:
        result["error"] = f"アクセス権限がありません: {str(e)}"
        result["message"] = "接続テスト失敗: アクセス権限がありません"
        print(f"\n✗ エラー: {result['error']}")

    except exceptions.GoogleAPICallError as e:
        result["error"] = f"Google API エラー: {str(e)}"
        result["message"] = "接続テスト失敗: APIエラー"
        print(f"\n✗ エラー: {result['error']}")

    except Exception as e:
        result["error"] = f"予期しないエラー: {str(e)}"
        result["message"] = "接続テスト失敗: 予期しないエラー"
        print(f"\n✗ エラー: {result['error']}")

    return result


def print_connection_result(result: dict) -> None:
    """
    接続テスト結果を見やすく表示する関数。

    Args:
        result: test_bigquery_connection() の返り値
    """
    print("\n" + "=" * 50)
    print("BigQuery 接続テスト結果")
    print("=" * 50)
    print(f"ステータス: {'✓ 成功' if result['success'] else '✗ 失敗'}")
    print(f"メッセージ: {result['message']}")

    if result["error"]:
        print(f"\nエラー詳細:\n  {result['error']}")

    print("\n詳細:")
    details = result["details"]
    print(f"  1. クライアント初期化: {'✓' if details['client_initialized'] else '✗'}")
    print(f"  2. 基本クエリ実行: {'✓' if details['basic_query_executed'] else '✗'}")
    print(f"  3. プロジェクトアクセス: {'✓' if details['project_accessible'] else '✗'}")
    print(f"  4. データセットアクセス: {'✓' if details['dataset_accessible'] else '✗'}")
    print(f"  5. テーブルアクセス: {'✓' if details['table_accessible'] else '✗'}")

    if details["table_row_count"] is not None:
        print("\nテーブル情報:")
        print(f"  データ行数: {details['table_row_count']:,} 行")

    print("=" * 50)


if __name__ == "__main__":
    """
    スクリプトを直接実行した場合の動作。
    デフォルト設定でBigQuery接続をテストします。
    """
    print("=" * 50)
    print("BigQuery 接続テスト開始")
    print("=" * 50)
    print(f"プロジェクトID: {PROJECT_ID}")
    print(f"データセットID: {DATASET}")
    print(f"テーブルID: {TABLE}")
    print("=" * 50 + "\n")

    # 接続テスト実行
    result = test_bigquery_connection()

    # 結果の表示
    print_connection_result(result)

    # 終了コード設定（テスト失敗時は1、成功時は0）
    sys.exit(0 if result["success"] else 1)
