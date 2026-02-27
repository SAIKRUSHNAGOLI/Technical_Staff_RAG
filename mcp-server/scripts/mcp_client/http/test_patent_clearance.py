#!/usr/bin/env python3
"""
テストスクリプト

- 特許クリアランス分析ツール (patent_clearance)
"""

import asyncio
import json
import traceback

import typer
from mcp_http_client import MCPHTTPClient
from rich.console import Console
from rich.table import Table

app = typer.Typer(help="テストスクリプト - 特許クリアランス分析ツール")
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


def display_items_table(items: list[dict]) -> None:
    """
    items(JSON) をRichテーブルとして表示する

    Args:
        items: クリアランス対比表項目リスト
    """
    table = Table(
        title="特許クリアランス分析結果", show_header=True, header_style="bold cyan"
    )

    # カラムを追加
    table.add_column("特許番号", overflow="fold")
    table.add_column("特許名", overflow="fold")
    table.add_column("一致可能性", justify="right", style="magenta")
    table.add_column("要約", overflow="fold")
    table.add_column("対比表UUID", style="dim", overflow="fold")
    table.add_column("Google Patents URL", style="blue underline", overflow="fold")

    # データ行
    for it in items:
        score = int(it.get("infringement_score", 0))
        if score >= 80:
            row_style = "red bold"
        elif score >= 60:
            row_style = "red"
        elif score >= 40:
            row_style = "yellow"
        else:
            row_style = "green"

        # 対比表UUIDを取得（各itemのcomparison_tablesから取得）
        comparison_uuid = ""
        comparison_tables = it.get("comparison_tables", [])
        if comparison_tables:
            comparison_uuid = comparison_tables[0].get("comparison_id", "")

        table.add_row(
            it.get("patent_number", ""),
            it.get("patent_title", ""),
            str(score),
            it.get("summary", ""),
            comparison_uuid,
            it.get("google_patents_url", ""),
            style=row_style,
        )

    console.print("\n")
    console.print(table)


