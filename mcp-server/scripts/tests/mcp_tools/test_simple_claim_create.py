#!/usr/bin/env python3
"""
動作確認スクリプト（請求項作成ツール - シンプル版）

Usage:
    python scripts/test_simple_claim_create.py \
        --patent-number JP2021-123456 \
        --patent-number JP2020-987654 \
        --invention-description "新規発明の説明"
"""

import asyncio
import sys
import traceback
from pathlib import Path

import typer
from rich.console import Console
from rich.json import JSON as RichJSON
from rich.panel import Panel

# プロジェクトルートをパスに追加
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from app.api.infra.adapters import AzureOpenAIAdapter
from app.decorators.access_control import private

app = typer.Typer(help="動作確認スクリプト（請求項作成 - シンプル版）")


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
) -> None:
    """
    請求項作成ツール（シンプル版）をテストする
    """
    tester = SimpleClaimCreateTester(
        patent_numbers=patent_numbers,
        invention_description=invention_description,
        invention_title=invention_title,
        temperature=temperature,
    )
    asyncio.run(tester.run())


class SimpleClaimCreateTester:
    """
    テストクラス（請求項作成ツール - シンプル版）
    """

    def __init__(
        self,
        patent_numbers: list[str],
        invention_description: str,
        invention_title: str | None,
        temperature: float,
    ) -> None:
        """
        コンストラクタ

        Args:
            patent_numbers: 参考特許番号のリスト
            invention_description: 新規発明の説明
            invention_title: 発明の名称（オプション）
            temperature: 温度パラメータ
        """
        self.console = Console()
        self.patent_numbers = patent_numbers
        self.invention_description = invention_description
        self.invention_title = invention_title
        self.temperature = temperature

    async def run(self) -> None:
        """
        テストを実行する

        Returns:
            None
        """

        # 入力データを表示
        self._display_input_data()
        try:
            # Azure OpenAI Adapterを初期化
            adapter = AzureOpenAIAdapter()
            # プロンプトを構築
            system_prompt = self._build_system_prompt()
            user_prompt = self._build_user_prompt()
            # プロンプトを表示
            self._display_prompts(system_prompt, user_prompt)
            # Chat Completions APIを呼び出し
            self.console.print("\n[blue]Azure OpenAI APIに送信中...[/blue]\n")

            result = await adapter.generate_json(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=self.temperature,
            )

            # 結果を表示
            self._display_response(result)
            self.console.print("\n[bold green]✓ テスト成功！[/bold green]")

            # 分析コメントを表示
            self._display_analysis()
        except Exception as e:
            self._handle_error(e)

    @private
    def _display_input_data(self) -> None:
        """
        入力データを表示する

        Returns:
            None
        """
        self.console.print(
            Panel(
                f"[bold]特許番号:[/bold] {', '.join(self.patent_numbers)}\n"
                f"[bold]発明の説明:[/bold] {self.invention_description}\n"
                f"[bold]発明の名称:[/bold] {self.invention_title or 'N/A'}\n"
                f"[bold]温度:[/bold] {self.temperature}",
                title="入力データ",
                border_style="blue",
            )
        )

    @private
    def _build_system_prompt(self) -> str:
        """
        システムプロンプトを構築する

        Returns:
            システムプロンプト
        """
        return """あなたは特許明細書作成の専門家です。
参考特許番号と新規発明の説明を基に、新しい特許の請求項を作成します。

【タスク】
参考特許の番号と新規発明の説明から、新しい特許の請求項を作成してください：
1. 参考特許番号を参考にする（実際の内容は分からないため、発明の説明を重視）
2. 新規発明の特徴を理解
3. 適切な請求項の構造を設計
4. 構成要素を階層的に整理
5. 明確で包括的な請求項を作成

【請求項作成のルール】
- 独立請求項（通常は請求項1）を中心に作成してください
- 構成要素は階層構造で番号付けしてください（1, 1-1, 1-2, 2, 2-1...）
- 各構成要素には簡潔で明確な説明を付けてください
- 技術的に正確で、法的に有効な表現を使用してください

【出力形式】
必ずJSON形式で出力してください。以下のスキーマに従ってください：
{
    "patent_number": null,
    "title": "発明の名称",
    "claims": [
        {
            "claim_number": "1",
            "claim_items": [
                {
                    "item_number": "1",
                    "description": "構成要素の説明",
                    "reference_numbers": []
                }
            ],
            "summary": "請求項の概要"
        }
    ],
    "summary": "発明の全体概要"
}"""

    @private
    def _build_user_prompt(self) -> str:
        """
        ユーザープロンプトを構築する

        Returns:
            ユーザープロンプト
        """
        patent_list = "\n".join(
            [f"- {patent_number}" for patent_number in self.patent_numbers]
        )

        title_part = (
            f"\n【発明の名称】\n{self.invention_title}\n"
            if self.invention_title
            else ""
        )

        return f"""以下の参考特許番号と新規発明の説明を基に、新しい特許の請求項を作成してください。

【参考特許番号】
{patent_list}

注: 参考特許の実際の内容は取得できていませんが、これらの特許番号を参考情報として考慮してください。
{title_part}
【新規発明の説明】
{self.invention_description}

上記の情報を分析し、新しい特許の請求項をJSON形式で出力してください。"""

    @private
    def _display_prompts(self, system_prompt: str, user_prompt: str) -> None:
        """
        プロンプトを表示する

        Args:
            system_prompt: システムプロンプト
            user_prompt: ユーザープロンプト

        Returns:
            None
        """
        self.console.print("\n[dim]システムプロンプト:[/dim]")
        self.console.print(Panel(system_prompt[:500] + "...", border_style="dim"))

        self.console.print("\n[dim]ユーザープロンプト:[/dim]")
        self.console.print(Panel(user_prompt, border_style="dim"))

    @private
    def _display_response(self, result: dict) -> None:
        """
        レスポンスを表示する

        Args:
            result: レスポンスデータ

        Returns:
            None
        """

        self.console.print("[green]✓ レスポンスを受信しました[/green]\n")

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
        self.console.print(RichJSON.from_data(result, indent=2))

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
    def _display_analysis(self) -> None:
        """
        分析コメントを表示する

        Returns:
            None
        """

        self.console.print("\n[bold cyan]【分析】[/bold cyan]")
        self.console.print(
            "[yellow]・特許番号のみを渡しても、AIは発明の説明を基に請求項を生成できました[/yellow]"
        )
        self.console.print(
            "[yellow]・ただし、参考特許の実際の内容を知らないため、その特許の構造を活用できていません[/yellow]"
        )
        self.console.print(
            "[yellow]・より精度を上げるには、実際の特許情報（請求項、明細書など）を取得する必要があります[/yellow]"
        )

    @private
    def _handle_error(self, e: Exception) -> None:
        """
        エラーをハンドリングする

        Returns:
            None
        """

        self.console.print("\n[bold red]エラーが発生しました:[/bold red]")
        self.console.print(f"[red]{type(e).__name__}: {str(e)}[/red]")

        self.console.print(f"\n[dim]{traceback.format_exc()}[/dim]")
        raise typer.Exit(code=1) from None


if __name__ == "__main__":
    app()
