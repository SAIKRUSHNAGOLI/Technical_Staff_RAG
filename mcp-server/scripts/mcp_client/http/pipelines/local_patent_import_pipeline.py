"""
特許インポートパイプライン（ローカルファイル）

ローカルファイルシステムからPDFを読み込み、特許情報を抽出・登録します。
"""

import traceback
from datetime import datetime
from pathlib import Path

import httpx
from typing_extensions import override

from app.api.domain.entities.patent_import import (
    ImportMetricsEntity,
    ImportResultEntity,
    PatentImportContextEntity,
)
from app.enums import ExtractionMethod, ExtractionMode, ImportStatus, SourceType
from app.models import Patent

from .base_patent_import_pipeline import BasePatentImportPipeline

__all__ = [
    "LocalPatentImportPipeline",
]


class LocalPatentImportPipeline(BasePatentImportPipeline):
    """
    特許インポートパイプライン（ローカルファイル）

    ローカルファイルから特許データを抽出し、データベースに登録します。
    """

    @override
    async def extract(
        self,
        pdf_path: Path,
        temperature: float = 0.1,
        mode: ExtractionMode = ExtractionMode.TEXT,
    ) -> dict | None:
        """
        ローカルPDFファイルから特許情報を抽出する

        Args:
            pdf_path: PDFファイルパス
            temperature: 温度パラメータ
            mode: 抽出モード

        Returns:
            特許データ
        """

        self._console.print(f"\nPDFファイルを読み込み中: {pdf_path}", style="dim")
        if not pdf_path.exists():
            self._console.print(
                f"[ERROR] ファイルが見つかりません: {pdf_path}", style="red"
            )
            return None

        # PDFを読み込み
        with open(pdf_path, "rb") as f:
            pdf_binary = f.read()

        self._console.print(f"読み込み完了 ({len(pdf_binary):,} bytes)", style="dim")

        # 基底クラスの共通処理を呼び出し
        return await self._extract_from_binary(pdf_binary, temperature, mode)

    async def run(
        self,
        pdf_path: Path,
        temperature: float,
        overwrite: bool,
        mode: ExtractionMode = ExtractionMode.TEXT,
    ) -> bool:
        """
        メイン処理を実行する

        Args:
            pdf_path: PDFファイルパス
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
        self._console.print(
            "特許PDFインポート処理 開始（ローカルファイル）", style="bold blue"
        )
        self._console.print(f"PDFファイル: {pdf_path}", style="dim")
        self._console.print(f"MCPサーバー: {self._base_url}", style="dim")
        self._console.print(f"温度パラメータ: {temperature}", style="dim")
        self._console.print(f"抽出モード: {mode_label}", style="dim")
        self._console.print(
            f"上書きモード: {'ON' if overwrite else 'OFF'}", style="dim"
        )

        # 履歴記録用の変数
        started_at = datetime.now()
        pdf_size_bytes = pdf_path.stat().st_size if pdf_path.exists() else None
        patent_number = None
        patent_id = None
        claims_count = 0
        claim_items_count = 0
        error_message = None
        extraction_method: ExtractionMethod | None = None

        try:
            # PDFファイルを読み込み
            with open(pdf_path, "rb") as f:
                pdf_binary = f.read()

            # PDFから特許情報を抽出
            patent_data = await self.extract(
                pdf_path,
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
                        source_type=SourceType.LOCAL_PDF,
                        source_path=str(pdf_path),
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

            # 抽出方法を取得（Enum値に変換）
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
                                source_type=SourceType.LOCAL_PDF,
                                source_path=str(pdf_path),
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
                        # 本当のエラー
                        error_message = "データベースへの保存に失敗しました"
                        self._console.print("\n[ERROR] 処理を中断しました", style="red")
                        self._save_history(
                            context=PatentImportContextEntity(
                                patent_id=None,
                                patent_number=patent_number,
                                source_type=SourceType.LOCAL_PDF,
                                source_path=str(pdf_path),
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
                    source_type=SourceType.LOCAL,
                    source_path=str(pdf_path),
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
                    source_type=SourceType.LOCAL,
                    source_path=str(pdf_path),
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
                    source_type=SourceType.LOCAL,
                    source_path=str(pdf_path),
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
