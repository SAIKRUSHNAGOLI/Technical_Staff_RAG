"""
Azure Database for PostgreSQL 接続スクリプト

- local環境(development)から、本番DBに接続できるかTestするためのScript
- Azure AD (Entra ID) Token 認証を使用

【サポート対象】
- Azure Database for PostgreSQL Flexible Server
- 認証方式: Azure AD Token Authentication (Service Principal / Managed Identity / Azure CLI)

【使用方法】
1. .env ファイルに接続情報を設定
   AZURE_PG_HOST=your-server.postgres.database.azure.com
   AZURE_PG_PORT=5432
   AZURE_PG_DATABASE=your-database

2. 認証方式を選択（以下のいずれか）

   【方式A: Service Principal（推奨）】
   AZURE_TENANT_ID=your-tenant-id
   AZURE_CLIENT_ID=your-client-id
   AZURE_CLIENT_SECRET=your-client-secret
   ※ AZURE_PG_USER は不要（Client ID が自動的に使用されます）

   【方式B: Azure AD User】
   AZURE_PG_USER=your-user@domain.com
   ※ Azure CLI で事前にログインが必要: az login

3. スクリプトを実行
   uv run python scripts/azure_db_connect.py

【注意事項】
- Service Principal を使用する場合は、事前に postgres システム DB で
  pgaadauth_create_principal_with_oid() を実行して登録する必要があります
- Token 認証のみをサポート（パスワード認証は非サポート）
- エラーが発生した場合は、画面に表示されるトラブルシューティングガイドを参照してください
"""

import os
import sys
from pathlib import Path

import psycopg
from azure.identity import ClientSecretCredential, DefaultAzureCredential
from dotenv import load_dotenv

# プロジェクトルートからの相対パスで .env ファイルを読み込む
project_root = Path(__file__).parent.parent
env_path = project_root / ".env"
load_dotenv(env_path)


def get_azure_ad_token_and_credential():
    """
    Azure AD (Entra ID) のアクセストークンを取得
    DefaultAzureCredential を使用して環境に応じた認証方法を自動選択

    Returns:
        tuple: (token_string, credential_type)
        - token_string: PostgreSQL 接続用のアクセストークン文字列
        - credential_type: 使用された認証方式の種類
    """
    print("Azure AD トークンを取得中...")

    # Azure Database for PostgreSQL のリソース ID
    # https://ossrdbms-aad.database.windows.net/.default は Azure Database for PostgreSQL の固定値
    scope = "https://ossrdbms-aad.database.windows.net/.default"

    # Service Principal の環境変数をチェック
    tenant_id = os.getenv("AZURE_TENANT_ID")
    client_id = os.getenv("AZURE_CLIENT_ID")
    client_secret = os.getenv("AZURE_CLIENT_SECRET")

    # Service Principal 認証を優先
    if tenant_id and client_id and client_secret:
        print("認証方式: Service Principal (ClientSecretCredential)")
        credential = ClientSecretCredential(
            tenant_id=tenant_id,
            client_id=client_id,
            client_secret=client_secret
        )
        token = credential.get_token(scope)
        print("✓ Azure AD トークン取得成功 (Service Principal)")
        return token.token, "service_principal"
    else:
        print("認証方式: DefaultAzureCredential (Azure CLI, Managed Identity, etc.)")
        print("⚠ Service Principal 情報が見つかりません。DefaultAzureCredential を使用します。")
        credential = DefaultAzureCredential()
        token = credential.get_token(scope)
        print("✓ Azure AD トークン取得成功 (DefaultAzureCredential)")
        return token.token, "default"


