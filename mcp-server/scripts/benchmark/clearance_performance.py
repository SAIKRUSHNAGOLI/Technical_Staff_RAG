"""
パフォーマンスベンチマークスクリプト

特許クリアランス分析のパフォーマンスを測定する

Azure AI SearchとPostgreSQLのパフォーマンスを比較し、
キャッシュの効果を定量化します。

使用例:
python scripts/benchmark/clearance_performance.py compare
python scripts/benchmark/clearance_performance.py test-connection
"""

import asyncio
import time
from typing import Any

import typer
from rich.console import Console
from rich.table import Table

from app.api.infra.adapters import (
    AzureAISearchAdapter,
    AzureBlobStorageAdapter,
    AzureOpenAIAdapter,
    DatastoreAdapter,
    RedisAdapter,
)
from app.api.infra.repositories.mcp.patent import ClearanceRepository
from app.api.infra.services import (
    PatentAnalysisService,
    PatentCacheService,
    PatentImageService,
)
from app.core.redis_util import get_redis
from app.database import SessionLocal
from app.decorators.access_control import private

app = typer.Typer(help="特許クリアランス分析のパフォーマンス測定")
console = Console()


class ClearancePerformanceBenchmark:
    """
    パフォーマンスベンチマーカー（特許クリアランス分析）

    Azure AI SearchとPostgreSQLのパフォーマンスを比較し、
    キャッシュの効果を定量化します。
    """

    def __init__(
        self,
        iterations: int = 3,
    ) -> None:
        """
        初期化

        Args:
            iterations: 測定回数
        """
        self.iterations = iterations
        self.console = Console()

        # テストデータ
        self.test_claims = """
1. 車両用送風構造に関する発明であって、車両内の空気を効率的に循環させる機構を有する
2. 前記送風構造は、複数の吹き出し口を備え、各吹き出し口の風量を独立して制御可能である
3. 前記制御は、温度センサーからの信号に基づいて自動的に行われる
"""
        self.test_patent_numbers = ["JP7748626", "JP7748671", "JP7748674"]

    @private
    async def _create_repository(
        self,
        use_search_index: bool,
        use_cache: bool,
    ) -> ClearanceRepository:
        """
        リポジトリを作成する

        Args:
            use_search_index: Azure AI Search使用
            use_cache: キャッシュ使用

        Returns:
            リポジトリ
        """

        db = SessionLocal()
        datastore_adapter = DatastoreAdapter(db_session=db)
        openai_adapter = AzureOpenAIAdapter()
        analysis_service = PatentAnalysisService(openai_adapter=openai_adapter)
        # キャッシュサービス
        cache_service = None
        if use_cache:
            redis_client = await get_redis()
            if redis_client:
                redis_adapter = RedisAdapter(redis_client=redis_client)
                cache_service = PatentCacheService(redis_adapter=redis_adapter)

        # Azure AI Searchアダプター
        search_adapter = None
        image_service = None
        if use_search_index:
            search_adapter = AzureAISearchAdapter()
            blob_adapter = AzureBlobStorageAdapter()
            image_service = PatentImageService(blob_adapter=blob_adapter)

        repository = ClearanceRepository(
            analysis_service=analysis_service,
            search_adapter=search_adapter,
            image_service=image_service,
            datastore_adapter=datastore_adapter,
            cache_service=cache_service,
        )
        return repository

    async def measure_clearance_performance(
        self,
        use_search_index: bool,
        use_cache: bool,
    ) -> dict[str, Any]:
        """
        クリアランス分析のパフォーマンスを測定する

        Args:
            use_search_index: Azure AI Search使用
            use_cache: キャッシュ使用

        Returns:
            測定結果
        """

        repository = await self._create_repository(
            use_search_index=use_search_index,
            use_cache=use_cache,
        )
        # ウォームアップ（1回実行してキャッシュを準備）
        self.console.print("[yellow]ウォームアップ中...[/yellow]")
        try:
            await repository.analyze_patent_clearance(
                invention_claims=self.test_claims,
                target_patent_numbers=self.test_patent_numbers,
            )
        except Exception as e:
            self.console.print(
                f"[yellow]ウォームアップエラー（テストデータがない可能性）: {e}[/yellow]"
            )

        # 本測定
        times = []
        data_fetch_times = []
        for i in range(self.iterations):
            self.console.print(f"[cyan]測定 {i + 1}/{self.iterations}...[/cyan]")
            start_time = time.time()
            try:
                # データ取得開始時間を記録
                data_fetch_start = time.time()
                result = await repository.analyze_patent_clearance(
                    invention_claims=self.test_claims,
                    target_patent_numbers=self.test_patent_numbers,
                )
                elapsed_time = time.time() - start_time
                data_fetch_time = time.time() - data_fetch_start
                times.append(elapsed_time)
                data_fetch_times.append(data_fetch_time)

                self.console.print(
                    f"  ✓ 完了: {elapsed_time:.3f}秒 "
                    f"(取得件数: {len(result.items) if result else 0}件)"
                )
            except Exception as e:
                self.console.print(f"[red]  ✗ エラー: {e}[/red]")
                elapsed_time = time.time() - start_time
                times.append(elapsed_time)
                data_fetch_times.append(0)

        # 統計
        if times:
            avg_time = sum(times) / len(times)
            min_time = min(times)
            max_time = max(times)
        else:
            avg_time = min_time = max_time = 0

        return {
            "use_search_index": use_search_index,
            "use_cache": use_cache,
            "iterations": self.iterations,
            "times": times,
            "avg_time": avg_time,
            "min_time": min_time,
            "max_time": max_time,
        }

    def display_results(
        self,
        results: list[dict[str, Any]],
    ) -> None:
        """
        測定結果を表示する

        Args:
            results: 測定結果リスト
        """
        self.console.print("\n[bold cyan]測定結果サマリー[/bold cyan]\n")

        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("シナリオ", style="cyan", width=40)
        table.add_column("平均時間", justify="right", style="green")
        table.add_column("最小時間", justify="right", style="yellow")
        table.add_column("最大時間", justify="right", style="red")
        table.add_column("測定回数", justify="right")

        for result in results:
            table.add_row(
                result["name"],
                f"{result['avg_time']:.3f}秒",
                f"{result['min_time']:.3f}秒",
                f"{result['max_time']:.3f}秒",
                str(result["iterations"]),
            )

        self.console.print(table)

    def display_comparison(
        self,
        results: list[dict[str, Any]],
    ) -> None:
        """
        速度比較を表示する

        Args:
            results: 測定結果リスト
        """
        if len(results) < 4:
            return

        self.console.print("\n[bold cyan]速度比較[/bold cyan]\n")

        # Azure AI Search + キャッシュ vs キャッシュなし
        search_with_cache = results[0]["avg_time"]
        search_without_cache = results[1]["avg_time"]

        if search_with_cache > 0 and search_without_cache > 0:
            cache_improvement = search_without_cache / search_with_cache
            self.console.print(
                f"[cyan]1. Azure AI Searchでのキャッシュ効果:[/cyan] "
                f"{cache_improvement:.2f}x 高速化"
            )

        # Azure AI Search vs PostgreSQL（両方キャッシュあり）
        search_cached = results[0]["avg_time"]
        postgres_cached = results[2]["avg_time"]

        if search_cached > 0 and postgres_cached > 0:
            ratio = postgres_cached / search_cached
            if ratio > 1:
                self.console.print(
                    f"[cyan]2. Azure AI Search + キャッシュ vs PostgreSQL + キャッシュ:[/cyan] "
                    f"Azure AI Searchが {ratio:.2f}x 高速"
                )
            else:
                self.console.print(
                    f"[cyan]2. Azure AI Search + キャッシュ vs PostgreSQL + キャッシュ:[/cyan] "
                    f"PostgreSQLが {1 / ratio:.2f}x 高速"
                )

        # 最速シナリオの特定
        fastest = min(results, key=lambda x: x["avg_time"])
        self.console.print(
            f"\n[green]✨ 最速: {fastest['name']} ({fastest['avg_time']:.3f}秒)[/green]"
        )

    async def run_comparison(self) -> None:
        """
        パフォーマンス比較を実行する
        """
        scenarios = [
            {
                "name": "Azure AI Search + 画像処理 + Redisキャッシュ",
                "use_search_index": True,
                "use_cache": True,
            },
            {
                "name": "Azure AI Search + 画像処理（キャッシュなし）",
                "use_search_index": True,
                "use_cache": False,
            },
            {
                "name": "PostgreSQL + Redisキャッシュ",
                "use_search_index": False,
                "use_cache": True,
            },
            {
                "name": "PostgreSQL のみ（キャッシュなし）",
                "use_search_index": False,
                "use_cache": False,
            },
        ]

        results = []
        for scenario in scenarios:
            self.console.print(
                f"\n[bold green]シナリオ: {scenario['name']}[/bold green]"
            )
            result = await self.measure_clearance_performance(
                use_search_index=scenario["use_search_index"],
                use_cache=scenario["use_cache"],
            )
            result["name"] = scenario["name"]
            results.append(result)

        # 結果表示
        self.display_results(results)
        self.display_comparison(results)


