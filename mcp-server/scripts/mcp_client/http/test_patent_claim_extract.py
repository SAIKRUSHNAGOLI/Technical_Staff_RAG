#!/usr/bin/env python3
"""
テストスクリプト

- 特許請求項抽出ツール (patent_claim_extract)
"""

import asyncio
import base64
import json
import tempfile
import traceback
from pathlib import Path

import typer
from mcp_http_client import MCPHTTPClient
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from rich.console import Console

app = typer.Typer(help="テストスクリプト - 特許請求項抽出ツール")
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
    pdf_path: Path | None = None,
) -> None:
    """
    特許請求項抽出ツールをテストする（内部実装）

    Args:
        base_url: MCPサーバーのURL
        temperature: 温度パラメータ
        skip_tool_check: ツール一覧チェックをスキップ
        pdf_path: PDFファイルのパス（Noneの場合はサンプルPDFを生成）
    """

    console.print("🚀 特許請求項抽出ツールのテスト開始", style="bold blue")

    try:
        # MCPクライアントを初期化
        client = MCPHTTPClient(base_url=base_url)

        # 1. 初期化
        console.print("\n📋 MCPサーバーを初期化中...", style="bold")
        init_result = await client.send_jsonrpc_message(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "patent-test-client", "version": "1.0.0"},
            },
        )
        if not init_result:
            console.print("❌ 初期化に失敗", style="red")
            return

        # 2. initialized通知
        console.print("\n📋 initialized通知を送信中...", style="bold")
        await client.send_notification("notifications/initialized", {})
        await asyncio.sleep(1)

        # 3. ツール一覧を取得して当該ツールが登録されているか確認
        if not skip_tool_check:
            console.print("\n📋 ツール一覧を取得中...", style="bold")
            tools_result = await client.send_jsonrpc_message("tools/list", {}, 2)
            if tools_result and "result" in tools_result:
                tools = tools_result["result"].get("tools", [])
                patent_tool = next(
                    (t for t in tools if t["name"] == "patent_claim_extract"), None
                )
                if patent_tool:
                    console.print(
                        "✅ patent_claim_extract ツールが登録されています",
                        style="green",
                    )
                    console.print(f"   説明: {patent_tool.get('description', 'N/A')}")
                else:
                    console.print(
                        "❌ patent_claim_extract ツールが見つかりません", style="red"
                    )
                    return

            await asyncio.sleep(1)

        # 4. PDFを読み込み
        if pdf_path:
            console.print(f"📄 PDFファイルを読み込み中: {pdf_path}", style="blue")
            with open(pdf_path, "rb") as f:
                pdf_binary = f.read()
            console.print(f"✅ 読み込み完了 ({len(pdf_binary):,} bytes)", style="cyan")
        else:
            pdf_binary = generate_sample_pdf()

        pdf_base64 = base64.b64encode(pdf_binary).decode("utf-8")
        console.print(
            f"📦 Base64エンコード完了 ({len(pdf_base64)} chars)", style="cyan"
        )

        # 5. 特許請求項抽出ツールを実行する
        console.print("\n📋 特許請求項抽出ツールを実行中...", style="bold")
        console.print("   ⏳ Azure OpenAI APIを呼び出し中... (時間がかかります)")

        result = await client.send_jsonrpc_message(
            "tools/call",
            {
                "name": "patent_claim_extract",
                "arguments": {
                    "pdf_content": pdf_base64,
                    "temperature": temperature,
                },
            },
            3,
        )

        # 6. 結果を検証
        if result and "result" in result:
            console.print("\n✅ ツール実行成功!", style="bold green")

            # contentフィールドを解析
            content = result["result"].get("content", [])
            if content and len(content) > 0:
                text_content = content[0].get("text", "")
                if text_content:
                    try:
                        parsed = json.loads(text_content)
                        console.print("\n📊 抽出された請求項表:", style="bold cyan")
                        console.print_json(json.dumps(parsed, ensure_ascii=False))

                        # 統計情報を表示
                        claims = parsed.get("claims", [])
                        total_items = sum(
                            len(claim.get("claim_items", [])) for claim in claims
                        )

                        # 画像の統計情報を集計
                        total_claim_images = 0
                        total_item_images = 0
                        image_details = []

                        for claim in claims:
                            # 請求項レベルの画像
                            claim_images = claim.get("images", [])
                            total_claim_images += len(claim_images)
                            for img in claim_images:
                                image_details.append(
                                    {
                                        "claim": claim.get("claim_number"),
                                        "item": None,
                                        "tag": img.get("reference_tag"),
                                        "format": img.get("image_format"),
                                        "size": f"{img.get('width', 0):.0f}x{img.get('height', 0):.0f}",
                                        "page": img.get("page_number"),
                                        "data_size": len(img.get("image_data", "")),
                                    }
                                )

                            # 構成要素レベルの画像
                            for item in claim.get("claim_items", []):
                                item_images = item.get("images", [])
                                total_item_images += len(item_images)
                                for img in item_images:
                                    image_details.append(
                                        {
                                            "claim": claim.get("claim_number"),
                                            "item": item.get("item_number"),
                                            "tag": img.get("reference_tag"),
                                            "format": img.get("image_format"),
                                            "size": f"{img.get('width', 0):.0f}x{img.get('height', 0):.0f}",
                                            "page": img.get("page_number"),
                                            "data_size": len(img.get("image_data", "")),
                                        }
                                    )

                        console.print(
                            f"\n📈 統計: {len(claims)} 件の請求項, {total_items} 件の構成要素を抽出",
                            style="bold yellow",
                        )

                        # 画像の統計情報を表示
                        total_images = total_claim_images + total_item_images
                        if total_images > 0:
                            console.print(
                                f"🖼️  画像: {total_images} 件（請求項レベル: {total_claim_images}, 構成要素レベル: {total_item_images}）",
                                style="bold yellow",
                            )
                            console.print("\n🖼️  画像詳細:", style="bold cyan")
                            for detail in image_details:
                                claim_info = f"請求項{detail['claim']}"
                                if detail["item"]:
                                    claim_info += f" - 構成要素{detail['item']}"
                                console.print(
                                    f"  • {claim_info}: {detail['tag']} ({detail['format']}, {detail['size']}px, ページ{detail['page']}, {detail['data_size']:,} bytes)",
                                    style="dim",
                                )
                        else:
                            console.print(
                                "🖼️  画像: 抽出された画像なし",
                                style="bold yellow",
                            )
                    except json.JSONDecodeError:
                        console.print(
                            f"⚠️  JSON解析エラー: {text_content}", style="yellow"
                        )
        else:
            console.print("❌ ツール実行に失敗しました", style="red")

    except Exception as e:
        console.print(f"❌ エラー: {e}", style="red")
        console.print(traceback.format_exc(), style="dim red")

    console.print("\n🏁 テスト完了", style="bold green")


@app.command()
def test(
    url: str = typer.Option(
        "http://localhost:8020",
        "--url",
        "-u",
        help="MCPサーバーのURL",
    ),
    pdf_path: str = typer.Option(
        None,
        "--pdf-path",
        "-p",
        help="PDFファイルのパス（指定しない場合はサンプルPDFを生成）",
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
    特許請求項抽出ツールをテストする

    Args:
        url: MCPサーバーのURL
        pdf_path: PDFファイルのパス（Noneの場合はサンプルPDFを生成）
        temperature: 温度パラメータ (0.0-2.0)
        skip_tool_check: ツール一覧チェックをスキップ

    Returns:
        None
    """
    try:
        pdf_path_obj = Path(pdf_path) if pdf_path else None
        asyncio.run(_run_test(url, temperature, skip_tool_check, pdf_path_obj))
    except KeyboardInterrupt:
        console.print("\n👋 テスト中断", style="yellow")
        raise typer.Exit(0) from None


if __name__ == "__main__":
    app()
