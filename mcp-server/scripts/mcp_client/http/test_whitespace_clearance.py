#!/usr/bin/env python3
"""
テストスクリプト

- 特許ホワイトスペース / クリアランス統合フロー
  (whitespace_search → whitespace_clearance)
"""

import asyncio
import json
import traceback

import typer
from mcp_http_client import MCPHTTPClient
from rich.console import Console
from rich.table import Table

app = typer.Typer(help="テストスクリプト - ホワイトスペース / クリアランス統合フロー")
console = Console()


def get_sample_provisional_claims() -> list[str]:
    """
    テスト用のサンプル仮請求項を生成する

    Returns:
        仮請求項のリスト
    """
    return [
        """機能性材料を含む組成物であって、
前記機能性材料は、フレーク状の支持体と、前記支持体上に形成された金属酸化物層とを含み、
前記金属酸化物層は、Fe3O4またはFeTiO3を含み、
前記組成物は、暗色または黒色を呈し、かつ赤外線反射性を有することを特徴とする組成物。""",
        """請求項1に記載の組成物において、
前記支持体は、Al2O3またはSiO2から形成されることを特徴とする組成物。""",
        """請求項1または2に記載の組成物において、
前記組成物は、カーボンブラックまたはペリレンブラック顔料を含まないことを特徴とする組成物。""",
    ]


