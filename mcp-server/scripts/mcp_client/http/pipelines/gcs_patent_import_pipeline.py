"""
特許インポートパイプライン（Google Cloud Storage）

GCSからPDFをダウンロードし、特許情報を抽出・登録します。
"""

import traceback
from datetime import datetime

import httpx
from rich.table import Table
from typing_extensions import override

from app.api.domain.entities.patent_import import (
    ImportMetricsEntity,
    ImportResultEntity,
    PatentImportContextEntity,
)
from app.api.infra.adapters.gcs_adapter import GCSAdapter
from app.api.infra.services.gcs_service import GCSService
from app.enums import ExtractionMethod, ExtractionMode, ImportStatus, SourceType
from app.models import Patent

from .base_patent_import_pipeline import BasePatentImportPipeline

__all__ = [
    "GCSPatentImportPipeline",
]


class GCSPatentImportPipeline(BasePatentImportPipeline):
    """
    特許インポートパイプライン（Google Cloud Storage）

    Google Cloud StorageからPDFをダウンロードし、特許データを抽出してデータベースに登録します。
    """

    def __init__(
        self,
        base_url: str,
        bucket_name: str | None = None,
        credentials_path: str | None = None,
        console=None,
        verbose: bool = False,
    ):
        """
        コンストラクタ

        Args:
            base_url: MCPサーバーのURL
            bucket_name: GCSバケット名（未指定時は環境変数から取得）
            credentials_path: GCP認証情報ファイルパス（未指定時はデフォルト）
            console: リッチコンソール
            verbose: 詳細出力モード
        """

        super().__init__(base_url, console, verbose)

        # GCS初期化
        try:
            gcs_adapter = GCSAdapter(
                bucket_name=bucket_name,
                credentials_path=credentials_path,
            )
            self._gcs_service = GCSService(gcs_adapter)
            self._console.print(
                f"GCS接続成功: バケット={gcs_adapter._bucket_name}",
                style="dim",
            )
        except Exception as e:
            self._console.print(f"[ERROR] GCS初期化エラー: {e}", style="red")
            raise

    @override
    async def extract(
        self,
        pdf_binary: bytes,
        filename: str,
        temperature: float = 0.1,
        mode: ExtractionMode = ExtractionMode.TEXT,
    ) -> dict | None:
        """
        PDFバイナリから特許情報を抽出する

        Args:
            pdf_binary: PDFバイナリデータ
            filename: ファイル名（ログ表示用）
            temperature: 温度パラメータ
            mode: 抽出モード

        Returns:
            抽出された特許データ
        """

        self._console.print(
            f"読み込み完了: {filename} ({len(pdf_binary):,} bytes)",
            style="dim",
        )

        # 基底クラスの共通処理を呼び出し
        return await self._extract_from_binary(pdf_binary, temperature, mode)

    async def process_single_pdf(
        self,
        blob_name: str,
        temperature: float,
        overwrite: bool,
        mode: ExtractionMode = ExtractionMode.TEXT,
    ) -> bool:
        """
        GCSから単一PDFを処理する

        Args:
            blob_name: GCS内のPDFファイルパス
            temperature: 温度パラメータ
            overwrite: 上書きするか
            mode: 抽出モード（TEXT=Tesseract OCR+LLM, VISION=Vision API）

        Returns:
            True: 成功, False: 失敗
        """

        mode_labels = {
            ExtractionMode.TEXT: "Tesseract OCR+LLM",
            ExtractionMode.VISION: "Vision API",
        }
        mode_label = mode_labels.get(mode, "Unknown")

        self._console.print("特許PDFインポート処理 開始（GCS）", style="bold blue")
        self._console.print(f"PDFファイル: {blob_name}", style="dim")
        self._console.print(f"MCPサーバー: {self._base_url}", style="dim")
        self._console.print(f"温度パラメータ: {temperature}", style="dim")
        self._console.print(f"抽出モード: {mode_label}", style="dim")
        self._console.print(
            f"上書きモード: {'ON' if overwrite else 'OFF'}", style="dim"
        )

        # 履歴記録用の変数
        started_at = datetime.now()
        pdf_size_bytes = None
        patent_number = None
        patent_id = None
        claims_count = 0
        claim_items_count = 0
        error_message = None
        extraction_method: ExtractionMethod | None = None

        try:
            # GCSからPDFをダウンロード
            self._console.print(f"\nGCSからダウンロード中: {blob_name}", style="dim")
            pdf_binary = await self._gcs_service.download_pdf(blob_name)
            pdf_size_bytes = len(pdf_binary)

            # PDFから特許情報を抽出
            patent_data = await self.extract(
                pdf_binary,
                blob_name.split("/")[-1],  # ファイル名のみ抽出
                temperature,
                mode,
            )
            if not patent_data:
                error_message = "特許情報の抽出に失敗しました"
                self._console.print("\n[ERROR] 処理を中断しました", style="red")
                # エラー履歴を記録
                completed_at = datetime.now()
                self._save_history(
                    context=PatentImportContextEntity(
                        patent_id=None,
                        patent_number="UNKNOWN",
                        source_type=SourceType.GCS_PDF,
                        source_path=blob_name,
                        extraction_mode=mode,
                        extraction_method=extraction_method,
                        temperature=temperature,
                    ),
                    result=ImportResultEntity(
                        status=ImportStatus.ERROR,
                        is_overwrite=overwrite,
                        error_message=error_message,
                    ),
                    metrics=ImportMetricsEntity(
                        pdf_size_bytes=pdf_size_bytes,
                        started_at=started_at,
                        completed_at=completed_at,
                        processing_time_seconds=(
                            completed_at - started_at
                        ).total_seconds(),
                        claims_count=None,
                        claim_items_count=None,
                    ),
                )
                return False

            patent_code = patent_data.get("patent_code", "UNKNOWN")
            patent_number = patent_data.get("patent_number", "UNKNOWN")

            # 正規化済み特許番号が取得できない場合はオリジナル特許番号で代用
            if patent_code == "UNKNOWN":
                patent_code = patent_number

            # 実際の抽出方法を取得（Enum値に変換）
            extraction_method_str = patent_data.get("extraction_method")
            if extraction_method_str:
                try:
                    extraction_method = ExtractionMethod(extraction_method_str)
                except ValueError:
                    extraction_method = None
            else:
                extraction_method = None

            # 抽出結果を表示
            self._display_extracted_info(patent_data)
            claims_count = len(patent_data.get("claims", []))
            claim_items_count = sum(
                len(c.get("claim_items", [])) for c in patent_data.get("claims", [])
            )

            # データベースに保存
            success = self.save(patent_data, pdf_binary, overwrite)
            if not success:
                # 既存データがある場合はスキップとして記録
                completed_at = datetime.now()
                with self._get_db_session() as db:
                    existing = (
                        db.query(Patent)
                        .filter(Patent.patent_code == patent_code)
                        .first()
                    )
                    if existing:
                        # スキップ履歴を記録
                        self._save_history(
                            context=PatentImportContextEntity(
                                patent_id=existing.id,
                                patent_number=patent_number,
                                source_type=SourceType.GCS_PDF,
                                source_path=blob_name,
                                extraction_mode=mode,
                                extraction_method=extraction_method,
                                temperature=temperature,
                            ),
                            result=ImportResultEntity(
                                status=ImportStatus.SKIPPED,
                                is_overwrite=overwrite,
                                error_message="既に登録済み（上書きが無効）",
                            ),
                            metrics=ImportMetricsEntity(
                                pdf_size_bytes=pdf_size_bytes,
                                started_at=started_at,
                                completed_at=completed_at,
                                processing_time_seconds=(
                                    completed_at - started_at
                                ).total_seconds(),
                                claims_count=claims_count,
                                claim_items_count=claim_items_count,
                            ),
                        )
                    else:
                        error_message = "データベースへの保存に失敗しました"
                        self._console.print("\n[ERROR] 処理を中断しました", style="red")
                        self._save_history(
                            context=PatentImportContextEntity(
                                patent_id=None,
                                patent_number=patent_number,
                                source_type=SourceType.GCS_PDF,
                                source_path=blob_name,
                                extraction_mode=mode,
                                extraction_method=extraction_method,
                                temperature=temperature,
                            ),
                            result=ImportResultEntity(
                                status=ImportStatus.ERROR,
                                is_overwrite=overwrite,
                                error_message=error_message,
                            ),
                            metrics=ImportMetricsEntity(
                                pdf_size_bytes=pdf_size_bytes,
                                started_at=started_at,
                                completed_at=completed_at,
                                processing_time_seconds=(
                                    completed_at - started_at
                                ).total_seconds(),
                                claims_count=claims_count,
                                claim_items_count=claim_items_count,
                            ),
                        )

                return False

            # 成功時：特許IDを取得して履歴を記録
            with self._get_db_session() as db:
                patent = (
                    db.query(Patent).filter(Patent.patent_code == patent_code).first()
                )
                patent_id = patent.id if patent else None

            completed_at = datetime.now()

            # 成功履歴を記録
            self._save_history(
                context=PatentImportContextEntity(
                    patent_id=patent_id,
                    patent_number=patent_number,
                    source_type=SourceType.GCS,
                    source_path=blob_name,
                    extraction_mode=mode,
                    extraction_method=extraction_method,
                    temperature=temperature,
                ),
                result=ImportResultEntity(
                    status=ImportStatus.SUCCESS,
                    is_overwrite=overwrite,
                    error_message=None,
                ),
                metrics=ImportMetricsEntity(
                    pdf_size_bytes=pdf_size_bytes,
                    started_at=started_at,
                    completed_at=completed_at,
                    processing_time_seconds=(completed_at - started_at).total_seconds(),
                    claims_count=claims_count,
                    claim_items_count=claim_items_count,
                ),
            )

            self._console.print("\nすべての処理が完了しました", style="bold green")
            return True

        except FileNotFoundError as e:
            error_message = f"ファイルが見つかりません: {str(e)}"
            self._console.print(f"\n[ERROR] {error_message}", style="red")
            # エラー履歴を記録
            completed_at = datetime.now()
            self._save_history(
                context=PatentImportContextEntity(
                    patent_id=None,
                    patent_number="UNKNOWN",
                    source_type=SourceType.GCS,
                    source_path=blob_name,
                    extraction_mode=mode,
                    extraction_method=extraction_method,
                    temperature=temperature,
                ),
                result=ImportResultEntity(
                    status=ImportStatus.ERROR,
                    is_overwrite=overwrite,
                    error_message=error_message,
                ),
                metrics=ImportMetricsEntity(
                    pdf_size_bytes=pdf_size_bytes,
                    started_at=started_at,
                    completed_at=completed_at,
                    processing_time_seconds=(completed_at - started_at).total_seconds(),
                    claims_count=None,
                    claim_items_count=None,
                ),
            )
            return False
        except httpx.ReadTimeout:
            # タイムアウトエラーは特別扱い
            error_message = "処理がタイムアウトしました（20分以上）"
            self._console.print(f"\n[ERROR] {error_message}", style="red")
            self._console.print(
                "ヒント: 大きなPDFファイル（5MB超）では処理に時間がかかることがあります",
                style="yellow",
            )
            # エラー履歴を記録
            completed_at = datetime.now()
            self._save_history(
                context=PatentImportContextEntity(
                    patent_id=None,
                    patent_number=patent_number or "UNKNOWN",
                    source_type=SourceType.GCS,
                    source_path=blob_name,
                    extraction_mode=mode,
                    extraction_method=extraction_method,
                    temperature=temperature,
                ),
                result=ImportResultEntity(
                    status=ImportStatus.ERROR,
                    is_overwrite=overwrite,
                    error_message=error_message,
                ),
                metrics=ImportMetricsEntity(
                    pdf_size_bytes=pdf_size_bytes,
                    started_at=started_at,
                    completed_at=completed_at,
                    processing_time_seconds=(completed_at - started_at).total_seconds(),
                    claims_count=None,
                    claim_items_count=None,
                ),
            )
            return False
        except Exception as e:
            error_message = str(e)
            self._console.print(f"\n[ERROR] エラー: {error_message}", style="red")
            # verboseモードの時のみスタックトレースを表示
            if self._verbose:
                self._console.print(traceback.format_exc(), style="dim red")
            # エラー履歴を記録
            completed_at = datetime.now()
            self._save_history(
                context=PatentImportContextEntity(
                    patent_id=None,
                    patent_number=patent_number or "UNKNOWN",
                    source_type=SourceType.GCS,
                    source_path=blob_name,
                    extraction_mode=mode,
                    extraction_method=extraction_method,
                    temperature=temperature,
                ),
                result=ImportResultEntity(
                    status=ImportStatus.ERROR,
                    is_overwrite=overwrite,
                    error_message=error_message,
                ),
                metrics=ImportMetricsEntity(
                    pdf_size_bytes=pdf_size_bytes,
                    started_at=started_at,
                    completed_at=completed_at,
                    processing_time_seconds=(completed_at - started_at).total_seconds(),
                    claims_count=claims_count if claims_count > 0 else None,
                    claim_items_count=claim_items_count
                    if claim_items_count > 0
                    else None,
                ),
            )
            return False

    async def process_batch(
        self,
        prefix: str,
        temperature: float,
        overwrite: bool,
        mode: ExtractionMode = ExtractionMode.TEXT,
    ) -> dict[str, int]:
        """
        GCSから複数PDFを一括処理する

        Args:
            prefix: GCS内のプレフィックス
            temperature: 温度パラメータ
            overwrite: 上書きするか
            mode: 抽出モード

        Returns:
            処理統計（success, failed, skipped）
        """
        stats = {"success": 0, "failed": 0, "skipped": 0}

        try:
            # PDFファイルのリストを取得
            self._console.print(f"\nPDFファイルをリスト取得中: {prefix}", style="dim")
            pdf_files = await self._gcs_service.list_pdf_files(prefix)
            if not pdf_files:
                self._console.print("PDFファイルが見つかりません", style="yellow")
                return stats

            self._console.print(f"{len(pdf_files)} 件のPDFファイルを発見", style="dim")

            # 各ファイルを処理
            for idx, blob_name in enumerate(pdf_files, start=1):
                self._console.print(
                    f"\n{'=' * 80}\n[{idx}/{len(pdf_files)}] 処理中: {blob_name}\n{'=' * 80}",
                    style="bold",
                )

                try:
                    success = await self.process_single_pdf(
                        blob_name, temperature, overwrite, mode
                    )
                    if success:
                        stats["success"] += 1
                    else:
                        stats["skipped"] += 1

                except Exception as e:
                    self._console.print(f"[ERROR] エラー: {e}", style="red")
                    stats["failed"] += 1
                    # エラーが発生しても次のファイルを処理
                    continue

            # 処理統計を表示
            self._console.print("\n" + "=" * 80, style="bold")
            self._console.print("処理統計", style="bold cyan")

            table = Table(show_header=True, header_style="bold magenta")
            table.add_column("項目", style="cyan")
            table.add_column("件数", justify="right", style="green")

            table.add_row("成功", str(stats["success"]))
            table.add_row("スキップ", str(stats["skipped"]))
            table.add_row("失敗", str(stats["failed"]))
            table.add_row("合計", str(len(pdf_files)))

            self._console.print(table)
            return stats
        except Exception as e:
            self._console.print(f"\n[ERROR] バッチ処理エラー: {e}", style="red")
            self._console.print(traceback.format_exc(), style="dim red")
            return stats
