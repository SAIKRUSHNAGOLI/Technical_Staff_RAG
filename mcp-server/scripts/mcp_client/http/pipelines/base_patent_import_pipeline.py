"""
特許インポートパイプライン 基底クラス

各種ソースから特許PDFをインポートするパイプラインの共通実装を提供します。
"""

import sys
from pathlib import Path

# スクリプトから直接実行される場合のために、親ディレクトリをパスに追加
sys.path.insert(0, str(Path(__file__).parent.parent))

import asyncio
import base64
import json
import time
from abc import ABC, abstractmethod
from contextlib import contextmanager
from datetime import datetime
from typing import Generator

from mcp_http_client import MCPHTTPClient
from rich.console import Console
from rich.table import Table
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from utils.date_utils import parse_iso_date
from utils.history_utils import create_history_record

from app.api.application.services.patent import (
    PdfImageExtractionService,
)
from app.api.domain.entities.patent_import import (
    ImportMetricsEntity,
    ImportResultEntity,
    PatentImportContextEntity,
)
from app.database import SessionLocal
from app.decorators.access_control import protected
from app.enums import ClaimType, ExtractionMode, ImportStatus, SourceType
from app.models import (
    Patent,
    PatentClaim,
    PatentClaimImage,
    PatentClaimItem,
    PatentImportHistory,
)
from app.utils.patent_utils import generate_tag_patterns, normalize_reference_tag

__all__ = [
    "BasePatentImportPipeline",
]


