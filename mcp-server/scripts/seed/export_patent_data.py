"""
特許データエクスポートスクリプト

データベースから特許データを読み込み、JSONファイルにエクスポートします。
"""

import json
import sys
from datetime import datetime
from pathlib import Path

import typer
from rich.console import Console
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

# プロジェクトルートをパスに追加
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from app.decorators.access_control import private
from app.models import Patent, PatentClaim, PatentClaimItem

console = Console()
app = typer.Typer()


class PatentDataExporter:
    """
    特許データエクスポーター

    データベースから特許データを読み込み、JSON形式でエクスポートします。
    """

    def __init__(
        self,
        database_url: str,
        console: Console | None = None,
    ) -> None:
        """
        コンストラクタ

        Args:
            database_url: データベース接続URL
            console: リッチコンソール
        """

        self._database_url = database_url
        self._console = console or Console()
        self._engine: Engine | None = None
        self._session: Session | None = None

    @private
    def _connect(self) -> None:
        """
        データベースに接続する

        Returns:
            None
        """

        self._console.print("データベースに接続中...", style="dim")
        self._engine = create_engine(self._database_url)
        SessionLocal = sessionmaker(bind=self._engine)
        self._session = SessionLocal()

    @private
    def _close(self) -> None:
        """
        データベース接続を閉じる

        Returns:
            None
        """
        if self._session:
            self._session.close()

    @private
    @staticmethod
    def _serialize_date(obj) -> str | None:
        """
        日付オブジェクトをISO形式の文字列に変換する

        Args:
            obj: 日付オブジェクト

        Returns:
            ISO形式の文字列
        """
        if obj is None:
            return None

        return obj.isoformat()

    @private
    def _export_claim_items(self, claim_id: int) -> list[dict]:
        """
        請求項の構成要素をエクスポートする

        Args:
            claim_id: 請求項ID

        Returns:
            構成要素
        """

        items = (
            self._session.query(PatentClaimItem)
            .filter(PatentClaimItem.claim_id == claim_id)
            .order_by(PatentClaimItem.id)
            .all()
        )
        return [
            {
                "item_number": item.item_number,
                "description": item.description,
                "reference_numbers": item.reference_numbers or [],
            }
            for item in items
        ]

    @private
    def _export_claims(self, patent_id: int) -> list[dict]:
        """
        特許請求項をエクスポートする

        Args:
            patent_id: 特許ID

        Returns:
            請求項データ
        """

        claims_query = (
            self._session.query(PatentClaim)
            .filter(PatentClaim.patent_id == patent_id)
            .order_by(PatentClaim.id)
            .all()
        )
        claims = []
        for claim in claims_query:
            claim_items = self._export_claim_items(claim.id)
            claims.append(
                {
                    "claim_number": claim.claim_number,
                    "claim_text": claim.claim_text,
                    "claim_type": claim.claim_type.value if claim.claim_type else None,
                    "dependent_claim_numbers": claim.dependent_claim_numbers,
                    "summary": claim.summary,
                    "items": claim_items,
                }
            )

        return claims

    @private
    def _export_patents(self) -> list[dict]:
        """
        DBから特許データを読み込む

        Returns:
            特許データ
        """

        patents = self._session.query(Patent).order_by(Patent.id).all()
        self._console.print(f"エクスポート対象: {len(patents)}件の特許", style="cyan")

        result = []
        for patent in patents:
            claims = self._export_claims(patent.id)
            # 特許データを構築する
            patent_data = {
                "patent_code": patent.patent_code,
                "patent_number": patent.patent_number,
                "kind_code": patent.kind_code,
                "title": patent.title,
                "application_date": self._serialize_date(patent.application_date),
                "publication_date": self._serialize_date(patent.publication_date),
                "registration_date": self._serialize_date(patent.registration_date),
                "applicant": patent.applicant,
                "inventor": patent.inventor,
                "summary": patent.summary,
                "claims": claims,
            }
            result.append(patent_data)

        return result

    @private
    def _write_json_file(
        self,
        patents_data: list[dict],
        output_path: Path,
    ) -> None:
        """
        特許データをJSONファイルに書き込む

        Args:
            patents_data: 特許データ
            output_path: 出力先パス
        """

        output_path.parent.mkdir(parents=True, exist_ok=True)
        export_data = {
            "version": "1.0",
            "exported_at": datetime.now().isoformat(),
            "count": len(patents_data),
            "patents": patents_data,
        }
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(export_data, f, ensure_ascii=False, indent=2)

        self._console.print(
            f"\nエクスポート完了: {len(patents_data)}件の特許データを保存しました",
            style="bold green",
        )
        self._console.print(f"出力先: {output_path.absolute()}", style="dim")

    @private
    def _display_statistics(
        self,
        patents_data: list[dict],
    ) -> None:
        """
        統計情報を表示

        Args:
            patents_data: 特許データのリスト
        """

        total_claims = sum(len(p["claims"]) for p in patents_data)
        total_items = sum(len(c["items"]) for p in patents_data for c in p["claims"])
        self._console.print("\n統計情報:", style="bold")
        self._console.print(f"  特許: {len(patents_data)}件")
        self._console.print(f"  請求項: {total_claims}件")
        self._console.print(f"  構成要素: {total_items}件")

    def run(self, output_path: Path) -> None:
        """
        エクスポート処理を実行する

        Args:
            output_path: 出力先パス
        """

        try:
            self._connect()
            self._console.print("\n特許データをエクスポート中...", style="bold cyan")

            patents_data = self._export_patents()
            self._write_json_file(patents_data, output_path)
            self._display_statistics(patents_data)
        finally:
            self._close()


@app.command()
def main(
    output: str = typer.Option(
        "seeds/patents/patent_seed_data.json",
        "--output",
        "-o",
        help="出力先JSONファイルパス",
    ),
    db_url: str = typer.Option(
        ...,
        "--db-url",
        help="データベースURL（必須）",
    ),
) -> None:
    """
    特許データをエクスポートしてJSONファイルに保存する
    """

    try:
        output_path = Path(output)

        exporter = PatentDataExporter(db_url, console)
        exporter.run(output_path)
    except Exception as e:
        console.print(f"\nエラー: {e}", style="bold red")
        raise typer.Exit(1) from e


if __name__ == "__main__":
    app()