def test_azure_db_connection() -> None:
    """
    Azure Database for PostgreSQL への接続をテスト
    Azure AD Token 認証を使用
    """
    # 環境変数から接続情報を取得
    host = os.getenv("AZURE_PG_HOST")
    port = os.getenv("AZURE_PG_PORT", "5432")
    database = os.getenv("AZURE_PG_DATABASE")
    user = os.getenv("AZURE_PG_USER")  # Azure AD User の場合のみ使用

    # Service Principal の環境変数をチェック
    client_id = os.getenv("AZURE_CLIENT_ID")

    # 必須パラメータのチェック
    if not all([host, database]):
        print("❌ エラー: 必須の環境変数が設定されていません")
        print(f"   AZURE_PG_HOST: {host}")
        print(f"   AZURE_PG_PORT: {port}")
        print(f"   AZURE_PG_DATABASE: {database}")
        sys.exit(1)

    print("\n=== Azure Database for PostgreSQL 接続テスト (Token 認証) ===")
    print(f"接続先: {host}:{port}")
    print(f"データベース: {database}")

    # Azure AD トークンを取得
    try:
        token_string, credential_type = get_azure_ad_token_and_credential()
    except Exception as e:
        print(f"❌ Azure AD トークン取得エラー: {e}")
        print("\nヒント: 以下のいずれかの方法で認証を設定してください:")
        print("  1. Service Principal: AZURE_TENANT_ID, AZURE_CLIENT_ID, AZURE_CLIENT_SECRET を設定")
        print("  2. Azure CLI: az login を実行してログイン")
        import traceback
        traceback.print_exc()
        sys.exit(1)

    # ユーザー名を決定
    # Service Principal の場合は Client ID、それ以外は AZURE_PG_USER を使用
    if credential_type == "service_principal" and client_id:
        auth_user = client_id
        print(f"ユーザー: {client_id} (Service Principal)")
    elif user:
        auth_user = user
        print(f"ユーザー: {user} (Azure AD User)")
    else:
        print("❌ エラー: AZURE_PG_USER が設定されていません")
        print("\nヒント: Service Principal を使用しない場合は、AZURE_PG_USER を設定してください")
        sys.exit(1)

    print("認証方式: Azure AD Token Authentication")
    print()

    try:
        # PostgreSQL に接続
        # Sample Code パターン: token.token を password として渡す
        print("データベースに接続中...")
        conn = psycopg.connect(
            host=host,
            port=port,
            dbname=database,
            user=auth_user,
            password=token_string,  # Azure AD Token を password として使用
            sslmode="require",  # Azure Database for PostgreSQL は SSL 必須
        )

        print("✓ データベース接続成功")

        # with ステートメントを使用してカーソルを管理（psycopg3 のベストプラクティス）
        with conn, conn.cursor() as cursor:
            # 接続確認用のクエリを実行
            print("\n接続確認クエリを実行中...")
            cursor.execute("SELECT version();")
            db_version = cursor.fetchone()
            print(f"✓ PostgreSQL バージョン: {db_version[0]}")

            # 現在の接続ユーザーと接続情報を確認
            cursor.execute("SELECT current_user, inet_client_addr();")
            user_info = cursor.fetchone()
            print(f"✓ 接続ユーザー: {user_info[0]}")
            if user_info[1]:
                print(f"✓ クライアントIPアドレス: {user_info[1]}")

            # テーブル一覧を取得
            print("\nテーブル一覧を取得中...")
            cursor.execute("""
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'public'
                ORDER BY table_name;
            """)
            tables = cursor.fetchall()

            if tables:
                print(f"✓ テーブル数: {len(tables)}")
                print("テーブル一覧:")
                for table in tables:
                    print(f"  - {table[0]}")
            else:
                print("⚠ テーブルが見つかりませんでした")

        print("\n✓ 接続テスト完了")
        print("✓ データベース接続に成功しました！")

    except psycopg.Error as e:
        print(f"\n❌ データベース接続エラー: {e}")
        if hasattr(e, 'pgcode') and e.pgcode:
            print(f"   エラーコード: {e.pgcode}")
        if hasattr(e, 'pgerror') and e.pgerror:
            print(f"   詳細: {e.pgerror}")

        # エラーメッセージに応じたヒントを表示
        error_str = str(e).lower()
        if "password authentication failed" in error_str:
            print("\n💡 トラブルシューティング:")
            if client_id:
                print("Service Principal がデータベースに登録されていない可能性があります。")

                # 接続先DBの重要性を最優先で警告
                print("\n" + "="*80)
                print("⚠️  重要：Service Principal の登録は postgres システムDB で行う必要があります  ⚠️")
                print("="*80)
                print("\npgaadauth_* 関数は postgres システムデータベースでのみ使用可能です。")
                print(f"アプリケーションデータベース（{database}）では実行できません。\n")
                print("【正しい接続先】")
                print(f"  ✓ postgres システムDB    → pgaadauth_* 関数を実行")
                print(f"  ✓ {database}  → 権限を付与\n")
                print("="*80 + "\n")

                print("\n【重要】Azure Database for PostgreSQL Flexible Server では以下の手順が必要です:\n")

                print("=== Step 1: Azure AD 管理者で postgres システム DB に接続 ===")
                print("【重要】必ず -d postgres を指定してください！\n")
                print(f"psql -h {host} -p {port} -U <azure_ad_admin_user> -d postgres\n")

                print("=== Step 2: Service Principal をデータベースロールとして登録 ===")
                print("【重要】postgres システムDB に接続した状態で以下を実行してください。\n")
                print("以下のいずれかの方法で実行してください:\n")

                print("【方法A: Object ID を使用（推奨）】")
                print("-- postgres システムDB で実行")
                print("SELECT * FROM pgaadauth_create_principal_with_oid(")
                print("    'app_service_principal',  -- ロール名（任意）")
                print(f"    '{client_id}',            -- Service Principal の Client ID")
                print("    'service',                 -- タイプ: service")
                print("    false,                     -- 管理者権限: false")
                print("    false                      -- MFA: false")
                print(");\n")

                print("【方法B: 表示名を使用（簡潔）】")
                print("-- postgres システムDB で実行")
                print("SELECT * FROM pgaadauth_create_principal(")
                print("    '<service_principal_display_name>',  -- Service Principal の表示名")
                print("    false,  -- 管理者権限: false")
                print("    false   -- MFA: false")
                print(");\n")

                print("【エラーが出た場合】")
                print("もし 'function pgaadauth_create_principal does not exist' エラーが出た場合:")
                print("  → アプリケーションDB（patent-word-search-db）に接続している可能性があります")
                print("  → 必ず postgres システムDB に接続し直してください\n")

                print("=== Step 3: アプリケーション DB に接続して権限を付与 ===")
                print(f"【重要】今度は {database} に接続してください。\n")
                print(f"psql -h {host} -p {port} -U <azure_ad_admin_user> -d {database}\n")
                print("-- 以下のSQLを実行して権限を付与:")
                print(f"GRANT USAGE ON SCHEMA public TO \"{client_id}\";")
                print(f"GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO \"{client_id}\";")
                print(f"GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO \"{client_id}\";")
                print(f"ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO \"{client_id}\";")
                print(f"ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO \"{client_id}\";\n")

                print("=== Step 4: 登録確認（任意） ===")
                print("【重要】postgres システムDB に再接続して確認してください。\n")
                print(f"psql -h {host} -p {port} -U <azure_ad_admin_user> -d postgres\n")
                print("-- 登録されたプリンシパルを確認:")
                print("SELECT * FROM pgaadauth_list_principals(false);\n")

                print("="*80)
                print("【まとめ：接続先データベースの使い分け】")
                print("="*80)
                print("操作                          | 接続先データベース")
                print("-" * 80)
                print("Service Principal 登録        | postgres システムDB (-d postgres)")
                print("登録確認 (pgaadauth_list_...)  | postgres システムDB (-d postgres)")
                print(f"権限付与 (GRANT ...)           | {database} (-d {database})")
                print(f"通常のアプリケーション接続      | {database} (-d {database})")
                print("="*80 + "\n")

                print("【注意事項】")
                print("✓ Service Principal の登録は必ず postgres システムDB で行う")
                print("✓ アプリケーションDB では pgaadauth_* 関数は使用不可")
                print("✓ Client ID と Object ID は通常同じ値（異なる場合は Object ID を使用）")
                print("✓ 各ステップで接続先DBを切り替える必要がある")
                print("\n参考: https://learn.microsoft.com/ja-jp/azure/postgresql/flexible-server/how-to-configure-sign-in-azure-ad-authentication")
            else:
                print("ユーザー認証に失敗しました。以下を確認してください:")
                print("1. AZURE_PG_USER が正しいか")
                print("2. Azure AD でユーザーがデータベースにアクセス権限を持っているか")
                print("3. postgres システム DB で pgaadauth_create_principal() を実行済みか")
        elif "aad_auth_tokentype" in error_str:
            print("\n💡 トラブルシューティング:")
            print("Azure AD トークンのタイプが正しくありません。")
            print("Service Principal 認証を使用する場合は、AZURE_TENANT_ID, AZURE_CLIENT_ID, AZURE_CLIENT_SECRET を設定してください。")
        elif "does not exist" in error_str and "pgaadauth" in error_str:
            print("\n💡 トラブルシューティング:")
            print("pgaadauth_* 関数が見つかりません。")
            print("【重要】これらの関数は postgres システム DB でのみ使用可能です。")
            print("\n以下のコマンドで postgres DB に接続してください:")
            print(f"psql -h {host} -p {port} -U <azure_ad_admin_user> -d postgres")

        sys.exit(1)

    except Exception as e:
        print(f"\n❌ 予期しないエラー: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    test_azure_db_connection()
