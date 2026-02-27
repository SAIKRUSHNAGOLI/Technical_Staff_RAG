#!/usr/bin/env python3
"""
テストスクリプト（SSE版）

- 特許請求項抽出ツール (patent_claim_extract)
"""

import asyncio
import base64
import tempfile
import traceback
from pathlib import Path

import typer
from mcp_sse_client import MCPSSEClient
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

app = typer.Typer(help="テストスクリプト - 特許請求項抽出ツール（SSE版）")
console = Console()


def generate_sample_pdf() -> bytes:
    """
    テスト用のサンプルPDFを生成する

    Returns:
        PDFバイナリデータ
    """

    console.print("📄 サンプルPDFを生成中...", style="blue")

    # 一時ファイルを作成
    temp_pdf = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    # 日本語フォントの登録
    try:
        font_path = "/System/Library/Fonts/ヒラギノ角ゴシック W3.ttc"
        pdfmetrics.registerFont(TTFont("Japanese", font_path))
        font_name = "Japanese"
    except Exception:
        console.print(
            "⚠️  日本語フォントが見つからないため、デフォルトフォントを使用します",
            style="yellow",
        )
        font_name = "Helvetica"

    # PDFを作成
    c = canvas.Canvas(temp_pdf.name, pagesize=A4)
    c.setFont(font_name, 12)

    # サンプル特許請求項を記載
    y_position = 800
    lines = [
        "【請求項1】",
        "充電可能なバッテリーと、",
        "前記バッテリーに接続された充電回路[10]と、",
        "前記充電回路の動作を制御する制御部[20]と、",
        "を備える充電装置。",
        "",
        "【請求項2】",
        "請求項1に記載の充電装置であって、",
        "前記制御部[20]は、温度センサー[30]からの信号に基づいて",
        "充電電流を調整する、充電装置。",
        "",
        "【請求項3】",
        "請求項1または2に記載の充電装置であって、",
        "前記バッテリーの残量を表示する表示部[40]を更に備える、",
        "充電装置。",
    ]
    for line in lines:
        c.drawString(50, y_position, line)
        y_position -= 20

    c.save()

    # PDFバイナリを読み込む
    with open(temp_pdf.name, "rb") as f:
        pdf_binary = f.read()

    # 一時ファイルを削除
    Path(temp_pdf.name).unlink()

    console.print(f"✅ サンプルPDF生成完了 ({len(pdf_binary)} bytes)", style="green")
    return pdf_binary


async def _run_test(
    base_url: str,
    temperature: float,
    skip_tool_check: bool,
) -> None:
    """
    特許請求項抽出ツールをテストする（内部実装）

    Args:
        base_url: MCPサーバーのURL
        temperature: 温度パラメータ
        skip_tool_check: ツール一覧チェックをスキップ
    """

    console.print("🚀 特許請求項抽出ツールのテスト開始（SSE版）", style="bold blue")

    # MCPクライアントを初期化
    client = MCPSSEClient(base_url=base_url)
    sse_task = None
    try:
        # 1. SSE接続を開始（バックグラウンドで実行）
        console.print("\n📋 SSE接続を開始中...", style="bold")
        # 特許解析は時間がかかるため、タイムアウトを10分に設定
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
                "clientInfo": {"name": "patent-test-client-sse", "version": "1.0.0"},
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

        # 5. サンプルPDFを生成
        pdf_binary = generate_sample_pdf()
        pdf_base64 = base64.b64encode(pdf_binary).decode("utf-8")
        console.print(
            f"📦 Base64エンコード完了 ({len(pdf_base64)} chars)",
            style="cyan",
        )

        # 6. 特許請求項抽出ツールを実行する
        console.print("\n📋 特許請求項抽出ツールを実行中...", style="bold")
        console.print("   ⏳ Azure OpenAI APIを呼び出し中... (時間がかかります)")
        console.print("   ℹ️  SSEでは結果がSSE経由で配信されます", style="dim")

        await client.send_jsonrpc_message(
            "tools/call",
            {
                "name": "patent_claim_extract",
                "arguments": {
                    "pdf_content": pdf_base64,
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

        # 結果の受信を待つ
        await asyncio.sleep(15)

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
    特許請求項抽出ツールをテストする（SSE版）

    Args:
        url: MCPサーバーのURL
        temperature: 温度パラメータ (0.0-2.0)
        skip_tool_check: ツール一覧チェックをスキップ

    Returns:
        None
    """
    try:
        asyncio.run(_run_test(url, temperature, skip_tool_check))
    except KeyboardInterrupt:
        console.print("\n👋 テスト中断", style="yellow")
        raise typer.Exit(0) from None


if __name__ == "__main__":
    app()
