#!/usr/bin/env python3
"""
動作確認スクリプト（特許請求項作成ツール）

Usage:
    python mcp-server/scripts/test_patent_claim_create.py \
        --patent-number JP2021-123456 \
        --patent-number JP2020-987654 \
        --invention-description "新規発明の説明"
"""

import asyncio
import os
import sys
from pathlib import Path

import httpx
import typer
from rich.console import Console
from rich.json import JSON
from rich.panel import Panel

# プロジェクトルートをパスに追加
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from app.decorators.access_control import private

app = typer.Typer(help="動作確認スクリプト（特許請求項作成ツール）")


@app.command()
def test(
    patent_numbers: list[str] = typer.Option(
        ...,
        "--patent-number",
        "-p",
        help="参考特許番号のリスト (複数指定可能)",
    ),
    invention_description: str = typer.Option(
        ...,
        "--invention-description",
        "-d",
        help="新規発明の説明",
    ),
    invention_title: str = typer.Option(
        None,
        "--invention-title",
        "-t",
        help="発明の名称（オプション）",
    ),
    temperature: float = typer.Option(
        0.1,
        "--temperature",
        help="温度パラメータ（0.0-2.0）",
    ),
    base_url: str = typer.Option(
        "http://localhost:8000",
        "--base-url",
        help="APIのベースURL",
    ),
) -> None:
    """
    特許請求項作成ツールをテストする
    """
    tester = PatentClaimCreateTester(
        patent_numbers=patent_numbers,
        invention_description=invention_description,
        invention_title=invention_title,
        temperature=temperature,
        base_url=base_url,
    )
    asyncio.run(tester.run())


class PatentClaimCreateTester:
    """
    テストクラス（特許請求項作成ツール）
    """

    def __init__(
        self,
        patent_numbers: list[str],
        invention_description: str,
        invention_title: str | None,
        temperature: float,
        base_url: str,
    ) -> None:
        """
        コンストラクタ

        Args:
            patent_numbers: 参考特許番号のリスト
            invention_description: 新規発明の説明
            invention_title: 発明の名称（オプション）
            temperature: 温度パラメータ
            base_url: APIのベースURL
        """
        self.console = Console()
        self.patent_numbers = patent_numbers
        self.invention_description = invention_description
        self.invention_title = invention_title
        self.temperature = temperature
        self.base_url = base_url

    async def run(self) -> None:
        """
        テストを実行する

        Returns:
            None
        """

        # リクエストデータを表示
        request_data = self._build_request_data()
        self._display_request_data(request_data)

        # エンドポイント情報を表示
        endpoint = f"{self.base_url}/mcp/patent/claim-create"
        self.console.print(f"\n[blue]エンドポイント:[/blue] {endpoint}")
        self.console.print("[blue]送信中...[/blue]\n")

        try:
            # リクエストを送信
            response = await self._send_request(endpoint, request_data)

            # レスポンスを処理・表示
            result = response.json()
            self._display_response(result)

            self.console.print("\n[bold green]✓ テスト成功！[/bold green]")
        except httpx.ConnectError:
            self._handle_connection_error()
        except httpx.TimeoutException:
            self._handle_timeout_error()
        except Exception as e:
            self._handle_general_error(e)

    @private
    def _build_request_data(self) -> dict:
        """
        リクエストデータを構築

        Returns:
            リクエストデータ
        """
        return {
            "patent_numbers": self.patent_numbers,
            "invention_description": self.invention_description,
            "invention_title": self.invention_title,
            "temperature": self.temperature,
        }

    @private
    def _display_request_data(self, request_data: dict):
        """
        リクエストデータを表示する

        Args:
            request_data: リクエストデータ
        """
        self.console.print(
            Panel(
                JSON.from_data(request_data, indent=2).text,
                title="リクエストデータ",
                border_style="blue",
            )
        )

    @private
    async def _send_request(
        self,
        endpoint: str,
        request_data: dict,
    ) -> httpx.Response:
        """
        APIリクエストを送信する

        Args:
            endpoint: エンドポイント
            request_data: リクエストデータ

        Returns:
            レスポンスデータ
        """

        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(endpoint, json=request_data)
            # ステータスコードをチェック
            if response.status_code == 200:
                self.console.print(
                    f"[green]✓ ステータスコード: {response.status_code}[/green]\n"
                )
            else:
                self.console.print(
                    f"[red]✗ ステータスコード: {response.status_code}[/red]\n"
                )
                self.console.print(f"[red]レスポンス: {response.text}[/red]")
                raise typer.Exit(code=os.EX_SOFTWARE)

            return response

    @private
    def _display_response(self, result: dict) -> None:
        """
        レスポンスデータを表示する

        Args:
            result: レスポンスデータ

        Returns:
            None
        """

        # 基本情報
        self.console.print(
            Panel(
                f"[bold]特許番号:[/bold] {result.get('patent_number', 'N/A')}\n"
                f"[bold]発明の名称:[/bold] {result.get('title', 'N/A')}\n"
                f"[bold]請求項数:[/bold] {len(result.get('claims', []))}",
                title="基本情報",
                border_style="green",
            )
        )

        # 概要
        if result.get("summary"):
            self.console.print(
                Panel(
                    result["summary"],
                    title="全体の概要",
                    border_style="blue",
                )
            )

        # 請求項を表示
        if result.get("claims"):
            self._display_claims(result["claims"])

        # 完全なレスポンスを表示
        self.console.print("\n[dim]完全なレスポンス（JSON）:[/dim]")
        self.console.print(JSON.from_data(result, indent=2))

    @private
    def _display_claims(self, claims: list[dict]) -> None:
        """
        請求項を表示する

        Args:
            claims: 請求項データ

        Returns:
            None
        """

        for claim in claims:
            claim_items_text = "\n".join(
                [
                    f"  {item['item_number']}: {item['description'][:100]}..."
                    if len(item["description"]) > 100
                    else f"  {item['item_number']}: {item['description']}"
                    for item in claim.get("claim_items", [])
                ]
            )

            self.console.print(
                Panel(
                    f"[bold]請求項番号:[/bold] {claim['claim_number']}\n\n"
                    f"[bold]構成要素:[/bold]\n{claim_items_text}\n\n"
                    f"[bold]概要:[/bold] {claim.get('summary', 'N/A')}",
                    title=f"請求項 {claim['claim_number']}",
                    border_style="yellow",
                )
            )

    @private
    def _handle_connection_error(self) -> None:
        """
        接続エラーをハンドリングする

        Returns:
            None
        """

        self.console.print("[bold red]✗ サーバーに接続できません[/bold red]")
        self.console.print(
            "[yellow]ヒント: サーバーが起動しているか確認してください[/yellow]"
        )
        self.console.print(f"[yellow]       {self.base_url}[/yellow]")
        raise typer.Exit(code=os.EX_UNAVAILABLE) from None

    @private
    def _handle_timeout_error(self) -> None:
        """
        タイムアウトエラーをハンドリングする

        Returns:
            None
        """

        self.console.print("[bold red]✗ タイムアウトしました[/bold red]")
        self.console.print("[yellow]ヒント: 処理に時間がかかりすぎています[/yellow]")
        raise typer.Exit(code=os.EX_UNAVAILABLE) from None

    @private
    def _handle_general_error(self, e: Exception) -> None:
        """
        一般的なエラーをハンドリングする

        Returns:
            None
        """

        self.console.print("\n[bold red]エラーが発生しました:[/bold red]")
        self.console.print(f"[red]{type(e).__name__}: {str(e)}[/red]")
        raise typer.Exit(code=os.EX_SOFTWARE) from None


if __name__ == "__main__":
    app()
