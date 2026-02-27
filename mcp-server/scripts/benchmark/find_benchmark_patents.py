"""
特許データ 検索スクリプト（ベンチマーク用）

Azure AI Searchインデックスから特許を検索し、
ベンチマーク実行に使用できる特許番号を提案します。
"""

import asyncio

import typer
from rich.console import Console
from rich.table import Table

from app.api.infra.adapters import AzureAISearchAdapter
from app.decorators.access_control import private

app = typer.Typer(help="ベンチマーク用特許データ検索")
console = Console()


class BenchmarkPatentFinder:
    """
    特許データファインダー（ベンチマーク用）

    Azure AI Searchインデックスから特許を検索し、
    ベンチマークに使用可能な特許番号を提案します。
    """

    def __init__(
        self,
        max_results: int = 50,
    ) -> None:
        """
        初期化

        Args:
            max_results: 最大取得件数
        """
        self._max_results = max_results
        self._console = Console()

    async def find_patents(self) -> None:
        """
        特許を検索して一覧表示する
        """

        self._console.print(
            "\n[bold cyan]Azure AI Search インデックス内の特許一覧[/bold cyan]\n"
        )
        adapter = AzureAISearchAdapter()
        try:
            # 全件検索
            results = await adapter.search(
                query="*",
                top=self._max_results,
                select=["patent_number", "title"],
            )
            if not results:
                self._console.print(
                    "[yellow]インデックスにデータが登録されていません[/yellow]"
                )
                return

            self._console.print(f"[green]登録件数: {len(results)}件[/green]\n")
            self._display_table(results)
            self._display_recommendations(results)
        except Exception as e:
            self._console.print(f"[red]エラー: {e}[/red]")
        finally:
            adapter.close()

    @private
    def _display_table(
        self,
        results: list[dict],
    ) -> None:
        """
        検索結果をテーブル形式で表示する

        Args:
            results: 検索結果
        """

        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("No.", style="dim", width=4)
        table.add_column("特許番号", style="cyan", width=20)
        table.add_column("タイトル", width=80)
        for i, result in enumerate(results, 1):
            patent_number = result.get("patent_number", "N/A")
            title = result.get("title", "N/A")

            # タイトルを80文字に制限
            if len(title) > 80:
                title = title[:77] + "..."

            table.add_row(str(i), patent_number, title)

        self._console.print(table)

    @private
    def _display_recommendations(
        self,
        results: list[dict],
        top_n: int = 5,
    ) -> None:
        """
        ベンチマーク推奨特許番号を表示する

        Args:
            results: 検索結果
            top_n: 推奨件数
        """

        self._console.print("\n[bold green]ベンチマーク推奨特許番号:[/bold green]")
        for i, result in enumerate(results[:top_n], 1):
            patent_number = result.get("patent_number", "N/A")
            self._console.print(f"  {i}. {patent_number}")


@app.command()
def search(
    max_results: int = typer.Option(
        50,
        "--max",
        "-m",
        help="最大取得件数",
    ),
) -> None:
    """
    ベンチマーク用特許を検索する
    """
    finder = BenchmarkPatentFinder(max_results=max_results)
    asyncio.run(finder.find_patents())


if __name__ == "__main__":
    app()
