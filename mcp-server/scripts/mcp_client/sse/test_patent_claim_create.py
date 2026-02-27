#!/usr/bin/env python3
"""
テストスクリプト（SSE版）

- 特許請求項作成ツール (patent_claim_create)
"""

import asyncio
import traceback

import typer
from mcp_sse_client import MCPSSEClient
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

app = typer.Typer(help="テストスクリプト - 特許請求項作成ツール（SSE版）")
console = Console()


async def _run_test(
    base_url: str,
    patent_numbers: list[str],
    invention_description: str,
    invention_title: str | None,
    temperature: float,
    skip_tool_check: bool,
) -> None:
    """
    特許請求項作成ツールをテストする

    Args:
        base_url: MCPサーバーのURL
        patent_numbers: 参考特許番号のリスト
        invention_description: 新規発明の説明
        invention_title: 発明の名称（オプション）
        temperature: 温度パラメータ
        skip_tool_check: ツール一覧チェックをスキップ
    """

    console.print("🚀 特許請求項作成ツールのテスト開始（SSE版）", style="bold blue")

    # MCPクライアントを初期化
    client = MCPSSEClient(base_url=base_url)
    sse_task = None

    try:
        # 1. SSE接続を開始（バックグラウンドで実行）
        console.print("\n📋 SSE接続を開始中...", style="bold")
        # 請求項作成は時間がかかるため、タイムアウトを10分に設定
        sse_task = asyncio.create_task(
            client._run_sse_connection(timeout_seconds=600.0)
        )

        # セッションIDの取得を待機
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task("SSE接続中...", total=None)
            # セッションIDが取得されるまで待機
            for i in range(30):  # 最大30秒待機
                if client._session_id:
                    progress.update(task, description="✅ セッションID取得完了")
                    break
                await asyncio.sleep(1)
                progress.update(task, description=f"SSE接続中... ({i + 1}s)")

        if not client._session_id:
            console.print("❌ セッションIDの取得に失敗", style="red")
            return

        await asyncio.sleep(2)

        # 2. 初期化
        console.print("\n📋 MCPサーバーを初期化中...", style="bold")
        await client.send_jsonrpc_message(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {
                    "name": "patent-claim-create-test-client-sse",
                    "version": "1.0.0",
                },
            },
        )
        await asyncio.sleep(2)

        # 3. initialized通知
        console.print("\n📋 initialized通知を送信中...", style="bold")
        await client.send_notification("notifications/initialized", {})
        await asyncio.sleep(1)

        # 4. ツール一覧を取得して当該ツールが登録されているか確認
        if not skip_tool_check:
            console.print("\n📋 ツール一覧を取得中...", style="bold")
            console.print("   ℹ️  SSEではツール一覧がSSE経由で配信されます", style="dim")
            await client.send_jsonrpc_message("tools/list", {})
            await asyncio.sleep(3)

        # 5. リクエストパラメータを表示
        console.print("\n📦 リクエストパラメータ:", style="bold cyan")
        console.print(f"   特許番号: {', '.join(patent_numbers)}")
        console.print(f"   発明の説明: {invention_description[:100]}...")
        if invention_title:
            console.print(f"   発明の名称: {invention_title}")
        console.print(f"   温度: {temperature}")

        # 6. 特許請求項作成ツールを実行する
        console.print("\n📋 特許請求項作成ツールを実行中...", style="bold")
        console.print("   ⏳ 特許情報を取得してAzure OpenAI APIを呼び出し中...")
        console.print("   ⏳ (時間がかかります - 通常30秒～2分程度)")
        console.print("   ℹ️  SSEでは結果がSSE経由で配信されます", style="dim")

        arguments = {
            "patent_numbers": patent_numbers,
            "invention_description": invention_description,
            "temperature": temperature,
        }
        if invention_title:
            arguments["invention_title"] = invention_title

        await client.send_jsonrpc_message(
            "tools/call",
            {
                "name": "patent_claim_create",
                "arguments": arguments,
            },
        )

        # 7. 結果の受信を待機
        console.print("\n⏳ 結果を待機中...", style="bold yellow")
        console.print(
            "   ℹ️  結果はSSEストリームで配信されます（上記のログを確認してください）",
            style="dim",
        )

        # 結果の受信を待つ（請求項作成用に待機時間を延長）
        await asyncio.sleep(30)

        console.print(
            "\n✅ テスト完了（結果は上記のSSEログで確認してください）",
            style="bold green",
        )
        console.print(
            "\n💡 ヒント: SSEログに含まれるJSON形式の請求項データを確認できます",
            style="dim",
        )
    except KeyboardInterrupt:
        console.print("\n👋 テスト中断", style="yellow")
    except Exception as e:
        console.print(f"❌ エラー: {e}", style="red")
        console.print(traceback.format_exc(), style="dim red")
    finally:
        # SSEタスクをキャンセル
        if sse_task and not sse_task.done():
            sse_task.cancel()
            try:
                await sse_task
            except asyncio.CancelledError:
                pass

    console.print("\n🏁 テスト完了", style="bold green")


@app.command()
def test(
    url: str = typer.Option(
        "http://localhost:8020",
        "--url",
        "-u",
        help="MCPサーバーのURL",
    ),
    patent_numbers: list[str] = typer.Option(
        ...,
        "--patent-number",
        "-p",
        help="参考特許番号（複数指定可能）",
    ),
    invention_description: str = typer.Option(
        ...,
        "--description",
        "-d",
        help="新規発明の説明",
    ),
    invention_title: str | None = typer.Option(
        None,
        "--title",
        "-t",
        help="発明の名称（オプション）",
    ),
    temperature: float = typer.Option(
        0.1,
        "--temperature",
        help="温度パラメータ (0.0-2.0)",
        min=0.0,
        max=2.0,
    ),
    skip_tool_check: bool = typer.Option(
        False,
        "--skip-tool-check",
        help="ツール一覧のチェックをスキップ",
    ),
) -> None:
    """
    特許請求項作成ツールをテストする（SSE版）

    Args:
        url: MCPサーバーのURL
        patent_numbers: 参考特許番号のリスト
        invention_description: 新規発明の説明
        invention_title: 発明の名称（オプション）
        temperature: 温度パラメータ (0.0-2.0)
        skip_tool_check: ツール一覧チェックをスキップ

    Returns:
        None

    Example:
        python test_patent_claim_create.py \\
            -p JP2021-123456 -p US10123456 \\
            -d "本発明は、AIを活用した特許分析システムに関する。" \\
            -t "AI特許分析システム"
    """
    try:
        asyncio.run(
            _run_test(
                url,
                patent_numbers,
                invention_description,
                invention_title,
                temperature,
                skip_tool_check,
            )
        )
    except KeyboardInterrupt:
        console.print("\n👋 テスト中断", style="yellow")
        raise typer.Exit(0) from None


if __name__ == "__main__":
    app()
