#!/usr/bin/env python3
"""
Azure AI Search - 特許検索インデックス管理

Usage:
    cd mcp-server
    # 環境変数から自動取得
    docker compose exec app python scripts/data/index/manage_patent_search_index.py create --purpose clearance
    docker compose exec app python scripts/data/index/manage_patent_search_index.py create --purpose whitespace

    # 明示的に指定（従来の方法）
    docker compose exec app python scripts/data/index/manage_patent_search_index.py create --index-name patents-clearance-index
    docker compose exec app python scripts/data/index/manage_patent_search_index.py delete --index-name patents-clearance-index
"""

import typer
from azure.core.credentials import AzureKeyCredential
from azure.search.documents import SearchClient
from azure.search.documents.indexes import SearchIndexClient
from azure.search.documents.indexes.models import (
    ComplexField,
    HnswAlgorithmConfiguration,
    HnswParameters,
    SearchField,
    SearchFieldDataType,
    SearchIndex,
    SimpleField,
    VectorSearch,
    VectorSearchProfile,
)
from rich.console import Console

from app.core.config import settings
from app.decorators.access_control import private

app = typer.Typer(help="Azure AI Search - 特許検索インデックス管理")
console = Console()


def _resolve_index_name(index_name: str | None, purpose: str | None) -> str | None:
    """
    インデックス名を解決する

    優先順位: --index-name > --purpose > デフォルト値

    Args:
        index_name: 明示的に指定されたインデックス名
        purpose: 用途 (clearance/whitespace)

    Returns:
        解決されたインデックス名（Noneの場合はデフォルト値を使用）

    Raises:
        ValueError: 無効な purpose が指定された場合
    """
    # 明示的に指定された場合は最優先
    if index_name:
        return index_name

    # purpose から環境変数を取得
    if purpose == "clearance":
        return settings.AZURE_SEARCH_CLEARANCE_INDEX_NAME
    elif purpose == "whitespace":
        return settings.AZURE_SEARCH_WHITESPACE_INDEX_NAME
    elif purpose is not None:
        raise ValueError(
            f"Invalid purpose: {purpose}. Must be 'clearance' or 'whitespace'."
        )

    # デフォルト値（None を返してコンストラクタで処理させる）
    return None


