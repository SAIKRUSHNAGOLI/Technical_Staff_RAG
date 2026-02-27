#!/usr/bin/env python3
"""
テストスクリプト

- 特許請求項作成ツール (patent_claim_create)
"""

import asyncio
import json
import traceback

import typer
from mcp_http_client import MCPHTTPClient
from rich.console import Console

app = typer.Typer(help="テストスクリプト - 特許請求項作成ツール")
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
    特許請求項作成ツールをテストする（内部実装）

    Args:
        base_url: MCPサーバーのURL
        patent_numbers: 参考特許番号のリスト
        invention_description: 新規発明の説明
        invention_title: 発明の名称（オプション）
        temperature: 温度パラメータ
        skip_tool_check: ツール一覧チェックをスキップ
    """

    console.print("🚀 特許請求項作成ツールのテスト開始", style="bold blue")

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
                    (t for t in tools if t["name"] == "patent_claim_create"), None
                )
                if patent_tool:
                    console.print(
                        "✅ patent_claim_create ツールが登録されています",
                        style="green",
                    )
                    console.print(f"   説明: {patent_tool.get('description', 'N/A')}")
                else:
                    console.print(
                        "❌ patent_claim_create ツールが見つかりません", style="red"
                    )
                    console.print("\n📋 利用可能なツール:", style="yellow")
                    for tool in tools:
                        console.print(f"   - {tool['name']}", style="dim")
                    return

            await asyncio.sleep(1)

        # 4. リクエストパラメータを表示
        console.print("\n📦 リクエストパラメータ:", style="bold cyan")
        console.print(f"   特許番号: {', '.join(patent_numbers)}")
        console.print(f"   発明の説明: {invention_description[:100]}...")
        if invention_title:
            console.print(f"   発明の名称: {invention_title}")
        console.print(f"   温度: {temperature}")

        # 5. 特許請求項作成ツールを実行する
        console.print("\n📋 特許請求項作成ツールを実行中...", style="bold")
        console.print("   ⏳ 特許情報を取得してAzure OpenAI APIを呼び出し中...")
        console.print("   ⏳ (時間がかかります - 通常30秒～2分程度)")

        arguments = {
            "patent_numbers": patent_numbers,
            "invention_description": invention_description,
            "temperature": temperature,
        }
        if invention_title:
            arguments["invention_title"] = invention_title

        result = await client.send_jsonrpc_message(
            "tools/call",
            {
                "name": "patent_claim_create",
                "arguments": arguments,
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
                        console.print("\n📊 作成された請求項表:", style="bold cyan")
                        console.print_json(json.dumps(parsed, ensure_ascii=False))

                        # 統計情報を表示
                        title = parsed.get("title", "N/A")
                        claims = parsed.get("claims", [])
                        total_items = sum(
                            len(claim.get("claim_items", [])) for claim in claims
                        )
                        console.print(
                            "\n📈 統計情報:",
                            style="bold yellow",
                        )
                        console.print(f"   発明の名称: {title}")
                        console.print(f"   請求項数: {len(claims)} 件")
                        console.print(f"   構成要素数: {total_items} 件")
                        # 最初の請求項の概要を表示
                        if claims:
                            first_claim = claims[0]
                            console.print(
                                f"\n📄 請求項{first_claim.get('claim_number', '1')}の概要:",
                                style="bold magenta",
                            )
                            summary = first_claim.get("summary", "N/A")
                            console.print(f"   {summary}", style="dim")

                    except json.JSONDecodeError:
                        console.print(
                            f"⚠️  JSON解析エラー: {text_content}", style="yellow"
                        )
            else:
                console.print(
                    "⚠️  レスポンスにcontentが含まれていません", style="yellow"
                )
                console.print_json(json.dumps(result, ensure_ascii=False))
        else:
            console.print("❌ ツール実行に失敗しました", style="red")
            console.print_json(json.dumps(result, ensure_ascii=False))

    except Exception as e:
        console.print(f"❌ エラー: {e}", style="red")
        console.print(traceback.format_exc(), style="dim red")

    console.print("\n🏁 テスト完了", style="bold green")


@app.command()
def test(
    url: str = typer.Option(
        "http://ak-mcp-server:8000",
        "--url",
        "-u",
        help="MCPサーバーのURL（コンテナ名を使用）",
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
    特許請求項作成ツールをテストする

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