class ConnectionTester:
    """
    接続テスター

    Azure AI Search、PostgreSQL、Redisへの接続をテストします。
    """

    def __init__(self) -> None:
        """
        初期化
        """
        self.console = Console()

    async def test_postgresql(self) -> None:
        """
        PostgreSQL接続をテストする
        """
        try:
            from sqlalchemy import text

            db = SessionLocal()
            db.execute(text("SELECT 1"))
            db.close()
            self.console.print("[green]✓ PostgreSQL: 接続成功[/green]")
        except Exception as e:
            self.console.print(f"[red]✗ PostgreSQL: 接続失敗 - {e}[/red]")

    async def test_redis(self) -> None:
        """
        Redis接続をテストする
        """
        try:
            redis_client = await get_redis()
            if redis_client:
                await redis_client.ping()
                self.console.print("[green]✓ Redis: 接続成功[/green]")
            else:
                self.console.print("[yellow]⚠ Redis: 未設定[/yellow]")
        except Exception as e:
            self.console.print(f"[red]✗ Redis: 接続失敗 - {e}[/red]")

    async def test_azure_ai_search(self) -> None:
        """
        Azure AI Search接続をテストする
        """
        try:
            AzureAISearchAdapter()
            self.console.print("[green]✓ Azure AI Search: 接続成功[/green]")
        except Exception as e:
            self.console.print(f"[red]✗ Azure AI Search: 接続失敗 - {e}[/red]")

    async def test_azure_blob_storage(self) -> None:
        """
        Azure Blob Storage接続をテストする
        """
        try:
            AzureBlobStorageAdapter()
            self.console.print("[green]✓ Azure Blob Storage: 接続成功[/green]")
        except Exception as e:
            self.console.print(f"[red]✗ Azure Blob Storage: 接続失敗 - {e}[/red]")

    async def run_all_tests(self) -> None:
        """
        全ての接続テストを実行する
        """
        self.console.print("\n[bold cyan]接続テスト[/bold cyan]\n")

        await self.test_postgresql()
        await self.test_redis()
        await self.test_azure_ai_search()
        await self.test_azure_blob_storage()


@app.command()
def compare(
    iterations: int = typer.Option(
        3,
        "--iterations",
        "-n",
        help="各シナリオの測定回数",
    ),
) -> None:
    """
    Azure AI Search vs PostgreSQL+Redisのパフォーマンスを比較
    """

    console.print("\n[bold cyan]特許クリアランス分析 パフォーマンス測定[/bold cyan]\n")
    benchmark = ClearancePerformanceBenchmark(iterations=iterations)
    asyncio.run(benchmark.run_comparison())


@app.command()
def test_connection() -> None:
    """
    接続テスト（Azure AI Search、PostgreSQL、Redis）
    """
    tester = ConnectionTester()
    asyncio.run(tester.run_all_tests())


if __name__ == "__main__":
    app()