class PatentSearchIndexManager:
    """
    特許検索インデックスマネージャー

    Azure AI Searchインデックスを作成・削除します。
    """

    def __init__(
        self,
        index_name: str | None = None,
    ) -> None:
        """
        初期化

        Args:
            index_name: インデックス名
        """

        # 設定チェック
        if not settings.AZURE_SEARCH_ENDPOINT:
            raise ValueError("AZURE_SEARCH_ENDPOINT is not set")
        if not settings.AZURE_SEARCH_API_KEY:
            raise ValueError("AZURE_SEARCH_API_KEY is not set")

        # インデックス名を設定
        self._index_name = index_name or settings.AZURE_SEARCH_INDEX_NAME
        if not self._index_name:
            raise ValueError("AZURE_SEARCH_INDEX_NAME is not set")

        # クライアント作成
        self._index_client = SearchIndexClient(
            endpoint=settings.AZURE_SEARCH_ENDPOINT,
            credential=AzureKeyCredential(settings.AZURE_SEARCH_API_KEY),
        )
        self._search_client = SearchClient(
            endpoint=settings.AZURE_SEARCH_ENDPOINT,
            index_name=self._index_name,
            credential=AzureKeyCredential(settings.AZURE_SEARCH_API_KEY),
        )

    @private
    def _build_index_schema(self) -> SearchIndex:
        """
        インデックススキーマを構築する

        Returns:
            インデックススキーマ
        """

        # フィールド定義
        fields = [
            # 基本情報
            SearchField(
                name="id",
                type=SearchFieldDataType.String,
                key=True,
                filterable=True,
                sortable=True,
            ),
            SearchField(
                name="patent_number",
                type=SearchFieldDataType.String,
                searchable=True,
                filterable=True,
                sortable=True,
            ),
            SearchField(
                name="patent_code",
                type=SearchFieldDataType.String,
                searchable=True,
                filterable=True,
                sortable=True,
            ),
            SearchField(
                name="title",
                type=SearchFieldDataType.String,
                searchable=True,
            ),
            SearchField(
                name="summary",
                type=SearchFieldDataType.String,
                searchable=True,
            ),
            SearchField(
                name="claims",
                type=SearchFieldDataType.String,
                searchable=True,
            ),
            # メタデータ
            SearchField(
                name="applicant",
                type=SearchFieldDataType.String,
                searchable=True,
                filterable=True,
            ),
            SearchField(
                name="inventor",
                type=SearchFieldDataType.String,
                searchable=True,
            ),
            SearchField(
                name="application_date",
                type=SearchFieldDataType.DateTimeOffset,
                filterable=True,
                sortable=True,
            ),
            SearchField(
                name="publication_date",
                type=SearchFieldDataType.DateTimeOffset,
                filterable=True,
                sortable=True,
            ),
            SearchField(
                name="registration_date",
                type=SearchFieldDataType.DateTimeOffset,
                filterable=True,
                sortable=True,
            ),
            SearchField(
                name="kind_code",
                type=SearchFieldDataType.String,
                filterable=True,
            ),
            # 請求項詳細情報（Complex型配列）
            ComplexField(
                name="claims_detail",
                collection=True,
                fields=[
                    SimpleField(
                        name="claim_number",
                        type=SearchFieldDataType.Int32,
                    ),
                    SearchField(
                        name="claim_text",
                        type=SearchFieldDataType.String,
                        searchable=True,
                    ),
                    SimpleField(
                        name="claim_type",
                        type=SearchFieldDataType.String,
                    ),
                    SimpleField(
                        name="dependent_claim_numbers",
                        type=SearchFieldDataType.Collection(SearchFieldDataType.Int32),
                    ),
                    # 構成要件（Complex型配列）
                    ComplexField(
                        name="claim_items",
                        collection=True,
                        fields=[
                            SimpleField(
                                name="item_number",
                                type=SearchFieldDataType.String,
                            ),
                            SearchField(
                                name="description",
                                type=SearchFieldDataType.String,
                                searchable=True,
                            ),
                            SimpleField(
                                name="reference_numbers",
                                type=SearchFieldDataType.Collection(
                                    SearchFieldDataType.String
                                ),
                            ),
                        ],
                    ),
                ],
            ),
            # 画像参照情報（Complex型配列）
            ComplexField(
                name="claim_images",
                collection=True,
                fields=[
                    SimpleField(
                        name="claim_number",
                        type=SearchFieldDataType.Int32,
                    ),
                    SimpleField(
                        name="filename",
                        type=SearchFieldDataType.String,
                    ),
                    SimpleField(
                        name="category",
                        type=SearchFieldDataType.String,
                    ),
                    SimpleField(
                        name="blob_path",
                        type=SearchFieldDataType.String,
                    ),
                    SimpleField(
                        name="reference_tag",
                        type=SearchFieldDataType.String,
                    ),
                ],
            ),
            # ベクトル検索
            SearchField(
                name="content_vector",
                type=SearchFieldDataType.Collection(SearchFieldDataType.Single),
                searchable=True,
                vector_search_dimensions=1536,  # text-embedding-ada-002
                vector_search_profile_name="vector-profile",
            ),
        ]

        # ベクトル検索設定
        vector_search = VectorSearch(
            algorithms=[
                HnswAlgorithmConfiguration(
                    name="hnsw-algorithm",
                    parameters=HnswParameters(
                        metric="cosine",
                        m=4,
                        ef_construction=400,
                        ef_search=500,
                    ),
                )
            ],
            profiles=[
                VectorSearchProfile(
                    name="vector-profile",
                    algorithm_configuration_name="hnsw-algorithm",
                )
            ],
        )

        # インデックススキーマを作成
        return SearchIndex(
            name=self._index_name,
            fields=fields,
            vector_search=vector_search,
        )

    def create(self) -> None:
        """
        インデックスを作成する
        """

        console.print(
            f"Azure AI Search エンドポイント: {settings.AZURE_SEARCH_ENDPOINT}"
        )
        console.print(f"インデックス名: {self._index_name}")

        # インデックススキーマを構築する
        index = self._build_index_schema()
        console.print("\nインデックスを作成中...")
        try:
            result = self._index_client.create_index(index)
            console.print(f"インデックス '{result.name}' を作成しました", style="green")
            console.print("\n インデックス情報:")
            console.print(f"   - フィールド数: {len(result.fields):,} 個")
            console.print(
                f"   - ベクトルプロファイル: {len(result.vector_search.profiles):,} 個"
            )
            console.print(
                f"   - アルゴリズム: {len(result.vector_search.algorithms):,} 個"
            )
        except Exception as e:
            if "already exists" in str(e).lower():
                console.print(
                    f"インデックス '{self._index_name}' は既に存在します",
                    style="yellow",
                )
                console.print("   削除して再作成する場合は、以下を実行してください:")
                console.print(
                    "   python scripts/data/index/manage_patent_search_index.py delete"
                )
            else:
                console.print(f"インデックス作成に失敗しました: {e}", style="red")
                raise

    def delete(self, force: bool = False) -> None:
        """
        インデックスを削除する

        Args:
            force: 確認なしで削除
        """

        if not force:
            confirm = typer.confirm(
                f"本当にインデックス '{self._index_name}' を削除しますか？"
            )
            if not confirm:
                console.print("キャンセルしました", style="yellow")
                raise typer.Abort()

        console.print(f"インデックス '{self._index_name}' を削除中...")
        try:
            self._index_client.delete_index(self._index_name)
            console.print("インデックスを削除しました", style="green")
        except Exception as e:
            console.print(f"インデックス削除に失敗しました: {e}", style="red")
            raise

    def clear(self, force: bool = False) -> None:
        """
        全ドキュメントを削除する（インデックス定義は保持）

        Args:
            force: 確認なしで削除
        """

        if not force:
            confirm = typer.confirm(
                f"本当にインデックス '{self._index_name}' の全ドキュメントを削除しますか？"
            )
            if not confirm:
                console.print("キャンセルしました", style="yellow")
                raise typer.Abort()

        console.print(f"インデックス '{self._index_name}' の全ドキュメントを削除中...")
        console.print("⏳ ドキュメント数をカウント中...")

        try:
            # 全ドキュメントのIDを取得（selectでidのみ取得）
            all_docs = list(
                self._search_client.search(
                    search_text="*",
                    select=["id"],
                    top=100000,  # 最大取得数
                )
            )
            total_count = len(all_docs)
            console.print(f"削除対象: {total_count:,} 件のドキュメント")
            if total_count == 0:
                console.print("削除するドキュメントがありません", style="yellow")
                return

            # バッチサイズ（Azure AI Searchの制限: 1000件/バッチ）
            batch_size = 1000
            deleted_count = 0
            for i in range(0, total_count, batch_size):
                batch_docs = all_docs[i : i + batch_size]
                batch_ids = [{"id": doc["id"]} for doc in batch_docs]
                # ドキュメント削除
                self._search_client.delete_documents(documents=batch_ids)
                deleted_count += len(batch_ids)

                console.print(
                    f"削除完了: {deleted_count:,} / {total_count:,} 件",
                    style="cyan",
                )

            console.print(
                f"全ドキュメントを削除しました（{total_count:,} 件）", style="green"
            )
            console.print(
                f"   インデックス定義 '{self._index_name}' は保持されています",
                style="cyan",
            )
        except Exception as e:
            console.print(f"ドキュメント削除に失敗しました: {e}", style="red")
            raise


