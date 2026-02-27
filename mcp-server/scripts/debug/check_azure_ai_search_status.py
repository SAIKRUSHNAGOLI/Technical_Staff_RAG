"""
Azure AI Searchインデックスの状態確認スクリプト

Usage:
    docker compose exec app python scripts/debug/check_azure_ai_search_status.py
    docker compose exec app python scripts/debug/check_azure_ai_search_status.py --patent-numbers JP200856939 JP2004146629
"""

import argparse
import asyncio
import sys
from pathlib import Path

# プロジェクトルートをPythonパスに追加
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from azure.core.credentials import AzureKeyCredential  # noqa: E402
from azure.core.exceptions import ResourceNotFoundError  # noqa: E402
from azure.search.documents import SearchClient  # noqa: E402
from azure.search.documents.indexes import SearchIndexClient  # noqa: E402

from app.core.config import settings  # noqa: E402


class AzureAISearchStatusChecker:
    """Azure AI Searchの状態確認クラス"""

    def __init__(self):
        """初期化"""
        # 設定値の確認
        if not settings.AZURE_SEARCH_ENDPOINT:
            raise ValueError("AZURE_SEARCH_ENDPOINT が設定されていません")
        if not settings.AZURE_SEARCH_API_KEY:
            raise ValueError("AZURE_SEARCH_API_KEY が設定されていません")
        if not settings.AZURE_SEARCH_INDEX_NAME:
            raise ValueError("AZURE_SEARCH_INDEX_NAME が設定されていません")

        self.endpoint = settings.AZURE_SEARCH_ENDPOINT
        self.api_key = settings.AZURE_SEARCH_API_KEY
        self.index_name = settings.AZURE_SEARCH_INDEX_NAME
        self.credential = AzureKeyCredential(self.api_key)

        # クライアントの初期化
        self.index_client = SearchIndexClient(
            endpoint=self.endpoint, credential=self.credential
        )
        self.search_client = SearchClient(
            endpoint=self.endpoint,
            index_name=self.index_name,
            credential=self.credential,
        )

    def print_config(self):
        """設定情報を表示"""
        print("=" * 80)
        print("Azure AI Search 設定情報")
        print("=" * 80)
        print(f"エンドポイント: {self.endpoint}")
        print(f"インデックス名: {self.index_name}")
        print(f"APIキー: {self.api_key[:10]}...{self.api_key[-5:]}")
        print()

    async def check_index_exists(self) -> bool:
        """インデックスの存在確認"""
        print("=" * 80)
        print("インデックスの存在確認")
        print("=" * 80)
        try:
            self.index_client.get_index(self.index_name)
            print(f"✓ インデックス '{self.index_name}' が存在します")
            print()
            return True
        except ResourceNotFoundError:
            print(f"✗ インデックス '{self.index_name}' が見つかりません")
            print()
            return False

    async def check_document_count(self) -> int:
        """ドキュメント数を確認"""
        print("=" * 80)
        print("ドキュメント数の確認")
        print("=" * 80)
        try:
            # 全件検索（count=trueでカウントのみ取得）
            results = self.search_client.search(
                search_text="*", include_total_count=True
            )

            count = results.get_count()
            print(f"ドキュメント数: {count:,} 件")
            print()
            return count
        except Exception as e:
            print(f"✗ エラー: {e}")
            print()
            return 0

    async def check_index_schema(self):
        """インデックススキーマの確認"""
        print("=" * 80)
        print("インデックススキーマ")
        print("=" * 80)
        try:
            index = self.index_client.get_index(self.index_name)

            print("フィールド一覧:")
            for field in index.fields:
                field_type = field.type
                searchable = "○" if getattr(field, "searchable", False) else "×"
                filterable = "○" if getattr(field, "filterable", False) else "×"
                sortable = "○" if getattr(field, "sortable", False) else "×"
                facetable = "○" if getattr(field, "facetable", False) else "×"
                key = "★" if getattr(field, "key", False) else " "

                print(
                    f"  {key} {field.name:30} | 型: {field_type:20} | "
                    f"検索: {searchable} | フィルタ: {filterable} | ソート: {sortable} | ファセット: {facetable}"
                )

            print()
        except Exception as e:
            print(f"✗ エラー: {e}")
            print()

    async def check_patent_exists(self, patent_numbers: list[str]):
        """特許番号の存在確認"""
        print("=" * 80)
        print("特許番号の存在確認")
        print("=" * 80)

        for patent_number in patent_numbers:
            print(f"\n特許番号: {patent_number}")
            print("-" * 80)

            try:
                # patent_codeで検索
                print("  [1] patent_code での検索...")
                results_code = list(
                    self.search_client.search(
                        search_text="*",
                        filter=f"patent_code eq '{patent_number}'",
                        select=["id", "patent_code", "patent_number", "title"],
                        top=5,
                    )
                )

                if results_code:
                    print(f"    ✓ {len(results_code)} 件見つかりました")
                    for result in results_code:
                        print(f"      - ID: {result.get('id')}")
                        print(f"        patent_code: {result.get('patent_code')}")
                        print(f"        patent_number: {result.get('patent_number')}")
                        print(
                            f"        title: {result.get('title', '')[:50]}..."
                            if result.get("title")
                            else ""
                        )
                else:
                    print("    ✗ 見つかりませんでした")

                # patent_numberで検索
                print("  [2] patent_number での検索...")
                results_number = list(
                    self.search_client.search(
                        search_text="*",
                        filter=f"patent_number eq '{patent_number}'",
                        select=["id", "patent_code", "patent_number", "title"],
                        top=5,
                    )
                )

                if results_number:
                    print(f"    ✓ {len(results_number)} 件見つかりました")
                    for result in results_number:
                        print(f"      - ID: {result.get('id')}")
                        print(f"        patent_code: {result.get('patent_code')}")
                        print(f"        patent_number: {result.get('patent_number')}")
                        print(
                            f"        title: {result.get('title', '')[:50]}..."
                            if result.get("title")
                            else ""
                        )
                else:
                    print("    ✗ 見つかりませんでした")

                # 部分一致検索（search_text）
                print("  [3] テキスト検索 (search_text) での検索...")
                results_text = list(
                    self.search_client.search(
                        search_text=patent_number,
                        select=["id", "patent_code", "patent_number", "title"],
                        top=5,
                    )
                )

                if results_text:
                    print(f"    ✓ {len(results_text)} 件見つかりました")
                    for result in results_text:
                        print(f"      - ID: {result.get('id')}")
                        print(f"        patent_code: {result.get('patent_code')}")
                        print(f"        patent_number: {result.get('patent_number')}")
                        print(
                            f"        title: {result.get('title', '')[:50]}..."
                            if result.get("title")
                            else ""
                        )
                else:
                    print("    ✗ 見つかりませんでした")

            except Exception as e:
                print(f"    ✗ エラー: {e}")

        print()

    async def check_sample_documents(self, limit: int = 5):
        """サンプルドキュメントを取得"""
        print("=" * 80)
        print(f"サンプルドキュメント (最大 {limit} 件)")
        print("=" * 80)

        try:
            results = list(
                self.search_client.search(
                    search_text="*",
                    select=["id", "patent_code", "patent_number", "title"],
                    top=limit,
                )
            )

            if results:
                for i, result in enumerate(results, 1):
                    print(f"\n[{i}]")
                    print(f"  ID: {result.get('id')}")
                    print(f"  patent_code: {result.get('patent_code')}")
                    print(f"  patent_number: {result.get('patent_number')}")
                    print(
                        f"  title: {result.get('title', '')[:80]}..."
                        if result.get("title")
                        else ""
                    )
            else:
                print("ドキュメントが見つかりませんでした")

            print()
        except Exception as e:
            print(f"✗ エラー: {e}")
            print()

    async def run(self, patent_numbers: list[str] | None = None):
        """全チェックを実行"""
        print("\n")
        print("*" * 80)
        print(" Azure AI Search インデックス状態確認")
        print("*" * 80)
        print()

        # 設定情報表示
        self.print_config()

        # インデックス存在確認
        exists = await self.check_index_exists()
        if not exists:
            print("インデックスが存在しないため、処理を終了します")
            return

        # ドキュメント数確認
        count = await self.check_document_count()

        # スキーマ確認
        await self.check_index_schema()

        # サンプルドキュメント表示
        if count > 0:
            await self.check_sample_documents()

        # 特許番号の存在確認
        if patent_numbers:
            await self.check_patent_exists(patent_numbers)

        print("*" * 80)
        print(" 確認完了")
        print("*" * 80)
        print()


async def main():
    """メイン関数"""
    parser = argparse.ArgumentParser(
        description="Azure AI Searchインデックスの状態を確認します"
    )
    parser.add_argument(
        "--patent-numbers",
        nargs="+",
        help="確認する特許番号のリスト (例: JP200856939 JP2004146629)",
    )

    args = parser.parse_args()

    try:
        checker = AzureAISearchStatusChecker()
        await checker.run(patent_numbers=args.patent_numbers)
    except Exception as e:
        print(f"エラーが発生しました: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