def display_search_results_table(results: list[dict]) -> None:
    """
    検索結果（JSON）をRichテーブルとして表示する

    Args:
        results: 類似特許リスト
    """
    table = Table(
        title="ホワイトスペース検索結果",
        show_header=True,
        header_style="bold cyan",
    )

    # カラムを追加
    table.add_column("No.", justify="right", style="cyan", width=4)
    table.add_column("特許番号", overflow="fold", width=20)
    table.add_column("タイトル", overflow="fold", width=40)
    table.add_column("テキスト類似度", justify="right", style="magenta", width=14)

    # データ行
    for idx, item in enumerate(results[:10], start=1):  # 上位10件のみ表示
        score = float(item.get("similarity_score", 0.0))
        if score >= 0.8:
            row_style = "red bold"
        elif score >= 0.6:
            row_style = "yellow"
        else:
            row_style = "green"

        table.add_row(
            str(idx),
            item.get("patent_number", ""),
            item.get("title", "")[:60],  # タイトルは60文字まで
            f"{score:.4f}",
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

                # スコアに応じた色分け（新規性評価では低いほど良い）
                if match_score >= 70:
                    score_style = "red bold"
                elif match_score > 0:
                    score_style = "yellow"
                else:
                    score_style = "green bold"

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

                        # スコアから記号とステータスを生成（新規性評価）
                        if item_score == 100:
                            symbol = "○"
                            symbol_style = "red bold"
                            status = "完全類似（新規性なし）"
                        elif item_score >= 70:
                            symbol = f"△{item_score}%"
                            symbol_style = "red"
                            status = "高い類似度"
                        elif item_score > 0:
                            symbol = f"△{item_score}%"
                            symbol_style = "yellow"
                            status = "部分類似"
                        else:
                            symbol = "✕"
                            symbol_style = "green bold"
                            status = "相違（新規性あり）"

                        console.print(
                            f"\n  [{symbol_style}]{idx}. [{symbol}] {status}[/{symbol_style}] "
                            f"(構成要件{item_num}, スコア: {item_score})"
                        )
                        console.print(f"     📝 説明: {item_desc}")
                        console.print(f"     ✓ 類似特徴: {matched_features}")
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


def display_clearance_results_table(items: list[dict]) -> None:
    """
    クリアランス結果（JSON）をRichテーブルとして表示する

    Args:
        items: クリアランス対比表項目リスト
    """
    table = Table(
        title="クリアランス分析結果", show_header=True, header_style="bold cyan"
    )

    # カラムを追加
    table.add_column("特許番号", overflow="fold")
    table.add_column("特許名", overflow="fold")
    table.add_column("新規性スコア", justify="right", style="magenta")
    table.add_column("要約", overflow="fold")
    table.add_column("Google Patents URL", style="blue underline", overflow="fold")

    # データ行
    for it in items:
        score = int(it.get("novelty_score", 0))
        if score >= 80:
            row_style = "green bold"
        elif score >= 60:
            row_style = "green"
        elif score >= 40:
            row_style = "yellow"
        else:
            row_style = "red"

        table.add_row(
            it.get("patent_number", ""),
            it.get("patent_title", "")[:60],  # タイトルは60文字まで
            str(score),
            it.get("summary", "")[:100],  # 要約は100文字まで
            it.get("google_patents_url", ""),
            style=row_style,
        )

    console.print("\n")
    console.print(table)


async def _run_test(
    base_url: str,
    temperature: float,
    skip_tool_check: bool,
    top: int = 10,
    enable_reranking: bool = False,
    custom_claims: list[str] | None = None,
) -> None:
    """
    ホワイトスペース探索→クリアランスの統合フローをテストする（内部実装）

    Args:
        base_url: MCPサーバーのURL
        temperature: 温度パラメータ
        skip_tool_check: ツール一覧チェックをスキップ
        top: ホワイトスペース検索の取得件数
        enable_reranking: LLM再ランキングを有効化
        custom_claims: カスタム仮請求項（Noneの場合はサンプルを使用）
    """

    console.print(
        "🚀 ホワイトスペース / クリアランス統合フローのテスト開始",
        style="bold blue",
    )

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
                "clientInfo": {
                    "name": "whitespace-clearance-test-client",
                    "version": "1.0.0",
                },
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
                whitespace_search_tool = next(
                    (t for t in tools if t["name"] == "whitespace_search"), None
                )
                whitespace_clearance_tool = next(
                    (t for t in tools if t["name"] == "whitespace_clearance"), None
                )

                if whitespace_search_tool:
                    console.print(
                        "✅ whitespace_search ツールが登録されています",
                        style="green",
                    )
                else:
                    console.print(
                        "❌ whitespace_search ツールが見つかりません", style="red"
                    )
                    return

                if whitespace_clearance_tool:
                    console.print(
                        "✅ whitespace_clearance ツールが登録されています",
                        style="green",
                    )
                else:
                    console.print(
                        "❌ whitespace_clearance ツールが見つかりません", style="red"
                    )
                    return

            await asyncio.sleep(1)

        # 4. 入力データを準備
        provisional_claims = custom_claims or get_sample_provisional_claims()

        console.print("\n📝 入力データ:", style="bold cyan")
        console.print(f"   仮請求項数: {len(provisional_claims)} 件")
        for idx, claim in enumerate(provisional_claims, 1):
            console.print(f"   [{idx}] {claim[:80]}...", style="dim")

        # 5. ホワイトスペース探索を実行する
        console.print(
            "\n📋 【ステップ1】ホワイトスペース探索ツールを実行中...",
            style="bold yellow",
        )
        console.print("   ⏳ Azure AI Search APIを呼び出し中... (時間がかかります)")

        search_result = await client.send_jsonrpc_message(
            "tools/call",
            {
                "name": "whitespace_search",
                "arguments": {
                    "provisional_claims": provisional_claims,
                    "top": top,
                    "enable_reranking": enable_reranking,
                },
            },
            3,
        )

        # 6. 検索結果を検証
        if not search_result or "result" not in search_result:
            console.print("❌ ホワイトスペース探索に失敗しました", style="red")
            return

        console.print("\n✅ ホワイトスペース探索成功!", style="bold green")

        # contentフィールドを解析
        content = search_result["result"].get("content", [])
        if not content or len(content) == 0:
            console.print("❌ 検索結果が空です", style="red")
            return

        parsed_search_result = None
        if isinstance(content[0], dict) and "json" in content[0]:
            parsed_search_result = content[0].get("json")
        if parsed_search_result is None:
            text_content = content[0].get("text", "")
            if text_content:
                try:
                    parsed_search_result = json.loads(text_content)
                except json.JSONDecodeError:
                    console.print(f"⚠️  JSON解析エラー: {text_content}", style="yellow")
                    return

        if not parsed_search_result:
            console.print("❌ 検索結果の解析に失敗しました", style="red")
            return

        # 検索結果を表示
        similar_patents = parsed_search_result.get("patents", [])
        total_found = parsed_search_result.get("total_found", 0)

        console.print("\n📊 検索結果サマリー:", style="bold cyan")
        console.print(f"   検索結果数: {total_found} 件")

        if similar_patents:
            display_search_results_table(similar_patents)
        else:
            console.print("⚠️  類似特許が見つかりませんでした", style="yellow")
            return

        # 7. 上位N件の特許番号を抽出（クリアランス対象）
        target_patent_count = min(5, len(similar_patents))  # 上位5件まで
        target_patent_numbers = [
            p.get("patent_number") for p in similar_patents[:target_patent_count]
        ]

        console.print(
            f"\n📋 【ステップ2】上位 {target_patent_count} 件に対してクリアランス分析を実行中...",
            style="bold yellow",
        )
        console.print(f"   対象特許: {', '.join(target_patent_numbers)}")
        console.print("   ⏳ Azure OpenAI APIを呼び出し中... (時間がかかります)")

        clearance_result = await client.send_jsonrpc_message(
            "tools/call",
            {
                "name": "whitespace_clearance",
                "arguments": {
                    "provisional_claims": provisional_claims,
                    "target_patent_numbers": target_patent_numbers,
                    "temperature": temperature,
                },
            },
            15,  # タイムアウトを15分に延長（製品特徴評価のため）
        )

        # 8. クリアランス結果を検証
        if not clearance_result or "result" not in clearance_result:
            console.print("❌ クリアランス分析に失敗しました", style="red")
            return

        console.print("\n✅ クリアランス分析成功!", style="bold green")

        # contentフィールドを解析
        clearance_content = clearance_result["result"].get("content", [])
        if not clearance_content or len(clearance_content) == 0:
            console.print("❌ クリアランス結果が空です", style="red")
            return

        parsed_clearance_result = None
        if isinstance(clearance_content[0], dict) and "json" in clearance_content[0]:
            parsed_clearance_result = clearance_content[0].get("json")
        if parsed_clearance_result is None:
            text_content = clearance_content[0].get("text", "")
            if text_content:
                try:
                    parsed_clearance_result = json.loads(text_content)
                except json.JSONDecodeError:
                    console.print(f"⚠️  JSON解析エラー: {text_content}", style="yellow")
                    return

        if not parsed_clearance_result:
            console.print("❌ クリアランス結果の解析に失敗しました", style="red")
            return

        # クリアランス結果を表示
        total_patents = parsed_clearance_result.get("total_patents", 0)
        high_novelty_count = parsed_clearance_result.get("high_novelty_count", 0)
        low_novelty_count = parsed_clearance_result.get("low_novelty_count", 0)

        console.print("\n📊 新規性評価サマリー:", style="bold cyan")
        console.print(f"   分析特許数: {total_patents} 件")
        console.print(
            f"   高新規性特許: {high_novelty_count} 件 (スコア70以上、ホワイトスペース領域)",
            style="green bold",
        )
        console.print(
            f"   低新規性特許: {low_novelty_count} 件 (スコア30未満、競合リスク高)",
            style="red bold",
        )

        # itemsテーブルを表示
        items = parsed_clearance_result.get("items", [])
        if items:
            display_clearance_results_table(items)
            # 対比表の詳細（構成要件ごとの評価）を表示
            display_claim_details(items)
        else:
            console.print("⚠️  クリアランス結果が空です", style="yellow")

        # 9. 総括
        console.print("\n" + "=" * 80, style="bold")
        console.print("🎯 統合フロー完了", style="bold green")
        console.print(
            f"   ホワイトスペース探索: {total_found} 件の類似特許を発見",
            style="cyan",
        )
        console.print(
            f"   新規性評価: {total_patents} 件を分析、{high_novelty_count} 件が高新規性、{low_novelty_count} 件が低新規性",
            style="cyan",
        )

    except Exception as e:
        console.print(f"❌ エラー: {e}", style="red")
        console.print(traceback.format_exc(), style="dim red")

    console.print("\n🏁 テスト完了", style="bold green")


@app.command()
def test(
    url: str = typer.Option(
        "http://localhost:8000",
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
    top: int = typer.Option(
        10,
        "--top",
        "-n",
        help="ホワイトスペース検索の取得件数",
        min=1,
        max=100,
    ),
    enable_reranking: bool = typer.Option(
        False,
        "--rerank",
        "-r",
        help="LLM再ランキングを有効化",
    ),
    skip_tool_check: bool = typer.Option(
        False,
        "--skip-tool-check",
        help="ツール一覧のチェックをスキップ",
    ),
) -> None:
    """
    ホワイトスペース探索→クリアランスの統合フローをテストする

    Args:
        url: MCPサーバーのURL
        temperature: 温度パラメータ (0.0-2.0)
        top: ホワイトスペース検索の取得件数
        enable_reranking: LLM再ランキングを有効化
        skip_tool_check: ツール一覧チェックをスキップ

    Examples:
        # デフォルト（サンプルデータ）でテスト
        $ python test_whitespace_clearance.py test

        # 再ランキング有効でテスト
        $ python test_whitespace_clearance.py test --rerank

        # 検索件数を増やしてテスト
        $ python test_whitespace_clearance.py test --top 20
    """
    try:
        asyncio.run(
            _run_test(url, temperature, skip_tool_check, top, enable_reranking, None)
        )
    except KeyboardInterrupt:
        console.print("\n👋 テスト中断", style="yellow")
        raise typer.Exit(0) from None


if __name__ == "__main__":
    app()