@app.command(help="特許検索用インデックスを作成する")
def create(
    index_name: str = typer.Option(
        None,
        "--index-name",
        "-n",
        help="インデックス名",
    ),
    purpose: str = typer.Option(
        None,
        "--purpose",
        "-p",
        help="用途 (clearance/whitespace) - 環境変数から自動取得",
    ),
) -> None:
    """
    特許検索用インデックスを作成する

    Args:
        index_name: インデックス名
        purpose: 用途 (clearance/whitespace)
    """
    resolved_index_name = _resolve_index_name(index_name, purpose)
    manager = PatentSearchIndexManager(index_name=resolved_index_name)
    manager.create()


@app.command(help="特許検索用インデックスを削除する")
def delete(
    force: bool = typer.Option(
        False,
        "--force",
        "-f",
        help="確認なしで削除する",
    ),
    index_name: str = typer.Option(
        None,
        "--index-name",
        "-n",
        help="インデックス名",
    ),
    purpose: str = typer.Option(
        None,
        "--purpose",
        "-p",
        help="用途 (clearance/whitespace) - 環境変数から自動取得",
    ),
) -> None:
    """
    特許検索用インデックスを削除する

    Args:
        force: 確認なしで削除する
        index_name: インデックス名
        purpose: 用途 (clearance/whitespace)
    """
    resolved_index_name = _resolve_index_name(index_name, purpose)
    manager = PatentSearchIndexManager(index_name=resolved_index_name)
    manager.delete(force=force)


@app.command(help="特許検索用インデックスの全ドキュメントを削除する")
def clear(
    force: bool = typer.Option(
        False,
        "--force",
        "-f",
        help="確認なしで削除する",
    ),
    index_name: str = typer.Option(
        None,
        "--index-name",
        "-n",
        help="インデックス名",
    ),
    purpose: str = typer.Option(
        None,
        "--purpose",
        "-p",
        help="用途 (clearance/whitespace) - 環境変数から自動取得",
    ),
) -> None:
    """
    全ドキュメントを削除する（インデックス定義は保持）

    Args:
        force: 確認なしで削除する
        index_name: インデックス名
        purpose: 用途 (clearance/whitespace)
    """
    resolved_index_name = _resolve_index_name(index_name, purpose)
    manager = PatentSearchIndexManager(index_name=resolved_index_name)
    manager.clear(force=force)


if __name__ == "__main__":
    app()
