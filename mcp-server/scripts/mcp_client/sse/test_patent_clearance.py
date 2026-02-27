#!/usr/bin/env python3
"""
テストスクリプト（SSE版）

- 特許クリアランス分析ツール (patent_clearance)
"""

import asyncio
import traceback

import typer
from mcp_sse_client import MCPSSEClient
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

app = typer.Typer(help="テストスクリプト - 特許クリアランス分析ツール（SSE版）")
console = Console()


def get_sample_invention_claims() -> str:
    """
    テスト用のサンプル発明請求項を生成する

    Returns:
        発明請求項のテキスト
    """
    return """【請求項1】
太陽光を受光する受光部と、
前記受光部で発生した電気エネルギーを蓄積する蓄電部と、
前記蓄電部から電力を出力する出力部と、
を備えることを特徴とするエネルギー変換装置。

【請求項2】
請求項1に記載のエネルギー変換装置において、
前記受光部は、多層構造の太陽電池セルを含むことを特徴とするエネルギー変換装置。

【請求項3】
請求項1または2に記載のエネルギー変換装置において、
前記蓄電部は、リチウムイオン電池を含むことを特徴とするエネルギー変換装置。"""


def get_sample_target_patent_numbers() -> list[str]:
    """
    テスト用のサンプル対象特許番号リストを生成する

    Returns:
        特許番号のリスト
    """
    return [
        "JP2021-123456",  # モックデータに存在
        "JP2020-987654",  # モックデータに存在
        "JP2019-555555",  # モックデータに存在
    ]


async def _run_test(
    base_url: str,
    temperature: float,
    skip_tool_check: bool,
    custom_claims: str | None = None,
    custom_patents: list[str] | None = None,
) -> None:
    """
    特許クリアランス分析ツールをテストする（内部実装）

    Args:
        base_url: MCPサーバーのURL
        temperature: 温度パラメータ
        skip_tool_check: ツール一覧チェックをスキップ
        custom_claims: カスタム請求項（Noneの場合はサンプルを使用）
        custom_patents: カスタム特許番号リスト（Noneの場合はサンプルを使用）
    """

    console.print(
        "🚀 特許クリアランス分析ツールのテスト開始（SSE版）", style="bold blue"
    )

    # MCPクライアントを初期化
    client = MCPSSEClient(base_url=base_url)
    sse_task = None

    try:
        # 1. SSE接続を開始（バックグラウンドで実行）
        console.print("\n📋 SSE接続を開始中...", style="bold")
        # クリアランス分析は時間がかかるため、タイムアウトを10分に設定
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
                    "name": "clearance-test-client-sse",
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

        # 5. 入力データを準備
        invention_claims = custom_claims or get_sample_invention_claims()
        target_patent_numbers = custom_patents or get_sample_target_patent_numbers()

        console.print("\n📝 入力データ:", style="bold cyan")
        console.print(f"   発明請求項: {len(invention_claims)} 文字")
        console.print(f"   対象特許数: {len(target_patent_numbers)} 件")
        console.print(f"   特許番号: {', '.join(target_patent_numbers)}")

        # 6. 特許クリアランス分析ツールを実行する
        console.print("\n📋 特許クリアランス分析ツールを実行中...", style="bold")
        console.print("   ⏳ Azure OpenAI APIを呼び出し中... (時間がかかります)")
        console.print("   ℹ️  SSEでは結果がSSE経由で配信されます", style="dim")

        await client.send_jsonrpc_message(
            "tools/call",
            {
                "name": "patent_clearance",
                "arguments": {
                    "invention_claims": invention_claims,
                    "target_patent_numbers": target_patent_numbers,
                    "temperature": temperature,
                },
            },
        )

        # 7. 結果の受信を待機
        console.print("\n⏳ 結果を待機中...", style="bold yellow")
        console.print(
            "   ℹ️  結果はSSEストリームで配信されます（上記のログを確認してください）",
            style="dim",
        )

        # 結果の受信を待つ（クリアランス分析用に待機時間を延長）
        await asyncio.sleep(20)
        console.print(
            "\n✅ テスト完了（結果は上記のSSEログで確認してください）",
            style="bold green",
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
    claims: str = typer.Option(
        None,
        "--claims",
        "-c",
        help="発明請求項のテキスト（指定しない場合はサンプルを使用）",
    ),
    patents: str = typer.Option(
        None,
        "--patents",
        "-p",
        help="対象特許番号（カンマ区切り、指定しない場合はサンプルを使用）",
    ),
    temperature: float = typer.Option(
        0.1,
        "--temperature",
        "-t",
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
    特許クリアランス分析ツールをテストする（SSE版）

    Args:
        url: MCPサーバーのURL
        claims: 発明請求項のテキスト
        patents: 対象特許番号（カンマ区切り）
        temperature: 温度パラメータ (0.0-2.0)
        skip_tool_check: ツール一覧チェックをスキップ

    Returns:
        None

    Examples:
        # デフォルト（サンプルデータ）でテスト
        $ python test_patent_clearance.py test

        # カスタム特許番号を指定
        $ python test_patent_clearance.py test --patents "JP2021-123456,JP2020-987654"

        # カスタム請求項を指定
        $ python test_patent_clearance.py test --claims "【請求項1】..."
    """
    try:
        custom_patents = patents.split(",") if patents else None
        asyncio.run(
            _run_test(url, temperature, skip_tool_check, claims, custom_patents)
        )
    except KeyboardInterrupt:
        console.print("\n👋 テスト中断", style="yellow")
        raise typer.Exit(0) from None


if __name__ == "__main__":
    app()