def display_claim_details(items: list[dict]) -> None:
    """
    対比表の詳細（請求項ごとの評価と構成要件ごとの詳細）を表示する

    Args:
        items: クリアランス対比表項目リスト
    """

    for item_idx, item in enumerate(items, 1):
        patent_number = item.get("patent_number", "N/A")
        patent_title = item.get("patent_title", "N/A")

        console.print(
            f"\n[bold cyan]━━━ 特許{item_idx}: {patent_number} - {patent_title} ━━━[/bold cyan]"
        )

        comparison_tables = item.get("comparison_tables", [])
        for comp_table in comparison_tables:
            claim_details = comp_table.get("claim_details", [])

            if not claim_details:
                console.print("  [dim]（請求項詳細なし）[/dim]")
                continue

            for claim in claim_details:
                claim_item = claim.get("claim_item", "N/A")
                match_score = claim.get("match_score", 0)
                product_match = claim.get("product_match", "N/A")

                # スコアに応じた色分け
                if match_score >= 70:
                    score_style = "red bold"
                elif match_score > 0:
                    score_style = "yellow"
                else:
                    score_style = "green"

                console.print(
                    f"\n  [bold]{claim_item}[/bold] - "
                    f"[{score_style}]スコア: {match_score}[/{score_style}] - "
                    f"判定: {product_match}"
                )

                # 請求項レベルの製品特徴評価を表示
                feature_evaluations = claim.get("feature_evaluations", [])
                if feature_evaluations:
                    console.print(
                        f"  [bold green]🎯 製品特徴のカテゴリ別評価（{len(feature_evaluations)}カテゴリ）:[/bold green]"
                    )
                    for feat in feature_evaluations:
                        category = feat.get("category", "N/A")
                        feat_score = feat.get("match_score", 0)
                        eval_points = feat.get("evaluation_points", [])
                        feat_rationale = feat.get("rationale", "N/A")

                        # スコアの色分け
                        if feat_score >= 70:
                            feat_style = "red bold"
                        elif feat_score > 0:
                            feat_style = "yellow"
                        else:
                            feat_style = "green"

                        console.print(
                            f"\n    [{feat_style}]▸ {category}（スコア: {feat_score}）[/{feat_style}]"
                        )
                        if eval_points:
                            for point in eval_points:
                                console.print(f"      ・{point}")

                        console.print(
                            f"      💡 根拠: {feat_rationale[:100]}{'...' if len(feat_rationale) > 100 else ''}"
                        )

                # 構成要件ごとの詳細評価を表示
                claim_item_details = claim.get("claim_item_details", [])
                if claim_item_details:
                    console.print(
                        f"  [bold magenta]📋 構成要件ごとの詳細評価（{len(claim_item_details)}件）:[/bold magenta]"
                    )

                    # 構成要件を1件ずつ詳細に表示
                    for idx, detail in enumerate(claim_item_details, 1):
                        item_num = detail.get("item_number", "N/A")
                        item_score = detail.get("match_score", 0)
                        item_desc = detail.get("item_description", "N/A")
                        matched_features = detail.get("matched_features", "N/A")
                        rationale = detail.get("rationale", "N/A")

                        # スコアから記号とステータスを生成
                        if item_score == 100:
                            symbol = "○"
                            symbol_style = "red bold"
                            status = "完全一致"
                        elif item_score >= 70:
                            symbol = f"△{item_score}%"
                            symbol_style = "red"
                            status = "高い部分一致"
                        elif item_score > 0:
                            symbol = f"△{item_score}%"
                            symbol_style = "yellow"
                            status = "部分一致"
                        else:
                            symbol = "✕"
                            symbol_style = "green"
                            status = "類似性なし"

                        console.print(
                            f"\n  [{symbol_style}]{idx}. [{symbol}] {status}[/{symbol_style}] "
                            f"(構成要件{item_num}, スコア: {item_score})"
                        )
                        console.print(f"     📝 説明: {item_desc}")
                        console.print(f"     ✓ 一致した特徴: {matched_features}")
                        console.print(
                            f"     💡 判定理由: {rationale[:120]}{'...' if len(rationale) > 120 else ''}"
                        )

                        # 構成要件レベルの製品特徴評価を表示
                        item_feature_evals = detail.get("feature_evaluations", [])
                        if item_feature_evals:
                            console.print(
                                f"     [cyan]🔍 製品特徴評価（{len(item_feature_evals)}カテゴリ）:[/cyan]"
                            )
                            for item_feat in item_feature_evals:
                                item_category = item_feat.get("category", "N/A")
                                item_feat_score = item_feat.get("match_score", 0)
                                item_eval_points = item_feat.get(
                                    "evaluation_points", []
                                )
                                item_feat_rationale = item_feat.get("rationale", "N/A")

                                # スコアの色分け
                                if item_feat_score >= 70:
                                    item_feat_style = "red bold"
                                elif item_feat_score > 0:
                                    item_feat_style = "yellow"
                                else:
                                    item_feat_style = "dim"

                                console.print(
                                    f"        [{item_feat_style}]▸ {item_category}: {item_feat_score}点[/{item_feat_style}]"
                                )
                                # 評価ポイント表示
                                if item_eval_points:
                                    for point in item_eval_points:
                                        console.print(f"          ・{point}")
                                # 根拠表示
                                if item_feat_rationale and item_feat_rationale != "N/A":
                                    console.print(
                                        f"          💡 {item_feat_rationale[:80]}{'...' if len(item_feat_rationale) > 80 else ''}"
                                    )


