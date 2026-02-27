"""
キャッシュ効果分析スクリプト

特許クリアランス分析におけるキャッシュの効果を測定し、
データ取得と分析結果のキャッシュ効果を定量化します。

使用例:
python scripts/benchmark/analyze_cache_effect.py analyze
"""

import asyncio
import time

import typer
from redis.asyncio import Redis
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
from app.core.config import settings
from app.database import SessionLocal
from app.decorators.access_control import private

app = typer.Typer(help="キャッシュ効果の詳細分析")
console = Console()


class CacheEffectAnalyzer:
    """
    キャッシュ効果アナライザー

    特許クリアランス分析におけるキャッシュの効果を測定し、
    データ取得と分析結果のキャッシュ効果を定量化します。
    """

    def __init__(
        self,
        patent_numbers: list[str],
        claims: str,
    ) -> None:
        """
        初期化

        Args:
            patent_numbers: 分析対象の特許番号リスト
            claims: 発明請求項のテキスト
        """
        self.patent_numbers = patent_numbers
        self.claims = claims
        self.console = Console()

    @private
    async def _create_repository(
        self,
        use_cache: bool = True,
    ) -> tuple[ClearanceRepository, Redis | None]:
        """
        リポジトリを作成する

        Args:
            use_cache: キャッシュ使用

        Returns:
            リポジトリ
            Redisクライアント
        """

        db = SessionLocal()
        datastore_adapter = DatastoreAdapter(db_session=db)
        search_adapter = AzureAISearchAdapter()
        blob_adapter = AzureBlobStorageAdapter()
        image_service = PatentImageService(blob_adapter=blob_adapter)
        openai_adapter = AzureOpenAIAdapter()
        analysis_service = PatentAnalysisService(openai_adapter=openai_adapter)
        # キャッシュサービス
        cache_service = None
        redis_client = None
        if use_cache and settings.REDIS_URL:
            try:
                redis_client = Redis.from_url(
                    settings.REDIS_URL,
                    encoding="utf-8",
                    decode_responses=False,
                    max_connections=settings.REDIS_MAX_CONNECTIONS,
                )
                await redis_client.ping()
                redis_adapter = RedisAdapter(redis_client=redis_client)
                cache_service = PatentCacheService(redis_adapter=redis_adapter)
                self.console.print(
                    "[green]✓ Redis接続成功、キャッシュサービス初期化完了[/green]"
                )
            except Exception as e:
                self.console.print(f"[red]✗ Redis接続失敗: {str(e)}[/red]")

        repository = ClearanceRepository(
            analysis_service=analysis_service,
            search_adapter=search_adapter,
            image_service=image_service,
            datastore_adapter=datastore_adapter,
            cache_service=cache_service,
        )
        return repository, redis_client

    async def measure_data_fetch_only(
        self,
        use_cache: bool,
    ) -> dict:
        """
        特許データ取得のみを測定

        Args:
            use_cache: キャッシュを使用するかどうか

        Returns:
            測定結果（time_1, time_2, time_3, avg）
        """

        repository, redis_client = await self._create_repository(use_cache=use_cache)

        try:
            # ウォームアップ（キャッシュを準備）
            self.console.print("[yellow]ウォームアップ: キャッシュ準備中...[/yellow]")
            await repository._fetch_target_patents(self.patent_numbers)

            # 測定1回目
            self.console.print("\n[cyan]測定1回目: データ取得[/cyan]")
            start = time.time()
            patents_1 = await repository._fetch_target_patents(self.patent_numbers)
            time_1 = time.time() - start
            self.console.print(f"  → {time_1:.3f}秒 (取得: {len(patents_1)}件)")

            # 測定2回目
            self.console.print(
                "\n[cyan]測定2回目: データ取得（キャッシュヒット期待）[/cyan]"
            )
            start = time.time()
            patents_2 = await repository._fetch_target_patents(self.patent_numbers)
            time_2 = time.time() - start
            self.console.print(f"  → {time_2:.3f}秒 (取得: {len(patents_2)}件)")

            # 測定3回目
            self.console.print(
                "\n[cyan]測定3回目: データ取得（キャッシュヒット期待）[/cyan]"
            )
            start = time.time()
            patents_3 = await repository._fetch_target_patents(self.patent_numbers)
            time_3 = time.time() - start
            self.console.print(f"  → {time_3:.3f}秒 (取得: {len(patents_3)}件)")

            return {
                "time_1": time_1,
                "time_2": time_2,
                "time_3": time_3,
                "avg": (time_1 + time_2 + time_3) / 3,
            }

        finally:
            if redis_client:
                try:
                    await redis_client.aclose()
                except Exception:
                    pass

    async def measure_analysis_cache_effect(self) -> dict:
        """
        分析結果キャッシュの効果を測定

        Returns:
            測定結果（time_1, time_2, time_3, improvement）
        """

        repository, redis_client = await self._create_repository(use_cache=True)

        try:
            # 測定1回目: 初回実行（キャッシュなし、結果をキャッシュに保存）
            self.console.print(
                "\n[cyan]測定1回目: 分析実行（初回、キャッシュなし）[/cyan]"
            )
            start = time.time()
            result_1 = await repository.analyze_patent_clearance(
                invention_claims=self.claims,
                target_patent_numbers=self.patent_numbers,
                temperature=0.1,
                use_latest_analysis=False,
            )
            time_1 = time.time() - start
            self.console.print(
                f"  → {time_1:.3f}秒 (分析件数: {result_1.total_patents}件)"
            )

            # 測定2回目: キャッシュヒット（OpenAI API呼び出しなし）
            self.console.print("\n[cyan]測定2回目: 分析実行（キャッシュヒット）[/cyan]")
            start = time.time()
            result_2 = await repository.analyze_patent_clearance(
                invention_claims=self.claims,
                target_patent_numbers=self.patent_numbers,
                temperature=0.1,
                use_latest_analysis=False,
            )
            time_2 = time.time() - start
            self.console.print(
                f"  → {time_2:.3f}秒 (分析件数: {result_2.total_patents}件)"
            )

            # 測定3回目: use_latest_analysis=Trueで強制再分析
            self.console.print(
                "\n[cyan]測定3回目: 分析実行（use_latest_analysis=True、強制再分析）[/cyan]"
            )
            start = time.time()
            result_3 = await repository.analyze_patent_clearance(
                invention_claims=self.claims,
                target_patent_numbers=self.patent_numbers,
                temperature=0.1,
                use_latest_analysis=True,
            )
            time_3 = time.time() - start
            self.console.print(
                f"  → {time_3:.3f}秒 (分析件数: {result_3.total_patents}件)"
            )

            improvement = time_1 / time_2 if time_2 > 0 else 0
            self.console.print(
                f"\n[green]✨ 分析結果キャッシュにより {improvement:.2f}x 高速化 "
                f"({time_1:.1f}秒 → {time_2:.1f}秒)[/green]"
            )
            self.console.print(
                f"[yellow]⚠️  use_latest_analysis=True の場合: {time_3:.1f}秒 "
                f"(キャッシュをスキップして再分析)[/yellow]"
            )

            return {
                "time_1": time_1,
                "time_2": time_2,
                "time_3": time_3,
                "improvement": improvement,
            }

        finally:
            if redis_client:
                try:
                    await redis_client.aclose()
                except Exception:
                    pass

    async def measure_full_analysis(self) -> dict:
        """
        完全な分析処理を測定

        Returns:
            測定結果（time_1, time_2, diff）
        """

        repository, redis_client = await self._create_repository(use_cache=True)
        try:
            # 測定1回目
            self.console.print("\n[cyan]測定1回目: 完全な分析[/cyan]")
            start = time.time()
            await repository.analyze_patent_clearance(
                invention_claims=self.claims,
                target_patent_numbers=self.patent_numbers,
            )
            time_1 = time.time() - start
            self.console.print(f"  → {time_1:.3f}秒")

            # 測定2回目
            self.console.print(
                "\n[cyan]測定2回目: 完全な分析（データはキャッシュ済み）[/cyan]"
            )
            start = time.time()
            await repository.analyze_patent_clearance(
                invention_claims=self.claims,
                target_patent_numbers=self.patent_numbers,
            )
            time_2 = time.time() - start
            self.console.print(f"  → {time_2:.3f}秒")

            return {
                "time_1": time_1,
                "time_2": time_2,
                "diff": time_1 - time_2,
            }

        finally:
            if redis_client:
                try:
                    await redis_client.aclose()
                except Exception:
                    pass

    def display_summary(
        self,
        result_cached: dict,
        result_no_cache: dict,
        result_full: dict,
        result_analysis_cache: dict,
    ) -> None:
        """
        結果サマリーを表示

        Args:
            result_cached: キャッシュありのデータ取得結果
            result_no_cache: キャッシュなしのデータ取得結果
            result_full: 完全な分析結果
            result_analysis_cache: 分析結果キャッシュの効果
        """

        self.console.print(
            "\n[bold cyan]━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━[/bold cyan]"
        )
        self.console.print("[bold cyan]結果サマリー[/bold cyan]")
        self.console.print(
            "[bold cyan]━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━[/bold cyan]\n"
        )

        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("測定項目", style="cyan", width=40)
        table.add_column("平均時間", justify="right", style="green")
        table.add_column("備考", width=40)

        table.add_row(
            "データ取得（キャッシュあり）",
            f"{result_cached['avg']:.3f}秒",
            "2回目以降はキャッシュヒット",
        )
        table.add_row(
            "データ取得（キャッシュなし）",
            f"{result_no_cache['avg']:.3f}秒",
            "毎回Azure AI Searchから取得",
        )
        table.add_row(
            "完全な分析（1回目）",
            f"{result_full['time_1']:.3f}秒",
            "データ取得 + OpenAI分析",
        )
        table.add_row(
            "完全な分析（2回目）",
            f"{result_full['time_2']:.3f}秒",
            "データはキャッシュ、OpenAI分析は実行",
        )

        self.console.print(table)

    def display_conclusion(
        self,
        result_cached: dict,
        result_no_cache: dict,
        result_full: dict,
        result_analysis_cache: dict,
    ) -> None:
        """
        結論を表示する

        Args:
            result_cached: キャッシュありのデータ取得結果
            result_no_cache: キャッシュなしのデータ取得結果
            result_full: 完全な分析結果
            result_analysis_cache: 分析結果キャッシュの効果
        """

        self.console.print(
            "\n[bold cyan]━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━[/bold cyan]"
        )
        self.console.print("[bold yellow]結論[/bold yellow]")
        self.console.print(
            "[bold cyan]━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━[/bold cyan]\n"
        )

        data_fetch_improvement = result_no_cache["avg"] / result_cached["avg"]
        total_time_improvement = abs(result_full["time_1"] - result_full["time_2"])
        analysis_cache_improvement = (
            result_analysis_cache["time_1"] / result_analysis_cache["time_2"]
        )

        self.console.print(
            f"1. [cyan]データ取得のキャッシュ効果:[/cyan] {data_fetch_improvement:.2f}x 高速化"
        )
        self.console.print(
            f"2. [cyan]完全な分析での差異（データキャッシュのみ）:[/cyan] {total_time_improvement:.3f}秒 "
            f"({total_time_improvement / result_full['time_1'] * 100:.1f}%)"
        )
        self.console.print(
            f"3. [green]分析結果キャッシュの効果:[/green] {analysis_cache_improvement:.2f}x 高速化 "
            f"({result_analysis_cache['time_1']:.1f}秒 → {result_analysis_cache['time_2']:.1f}秒)"
        )
        self.console.print(
            f"   [yellow]use_latest_analysis=True: {result_analysis_cache['time_3']:.1f}秒 "
            f"(キャッシュを読まずに再分析、結果は保存)[/yellow]"
        )
        self.console.print(
            f"\n4. [yellow]処理時間の大部分（約{result_full['time_1'] - result_cached['avg']:.1f}秒）は "
            f"OpenAI API呼び出しです[/yellow]"
        )
        self.console.print(
            "   [green]✨ 分析結果キャッシュにより、2回目以降は劇的な高速化が実現されます！[/green]"
        )

    async def run_analysis(self) -> None:
        """
        キャッシュ効果の詳細分析を実行
        """

        # 1. データ取得のみ（キャッシュあり）
        self.console.print(
            "[bold green]■ フェーズ1: データ取得のみ（キャッシュあり）[/bold green]"
        )
        result_cached = await self.measure_data_fetch_only(use_cache=True)

        # 2. データ取得のみ（キャッシュなし）
        self.console.print(
            "\n[bold green]■ フェーズ2: データ取得のみ（キャッシュなし）[/bold green]"
        )
        result_no_cache = await self.measure_data_fetch_only(use_cache=False)

        # 3. 完全な分析処理
        self.console.print("\n[bold green]■ フェーズ3: 完全な分析処理[/bold green]")
        result_full = await self.measure_full_analysis()

        # 結果サマリー
        self.display_summary(
            result_cached=result_cached,
            result_no_cache=result_no_cache,
            result_full=result_full,
            result_analysis_cache={},  # 後で更新
        )

        # 4. 分析結果キャッシュの効果を測定
        self.console.print(
            "\n[bold green]■ フェーズ4: 分析結果キャッシュの効果[/bold green]"
        )
        result_analysis_cache = await self.measure_analysis_cache_effect()

        # 結論
        self.display_conclusion(
            result_cached=result_cached,
            result_no_cache=result_no_cache,
            result_full=result_full,
            result_analysis_cache=result_analysis_cache,
        )


@app.command()
def analyze() -> None:
    """
    キャッシュ効果の詳細分析を実行
    """

    console.print("\n[bold cyan]キャッシュ効果の詳細分析[/bold cyan]\n")

    patent_numbers = ["JP7748626", "JP7748671", "JP7748674"]
    claims = """
1. 車両用送風構造に関する発明であって、車両内の空気を効率的に循環させる機構を有する
2. 前記送風構造は、複数の吹き出し口を備え、各吹き出し口の風量を独立して制御可能である
3. 前記制御は、温度センサーからの信号に基づいて自動的に行われる
"""

    analyzer = CacheEffectAnalyzer(
        patent_numbers=patent_numbers,
        claims=claims,
    )
    asyncio.run(analyzer.run_analysis())


if __name__ == "__main__":
    app()
