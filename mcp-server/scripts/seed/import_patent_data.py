"""
特許データインポートスクリプト

JSONファイルから特許データを読み込み、データベースにインポートします。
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
from app.enums import ClaimType
from app.models import Patent, PatentClaim, PatentClaimItem

console = Console()
app = typer.Typer()


class PatentDataImporter:
    """
    特許データインポーター

    JSONファイルから特許データを読み込み、データベースにインポートします。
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
    def _parse_date(date_str: str | None) -> datetime | None:
        """
        ISO形式の文字列を日付オブジェクトに変換する

        Args:
            date_str: ISO形式の文字列

        Returns:
            None
        """

        if not date_str:
            return None
        try:
            return datetime.fromisoformat(date_str)
        except (ValueError, TypeError):
            return None

    @private
    def _delete_existing_patent(self, existing_patent: Patent) -> None:
        """
        既存の特許データを削除する

        Args:
            existing_patent: 既存の特許オブジェクト

        Returns:
            None
        """

        # 特許請求項-構成要素を削除する
        claim_ids = [
            c.id
            for c in self._session.query(PatentClaim)
            .filter(PatentClaim.patent_id == existing_patent.id)
            .all()
        ]
        if claim_ids:
            self._session.query(PatentClaimItem).filter(
                PatentClaimItem.claim_id.in_(claim_ids)
            ).delete(synchronize_session=False)

        # 特許請求項を削除する
        self._session.query(PatentClaim).filter(
            PatentClaim.patent_id == existing_patent.id
        ).delete()

        # 特許を削除する
        self._session.delete(existing_patent)
        self._session.flush()

    @private
    def _import_claim_items(
        self,
        claim_id: int,
        claim_items: list[dict],
    ) -> None:
        """
        請求項の構成要素をインポートする

        Args:
            claim_id: 請求項ID
            claim_items: 構成要素データ
        """

        for item_data in claim_items:
            item = PatentClaimItem(
                claim_id=claim_id,
                item_number=item_data.get("item_number"),
                description=item_data.get("description"),
                reference_numbers=item_data.get("reference_numbers", []),
            )
            self._session.add(item)

    @private
    def _import_claims(
        self,
        patent_id: int,
        claims: list[dict],
    ) -> None:
        """
        特許請求項をインポートする

        Args:
            patent_id: 特許ID
            claims: 請求項データ
        """

        for claim_data in claims:
            claim_type_str = claim_data.get("claim_type", "independent")
            try:
                claim_type = ClaimType(claim_type_str)
            except ValueError:
                claim_type = ClaimType.INDEPENDENT

            claim = PatentClaim(
                patent_id=patent_id,
                claim_number=claim_data.get("claim_number"),
                claim_text=claim_data.get("claim_text"),
                claim_type=claim_type,
                dependent_claim_numbers=claim_data.get("dependent_claim_numbers"),
                summary=claim_data.get("summary"),
            )
            self._session.add(claim)
            self._session.flush()

            # 構成要素をインポート
            claim_items = claim_data.get("items", [])
            self._import_claim_items(claim.id, claim_items)

    @private
    def _import_single_patent(
        self,
        patent_data: dict,
        overwrite: bool,
    ) -> tuple[bool, bool, bool]:
        """
        特許データをインポートする

        Args:
            patent_data: 特許データ
            overwrite: 既存データを上書きするか

        Returns:
            (インポート成功, スキップ, エラー発生)のタプル
        """

        patent_code = patent_data.get("patent_code")
        if not patent_code:
            self._console.print(f"特許コードが不正です: {patent_data}", style="yellow")
            return False, False, True

        # 既存データの確認
        existing_patent = (
            self._session.query(Patent)
            .filter(Patent.patent_code == patent_code)
            .first()
        )
        if existing_patent:
            if not overwrite:
                self._console.print(f"スキップ: {patent_code} (既存)", style="dim")
                return False, True, False

            # 既存データを削除
            self._console.print(f"上書き: {patent_code}", style="yellow")
            self._delete_existing_patent(existing_patent)

        # 特許データをインポートする
        patent = Patent(
            patent_code=patent_data.get("patent_code"),
            patent_number=patent_data.get("patent_number"),
            kind_code=patent_data.get("kind_code"),
            title=patent_data.get("title"),
            application_date=self._parse_date(patent_data.get("application_date")),
            publication_date=self._parse_date(patent_data.get("publication_date")),
            registration_date=self._parse_date(patent_data.get("registration_date")),
            applicant=patent_data.get("applicant"),
            inventor=patent_data.get("inventor"),
            summary=patent_data.get("summary"),
        )
        self._session.add(patent)
        self._session.flush()

        # 請求項をインポートする
        claims = patent_data.get("claims", [])
        self._import_claims(patent.id, claims)

        self._console.print(f"インポート: {patent_code}", style="green")
        return True, False, False

    @private
    def _import_patents(
        self,
        patents_data: list[dict],
        overwrite: bool = False,
    ) -> tuple[int, int, int]:
        """
        特許データをDBにインポートする

        Args:
            patents_data: 特許データ
            overwrite: 既存データを上書きするか

        Returns:
            (インポート成功数, スキップ数, エラー数)
        """

        imported = 0
        skipped = 0
        errors = 0
        for patent_data in patents_data:
            try:
                success, skip, error = self._import_single_patent(
                    patent_data, overwrite
                )
                if success:
                    imported += 1
                elif skip:
                    skipped += 1
                elif error:
                    errors += 1

            except Exception as e:
                patent_code = patent_data.get("patent_code", "UNKNOWN")
                self._console.print(f"エラー: {patent_code} - {e}", style="red")
                errors += 1
                self._session.rollback()
                continue

        return imported, skipped, errors

    @private
    def _load_from_file(self, input_path: Path) -> list[dict]:
        """
        特許データをファイルから読み込む

        Args:
            input_path: 入力ファイルパス

        Returns:
            特許データ
        """

        if not input_path.exists():
            raise FileNotFoundError(f"ファイルが見つかりません: {input_path}")

        self._console.print(f"JSONファイルを読み込み中: {input_path}", style="dim")
        with open(input_path, encoding="utf-8") as f:
            data = json.load(f)

        patents_data = data.get("patents", [])
        self._console.print(
            f"読み込み完了: {len(patents_data)}件の特許データ", style="cyan"
        )
        return patents_data

    @private
    def _display_result(
        self,
        imported: int,
        skipped: int,
        errors: int,
    ) -> None:
        """
        インポート結果を表示する

        Args:
            imported: インポート成功数
            skipped: スキップ数
            errors: エラー数
        """

        self._console.print("\nインポート結果:", style="bold")
        self._console.print(f"  成功: {imported}件", style="green")
        self._console.print(f"  スキップ: {skipped}件", style="yellow")
        self._console.print(f"  エラー: {errors}件", style="red")

    def run(
        self,
        input_path: Path,
        overwrite: bool = False,
        dry_run: bool = False,
    ) -> tuple[int, int, int]:
        """
        インポート処理を実行する

        Args:
            input_path: 入力ファイルパス
            overwrite: 既存データを上書きするか
            dry_run: ドライラン（実際にはコミットしない）

        Returns:
            (インポート成功数, スキップ数, エラー数)
        """

        try:
            patents_data = self._load_from_file(input_path)
            self._connect()
            self._console.print(
                f"\n特許データをインポート中... (上書き: {'ON' if overwrite else 'OFF'})",
                style="bold cyan",
            )
            if dry_run:
                self._console.print(
                    "ドライランモード（コミットしません）", style="yellow"
                )

            imported, skipped, errors = self._import_patents(patents_data, overwrite)
            # トランザクションをコミット or ロールバック
            if dry_run:
                self._session.rollback()
                self._console.print("\nロールバックしました（Dry Run）", style="yellow")
            else:
                self._session.commit()
                self._console.print("\nコミット完了", style="green")

            self._display_result(imported, skipped, errors)
            return imported, skipped, errors

        finally:
            self._close()


@app.command()
def main(
    input_file: str = typer.Option(
        "seeds/patents/patent_seed_data.json",
        "--input",
        "-i",
        help="入力JSONファイルパス",
    ),
    db_url: str = typer.Option(
        ...,
        "--db-url",
        help="データベースURL",
    ),
    overwrite: bool = typer.Option(
        False,
        "--overwrite",
        help="既存データを上書きする",
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Dry Run（実際にはコミットしない）",
    ),
) -> None:
    """
    特許データをインポートする
    """

    try:
        input_path = Path(input_file)

        importer = PatentDataImporter(db_url, console)
        _, _, errors = importer.run(input_path, overwrite, dry_run)
        if errors > 0:
            raise typer.Exit(1)

    except FileNotFoundError as e:
        console.print(f"エラー: {e}", style="bold red")
        raise typer.Exit(1) from e
    except Exception as e:
        console.print(f"\nエラー: {e}", style="bold red")
        raise typer.Exit(1) from e


if __name__ == "__main__":
    app()