async def _run_test(
    base_url: str,
    temperature: float,
    skip_tool_check: bool,
    custom_claims: str | None = None,
    custom_patents: list[str] | None = None,
) -> None:
    """
    特許クリアランス分析ツールをテストする

    Args:
        base_url: MCPサーバーのURL
        temperature: 温度パラメータ
        skip_tool_check: ツール一覧チェックをスキップ
        custom_claims: カスタム請求項（Noneの場合はサンプルを使用）
        custom_patents: カスタム特許番号リスト（Noneの場合はサンプルを使用）
        dump_json: JSONレスポンス全体を表示
    """

    console.print("🚀 特許クリアランス分析ツールのテスト開始", style="bold blue")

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
                "clientInfo": {"name": "clearance-test-client", "version": "1.0.0"},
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
                clearance_tool = next(
                    (t for t in tools if t["name"] == "patent_clearance"), None
                )
                if clearance_tool:
                    console.print(
                        "✅ patent_clearance ツールが登録されています",
                        style="green",
                    )
                    console.print(
                        f"   説明: {clearance_tool.get('description', 'N/A')}"
                    )
                else:
                    console.print(
                        "❌ patent_clearance ツールが見つかりません", style="red"
                    )
                    return

            await asyncio.sleep(1)

        # 4. 入力データを準備
        invention_claims = custom_claims or get_sample_invention_claims()
        target_patent_numbers = custom_patents or get_sample_target_patent_numbers()

        console.print("\n📝 入力データ:", style="bold cyan")
        console.print(f"   発明請求項: {len(invention_claims)} 文字")
        console.print(f"   対象特許数: {len(target_patent_numbers)} 件")
        console.print(f"   特許番号: {', '.join(target_patent_numbers)}")

        # 5. 特許クリアランス分析ツールを実行する
        console.print("\n📋 特許クリアランス分析ツールを実行中...", style="bold")
        console.print("   ⏳ Azure OpenAI APIを呼び出し中... (時間がかかります)")

        result = await client.send_jsonrpc_message(
            "tools/call",
            {
                "name": "patent_clearance",
                "arguments": {
                    "invention_claims": invention_claims,
                    "target_patent_numbers": target_patent_numbers,
                    "temperature": temperature,
                },
            },
            3,
        )

        # 6. 結果を検証
        if result and "result" in result:
            console.print("\n✅ ツール実行成功!", style="bold green")

            # contentフィールドを解析（json優先→textをJSON.parse）
            content = result["result"].get("content", [])
            if content and len(content) > 0:
                parsed = None
                if isinstance(content[0], dict) and "json" in content[0]:
                    parsed = content[0].get("json")
                if parsed is None:
                    text_content = content[0].get("text", "")
                    if text_content:
                        try:
                            parsed = json.loads(text_content)
                        except json.JSONDecodeError:
                            console.print(
                                f"⚠️  JSON解析エラー: {text_content}", style="yellow"
                            )
                            parsed = None

                if parsed is not None:
                    # 統計情報を表示
                    total_patents = parsed.get("total_patents", 0)
                    high_risk_count = parsed.get("high_risk_count", 0)

                    console.print("\n📊 分析結果サマリー:", style="bold cyan")
                    console.print(f"   分析特許数: {total_patents} 件")
                    console.print(
                        f"   高一致性特許: {high_risk_count} 件 (スコア70以上)",
                        style="red bold",
                    )

                    # itemsテーブルを表示
                    items = parsed.get("items", [])
                    if items:
                        display_items_table(items)
                        # 対比表の詳細（構成要件ごとの評価）を表示
                        display_claim_details(items)
                    else:
                        console.print("⚠️  items が空です", style="yellow")
        else:
            console.print("❌ ツール実行に失敗しました", style="red")
            if result:
                console.print(
                    f"レスポンス: {json.dumps(result, ensure_ascii=False, indent=2)}"
                )

    except Exception as e:
        console.print(f"❌ エラー: {e}", style="red")
        console.print(traceback.format_exc(), style="dim red")

    console.print("\n🏁 テスト完了", style="bold green")


@app.command(help="特許クリアランス分析ツールをテストする")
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
    特許クリアランス分析ツールをテストする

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