class BasePatentImportPipeline(ABC):
    """
    特許インポートパイプライン基底クラス

    特許データのインポートプロセスに共通する処理を提供します:
    - MCP経由で特許情報を抽出
    - データベースへ登録
    - 履歴記録

    各処理は専門のサービス（MCPClient、DatabaseSession）を
    呼び出し、それらをオーケストレーションする役割を担う。
    """

    def __init__(
        self,
        base_url: str,
        console: Console | None = None,
        verbose: bool = False,
    ):
        """
        コンストラクタ

        Args:
            base_url: MCPサーバーのURL
            console: リッチコンソール
            verbose: 詳細出力モード
        """
        self._base_url = base_url
        self._console = console or Console()
        self._verbose = verbose
        self._client = MCPHTTPClient(base_url=base_url, verbose=verbose)

    @abstractmethod
    async def extract(
        self,
        *args,
        temperature: float = 0.1,
        mode: ExtractionMode = ExtractionMode.TEXT,
        **kwargs,
    ) -> dict | None:
        """
        特許情報を抽出する（抽象メソッド）

        サブクラスで実装必須。ソース（ローカルファイル、GCS等）から
        特許PDFを読み込み、MCP経由で特許情報を抽出する。

        Args:
            *args: サブクラス固有の位置引数
            temperature: 温度パラメータ
            mode: 抽出モード
            **kwargs: サブクラス固有のキーワード引数

        Returns:
            抽出された特許データ
        """
        pass

    @protected
    async def _extract_from_binary(
        self,
        pdf_binary: bytes,
        temperature: float = 0.1,
        mode: ExtractionMode = ExtractionMode.TEXT,
    ) -> dict | None:
        """
        PDFバイナリから特許情報を抽出する（共通処理）

        Args:
            pdf_binary: PDFバイナリデータ
            temperature: 温度パラメータ
            mode: 抽出モード

        Returns:
            抽出された特許データ
        """

        # Base64エンコード
        pdf_base64 = base64.b64encode(pdf_binary).decode("utf-8")
        self._console.print(
            f"Base64エンコード完了 ({len(pdf_base64):,} chars)", style="dim"
        )

        # MCP初期化
        self._console.print("MCPサーバーを初期化中...", style="dim")
        init_result = await self._client.send_jsonrpc_message(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "patent-import-pipeline", "version": "1.0.0"},
            },
        )
        if not init_result:
            self._console.print("[ERROR] 初期化に失敗しました", style="red")
            return None

        # initialized通知
        await self._client.send_notification("notifications/initialized", {})
        await asyncio.sleep(0.5)

        # 特許請求項抽出ツールを実行
        mode_labels = {
            ExtractionMode.TEXT: "Tesseract OCR+LLM",
            ExtractionMode.VISION: "Vision API",
        }
        mode_label = mode_labels.get(mode, "Unknown")
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self._console.print(
            f"特許請求項を抽出中 ({mode_label})... [{current_time}]",
            style="bold",
        )

        start_time = time.time()
        result = await self._client.send_jsonrpc_message(
            "tools/call",
            {
                "name": "patent_claim_extract",
                "arguments": {
                    "pdf_content": pdf_base64,
                    "temperature": temperature,
                    "mode": mode.value,
                },
            },
            timeout_minutes=20.0,  # 大きなPDFファイル（5MB超）では10分以上かかることがあるため20分に設定
        )

        # 処理時間を表示
        elapsed = time.time() - start_time
        minutes, seconds = divmod(int(elapsed), 60)
        if minutes > 0:
            time_str = f"{minutes}分{seconds}秒"
        else:
            time_str = f"{elapsed:.1f}秒"

        self._console.print(f"抽出完了 (処理時間: {time_str})", style="green")
        if not result or "result" not in result:
            self._console.print("[ERROR] 抽出に失敗しました", style="red")
            return None

        # JSON結果をパースする
        try:
            content = result["result"].get("content", [])
            if isinstance(content, list) and len(content) > 0:
                patent_data = content[0].get("text")
                if patent_data:
                    return json.loads(patent_data)
            self._console.print("[ERROR] 抽出結果が空です", style="red")
            return None
        except Exception as e:
            self._console.print(f"[ERROR] 結果のパースに失敗: {e}", style="red")
            return None

    def save(
        self,
        patent_data: dict,
        pdf_binary: bytes,
        overwrite: bool = False,
    ) -> bool:
        """
        特許データをデータベースに保存する

        Args:
            patent_data: 特許データ
            pdf_binary: PDFバイナリデータ（画像抽出用）
            overwrite: 既存データを上書きするか

        Returns:
            True: 成功, False: 失敗
        """

        patent_code = patent_data.get("patent_code")
        patent_number = patent_data.get("patent_number")

        # 正規化済み特許番号が取得できない場合はオリジナル特許番号で代用
        if not patent_code:
            patent_code = patent_number

        if not patent_code:
            self._console.print("[ERROR] 特許番号が取得できませんでした", style="red")
            return False

        self._console.print("\nデータベースに保存中...", style="dim")

        with self._get_db_session() as db:
            try:
                # 既存データの確認（正規化済み特許番号で検索）
                existing = (
                    db.query(Patent).filter(Patent.patent_code == patent_code).first()
                )

                if existing:
                    if not overwrite:
                        self._console.print(
                            f"[SKIP] 既に登録済み: {patent_code} (上書きが無効のためスキップ)",
                            style="yellow",
                        )
                        return False

                    self._console.print(
                        f"既存データを上書き中: {patent_code}", style="yellow"
                    )
                    # 関連データを削除（PatentClaimImage → PatentClaimItem → PatentClaim → Patent の順）
                    # まずPatentClaimImageを削除（外部キー制約を回避）
                    db.query(PatentClaimImage).filter(
                        PatentClaimImage.patent_id == existing.id
                    ).delete()

                    # PatentClaimItemを削除（サブクエリで該当するclaim_idを取得）
                    claim_ids = [
                        c.id
                        for c in db.query(PatentClaim)
                        .filter(PatentClaim.patent_id == existing.id)
                        .all()
                    ]
                    if claim_ids:
                        db.query(PatentClaimItem).filter(
                            PatentClaimItem.claim_id.in_(claim_ids)
                        ).delete(synchronize_session=False)
                    db.query(PatentClaim).filter(
                        PatentClaim.patent_id == existing.id
                    ).delete()
                    db.delete(existing)
                    db.flush()

                # 特許メタデータを保存
                patent = Patent(
                    patent_code=patent_code,
                    patent_number=patent_number,
                    kind_code=patent_data.get("kind_code"),
                    title=patent_data.get("title"),
                    application_date=parse_iso_date(
                        patent_data.get("application_date")
                    ),
                    publication_date=parse_iso_date(
                        patent_data.get("publication_date")
                    ),
                    registration_date=parse_iso_date(
                        patent_data.get("registration_date")
                    ),
                    applicant=patent_data.get("applicant"),
                    inventor=patent_data.get("inventor"),
                    summary=patent_data.get("summary"),
                )
                db.add(patent)
                db.flush()

                # 請求項を保存
                for claim_data in patent_data.get("claims", []):
                    claim_type_str = claim_data.get("claim_type", "independent")
                    try:
                        claim_type = ClaimType(claim_type_str)
                    except ValueError:
                        claim_type = ClaimType.INDEPENDENT

                    claim = PatentClaim(
                        patent_id=patent.id,
                        claim_number=claim_data.get("claim_number"),
                        claim_text=claim_data.get("claim_text"),
                        claim_type=claim_type,
                        dependent_claim_numbers=claim_data.get(
                            "dependent_claim_numbers"
                        ),
                        summary=claim_data.get("summary"),
                    )
                    db.add(claim)
                    db.flush()

                    # 構成要素を保存
                    for item_data in claim_data.get("claim_items", []):
                        item = PatentClaimItem(
                            claim_id=claim.id,
                            item_number=item_data.get("item_number"),
                            description=item_data.get("description"),
                            reference_numbers=item_data.get("reference_numbers", []),
                        )
                        db.add(item)

                # 画像を抽出して保存（請求項に関連する画像のみ）
                self._console.print("PDF画像を抽出中...", style="dim")
                image_count = self._extract_and_save_images_for_claims(
                    db, patent.id, pdf_binary
                )
                if image_count > 0:
                    self._console.print(
                        f"請求項に関連する画像を{image_count}件保存・紐付けしました",
                        style="dim",
                    )

                db.commit()
                self._console.print(f"[SUCCESS] 保存完了: {patent_code}", style="green")
                return True
            except IntegrityError as e:
                db.rollback()
                self._console.print(
                    f"[ERROR] 保存エラー (整合性違反): {e}", style="red"
                )
                return False
            except Exception as e:
                db.rollback()
                self._console.print(f"[ERROR] 保存エラー: {e}", style="red")
                return False

    @protected
    def _display_extracted_info(self, patent_data: dict) -> None:
        """
        抽出した特許情報を表示する

        Args:
            patent_data: 特許データ
        """

        self._console.print("\n抽出された特許情報:", style="bold green")

        # メタデータをテーブルで表示
        table = Table(show_header=False, box=None)
        table.add_column("Key", style="cyan", no_wrap=True)
        table.add_column("Value", style="white")

        table.add_row("特許コード", patent_data.get("patent_code", "N/A"))
        table.add_row("特許番号", patent_data.get("patent_number", "N/A"))
        table.add_row("公報種別", patent_data.get("kind_code", "N/A"))
        table.add_row("発明の名称", patent_data.get("title", "N/A"))
        table.add_row("出願日", patent_data.get("application_date", "N/A"))
        table.add_row("公開日", patent_data.get("publication_date", "N/A"))
        table.add_row("登録日", patent_data.get("registration_date", "N/A"))
        table.add_row("出願人", patent_data.get("applicant", "N/A"))
        table.add_row("発明者", patent_data.get("inventor", "N/A"))
        table.add_row("抽出方法", patent_data.get("extraction_method", "N/A"))

        self._console.print(table)

        # 請求項の数を表示
        claims = patent_data.get("claims", [])
        self._console.print(f"\n請求項数: {len(claims)}", style="cyan")

        if claims:
            for claim in claims:
                claim_num = claim.get("claim_number", "?")
                claim_type = claim.get("claim_type", "unknown")
                items_count = len(claim.get("claim_items", []))
                self._console.print(
                    f"  - 請求項{claim_num} ({claim_type}): {items_count}個の構成要素"
                )

    @protected
    @contextmanager
    def _get_db_session(self) -> Generator[Session, None, None]:
        """
        データベースセッションを取得する（コンテキストマネージャー）

        Yields:
            データベースセッション
        """

        session = SessionLocal()
        try:
            yield session
        finally:
            session.close()

    @protected
    def _save_history(
        self,
        context: PatentImportContextEntity,
        result: ImportResultEntity,
        metrics: ImportMetricsEntity,
    ) -> None:
        """
        履歴レコードを保存する

        Args:
            context: インポートコンテキスト
            result: インポート結果
            metrics: インポートメトリクス
        """

        history = create_history_record(context, result, metrics)
        with self._get_db_session() as db:
            try:
                db.add(history)
                db.commit()
            except Exception as e:
                self._console.print(
                    "履歴の保存に失敗しました: " + str(e),
                    style="yellow",
                )

    @protected
    def _extract_and_save_images_for_claims(
        self,
        db: Session,
        patent_id: int,
        pdf_binary: bytes,
    ) -> int:
        """
        PDFから画像を抽出し、請求項に関連する画像のみを保存・紐付けする

        1つの画像が複数の請求項で参照される場合、それぞれの請求項に対して
        画像レコードを作成します。

        Args:
            db: データベースセッション
            patent_id: 特許ID
            pdf_binary: PDFバイナリデータ

        Returns:
            保存した画像レコードの件数
        """

        try:
            # 画像を抽出
            service = PdfImageExtractionService(pdf_binary)
            images = service.extract_images()

            # マッピング情報を取得
            tag_mappings = service.extract_tag_mappings()

            # 逆マッピングを作成（構造名 → タグのリスト）
            structure_to_tags: dict[str, list[str]] = {}
            for tag, structures in tag_mappings.items():
                for structure in structures:
                    if structure not in structure_to_tags:
                        structure_to_tags[structure] = []
                    structure_to_tags[structure].append(tag)

            # 一意でない構造名を特定（複数のタグにマップされている）
            non_unique_structures = {
                structure
                for structure, tags in structure_to_tags.items()
                if len(tags) > 1
            }

            # データベースから保存済みの請求項を取得
            claims = (
                db.query(PatentClaim).filter(PatentClaim.patent_id == patent_id).all()
            )

            # 各画像について、マッチする全ての請求項に対して画像レコードを作成
            saved_count = 0
            for img in images:
                if not img.reference_tag:
                    # 参照タグなしの画像はスキップ
                    continue

                # 直接マッチング用のパターンを生成
                normalized = normalize_reference_tag(img.reference_tag)
                search_patterns = generate_tag_patterns(normalized)

                # 構造名マッピングを使用（ただし一意な構造名のみ）
                mapped_structures = tag_mappings.get(img.reference_tag, [])
                unique_structures = [
                    structure
                    for structure in mapped_structures
                    if structure not in non_unique_structures
                ]
                search_patterns.extend(unique_structures)

                # 各請求項をチェックして、マッチする請求項ごとに画像レコードを作成
                for claim in claims:
                    # まず構成要素の説明文をチェック（より具体的）
                    matched_item_id = None
                    for item in claim.claim_items:
                        for pattern in search_patterns:
                            if pattern in item.description:
                                matched_item_id = item.id
                                break
                        if matched_item_id:
                            break

                    # 構成要素でマッチした場合
                    if matched_item_id:
                        claim_image = PatentClaimImage(
                            patent_id=patent_id,
                            claim_id=claim.id,
                            claim_item_id=matched_item_id,
                            image_data=img.image_binary,
                            image_format=img.image_format,
                            page_number=img.page_number,
                            position_x=img.position_x,
                            position_y=img.position_y,
                            width=img.width,
                            height=img.height,
                            reference_tag=img.reference_tag,
                        )
                        db.add(claim_image)
                        saved_count += 1
                        continue

                    # 構成要素で見つからなければ請求項全文をチェック
                    for pattern in search_patterns:
                        if pattern in claim.claim_text:
                            claim_image = PatentClaimImage(
                                patent_id=patent_id,
                                claim_id=claim.id,
                                claim_item_id=None,
                                image_data=img.image_binary,
                                image_format=img.image_format,
                                page_number=img.page_number,
                                position_x=img.position_x,
                                position_y=img.position_y,
                                width=img.width,
                                height=img.height,
                                reference_tag=img.reference_tag,
                            )
                            db.add(claim_image)
                            saved_count += 1
                            break

            db.flush()
            return saved_count
        except Exception as e:
            self._console.print(f"画像抽出でエラーが発生しました: {e}", style="yellow")
            return 0

    @protected
    def _extract_and_save_images(
        self,
        db: Session,
        patent_id: int,
        pdf_binary: bytes,
        mode: ExtractionMode = ExtractionMode.TEXT,
    ) -> int:
        """
        PDFから画像を抽出してDBに保存する

        Args:
            db: データベースセッション
            patent_id: 特許ID
            pdf_binary: PDFバイナリデータ

        Returns:
            保存した画像の件数
        """

        try:
            service = PdfImageExtractionService(pdf_binary)
            images = service.extract_images()
            saved_count = 0
            for img in images:
                claim_image = PatentClaimImage(
                    patent_id=patent_id,
                    claim_id=None,  # 後でテキストマッチングで紐付け可能
                    claim_item_id=None,
                    image_data=img.image_binary,
                    image_format=img.image_format,
                    page_number=img.page_number,
                    position_x=img.position_x,
                    position_y=img.position_y,
                    width=img.width,
                    height=img.height,
                    reference_tag=img.reference_tag,
                )
                db.add(claim_image)
                saved_count += 1

            # データベースにフラッシュして、後続のクエリで取得できるようにする
            db.flush()

            return saved_count
        except Exception as e:
            self._console.print(f"画像抽出でエラーが発生しました: {e}", style="yellow")
            return 0

    @protected
    def _link_saved_images_to_claims(
        self,
        db: Session,
        patent_id: int,
        tag_mappings: dict[str, list[str]],
    ) -> None:
        """
        保存済みの画像を請求項に紐付ける

        Args:
            db: データベースセッション
            patent_id: 特許ID
            tag_mappings: 参照タグのマッピング情報
        """

        try:
            # 該当特許の全画像を取得
            images = (
                db.query(PatentClaimImage)
                .filter(
                    PatentClaimImage.patent_id == patent_id,
                    PatentClaimImage.reference_tag.isnot(None),
                )
                .all()
            )
            if not images:
                return

            # 該当特許の全請求項を取得
            claims = (
                db.query(PatentClaim).filter(PatentClaim.patent_id == patent_id).all()
            )

            for image in images:
                ref_tag = image.reference_tag
                # マッピング情報から対応する構造名を取得
                mapped_structures = tag_mappings.get(ref_tag, [])
                # 直接マッチング用のパターンも生成
                normalized = normalize_reference_tag(ref_tag)
                search_patterns = generate_tag_patterns(normalized)
                # マッピング情報の構造名もパターンに追加
                search_patterns.extend(mapped_structures)

                # 優先順位: 構成要素→請求項全文の順でマッチング
                linked = False
                for claim in claims:
                    # まず構成要素の説明文をチェック（より具体的）
                    for item in claim.claim_items:
                        for pattern in search_patterns:
                            if pattern in item.description:
                                image.claim_id = claim.id
                                image.claim_item_id = item.id
                                linked = True
                                break

                        # 紐付いた場合はbreak
                        if linked:
                            break

                    # 既に紐付いた場合は次の画像へ
                    if linked:
                        break

                    # 構成要素で見つからなければ請求項全文をチェック
                    for pattern in search_patterns:
                        if pattern in claim.claim_text:
                            image.claim_id = claim.id
                            linked = True
                            break

                    # 請求項全文で見つかった場合は次の画像へ
                    if linked:
                        break

            db.flush()
        except Exception as e:
            self._console.print(
                f"画像と請求項の紐付けでエラーが発生しました: {e}", style="yellow"
            )

    @protected
    def _link_images_to_claims(
        self,
        db: Session,
        patent_id: int,
        pdf_binary: bytes,
    ) -> int:
        """
        画像と請求項を紐付ける

        PDF全体から参照タグの対応関係を抽出し、その情報を使って
        画像を請求項・構成要素に紐付けます。

        Args:
            db: データベースセッション
            patent_id: 特許ID
            pdf_binary: PDFバイナリデータ

        Returns:
            紐付けた画像の件数
        """

        try:
            # PDFから参照タグの対応関係を抽出
            service = PdfImageExtractionService(pdf_binary)
            tag_mappings = service.extract_tag_mappings()

            if not tag_mappings:
                # マッピング情報がない場合は通常の紐付けを試行
                return self._link_images_by_direct_match(db, patent_id)

            # 該当特許の全画像を取得（参照タグありのみ）
            images = (
                db.query(PatentClaimImage)
                .filter(
                    PatentClaimImage.patent_id == patent_id,
                    PatentClaimImage.reference_tag.isnot(None),
                )
                .all()
            )

            self._console.print(f"参照タグ付き画像: {len(images)}件", style="dim")
            if not images:
                return 0

            # 該当特許の全請求項を取得
            claims = (
                db.query(PatentClaim).filter(PatentClaim.patent_id == patent_id).all()
            )

            self._console.print(f"請求項: {len(claims)}件", style="dim")

            linked_count = 0
            for image in images:
                ref_tag = image.reference_tag
                # マッピング情報から対応する構造名を取得
                mapped_structures = tag_mappings.get(ref_tag, [])
                # 直接マッチング用のパターンも生成
                normalized = normalize_reference_tag(ref_tag)
                search_patterns = generate_tag_patterns(normalized)
                # マッピング情報の構造名もパターンに追加
                search_patterns.extend(mapped_structures)

                # 請求項全文・構成要素に対して複数パターンでマッチング
                for claim in claims:
                    # 請求項全文をチェック
                    for pattern in search_patterns:
                        if pattern in claim.claim_text:
                            image.claim_id = claim.id
                            linked_count += 1
                            break

                    # 既に紐付いた場合は次の画像へ
                    if image.claim_id:
                        break

                    # 構成要素の説明文をチェック
                    for item in claim.claim_items:
                        for pattern in search_patterns:
                            if pattern in item.description:
                                image.claim_id = claim.id
                                image.claim_item_id = item.id
                                linked_count += 1
                                break

                        # 紐付いた場合はbreak
                        if image.claim_item_id:
                            break

                    # 構成要素で見つかった場合は、次の画像へ
                    if image.claim_item_id:
                        break

            db.flush()
            return linked_count
        except Exception as e:
            self._console.print(
                f"画像と請求項の紐付けでエラーが発生しました: {e}",
                style="yellow",
            )
            return 0

    @protected
    def _link_images_by_direct_match(
        self,
        db: Session,
        patent_id: int,
    ) -> int:
        """
        画像と請求項を直接マッチングで紐付ける（フォールバック用）

        Args:
            db: データベースセッション
            patent_id: 特許ID

        Returns:
            紐付けた画像の件数
        """
        try:
            images = (
                db.query(PatentClaimImage)
                .filter(
                    PatentClaimImage.patent_id == patent_id,
                    PatentClaimImage.reference_tag.isnot(None),
                )
                .all()
            )
            if not images:
                return 0

            claims = (
                db.query(PatentClaim).filter(PatentClaim.patent_id == patent_id).all()
            )

            linked_count = 0
            for image in images:
                ref_tag = image.reference_tag
                normalized = normalize_reference_tag(ref_tag)
                search_patterns = generate_tag_patterns(normalized)
                for claim in claims:
                    for pattern in search_patterns:
                        if pattern in claim.claim_text:
                            image.claim_id = claim.id
                            linked_count += 1
                            break

                    if image.claim_id:
                        break

                    for item in claim.claim_items:
                        for pattern in search_patterns:
                            if pattern in item.description:
                                image.claim_id = claim.id
                                image.claim_item_id = item.id
                                linked_count += 1
                                break

                        if image.claim_item_id:
                            break

                    if image.claim_item_id:
                        break

            db.flush()
            return linked_count
        except Exception as e:
            self._console.print(
                f"直接マッチングでエラーが発生しました: {e}",
                style="yellow",
            )
            return 0

    @protected
    def get_processed_files(
        self,
        source_type: SourceType,
        status: ImportStatus = ImportStatus.SUCCESS,
    ) -> set[str]:
        """
        処理済みファイルのリストを取得する

        差分インポート時に、既に処理済みのファイルをスキップするために使用します。

        Args:
            source_type: ソースタイプ（例: SourceType.AZURE_BLOB_XML）
            status: フィルタするステータス（デフォルト: SUCCESS）

        Returns:
            処理済みファイルパスセット

        Note:
            - DISTINCTを使用して重複を除外
            - インデックス(idx_patent_import_histories_source_type_status)により高速化
            - 大量の履歴データがあってもパフォーマンスは維持されます
        """
        with self._session_factory() as session:
            query = (
                session.query(PatentImportHistory.source_path)
                .filter(
                    PatentImportHistory.source_type == source_type,
                    PatentImportHistory.status == status,
                )
                .distinct()
            )
            return {row.source_path for row in query.all()}
