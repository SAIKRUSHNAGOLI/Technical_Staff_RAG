"""
特許インポートパイプライン（Azure Blob Storage - XML）

Azure Blob StorageからXMLをダウンロードし、特許情報を抽出・登録します。
"""

import traceback
from datetime import datetime

import httpx
from rich.table import Table
from typing_extensions import override

from app.api.application.parsers.patent import JplatpatXmlParser
from app.api.domain.entities.patent_import import (
    ImportMetricsEntity,
    ImportResultEntity,
    PatentImportContextEntity,
)
from app.api.infra.adapters import AzureBlobStorageAdapter
from app.api.infra.services import AzureBlobStorageService
from app.enums import ImportStatus, SourceType
from app.models import Patent

from .base_patent_import_pipeline import BasePatentImportPipeline

__all__ = [
    "AzureBlobPatentImportPipeline",
]


class AzureBlobPatentImportPipeline(BasePatentImportPipeline):
    """
    特許インポートパイプライン（Azure Blob Storage - XML）

    Azure Blob StorageからXMLをダウンロードし、特許データを抽出してデータベースに登録します。
    """

    def __init__(
        self,
        base_url: str,
        container_name: str | None = None,
        connection_string: str | None = None,
        console=None,
        verbose: bool = False,
    ):
        """
        コンストラクタ

        Args:
            base_url: MCPサーバーのURL
            container_name: Azure Blob Storageコンテナ名（未指定時は環境変数から取得）
            connection_string: Azure Storage接続文字列（未指定時は環境変数から取得）
            console: リッチコンソール
            verbose: 詳細出力モード
        """

        super().__init__(base_url, console, verbose)

        # Azure Blob Storage初期化
        try:
            blob_adapter = AzureBlobStorageAdapter(
                container_name=container_name,
                connection_string=connection_string,
            )
            self._blob_service = AzureBlobStorageService(blob_adapter)
            self._console.print(
                f"Azure Blob Storage接続成功: コンテナ={blob_adapter._container_name}",
                style="dim",
            )
        except Exception as e:
            self._console.print(
                f"[ERROR] Azure Blob Storage初期化エラー: {e}", style="red"
            )
            raise

        # XMLパーサー初期化
        self._xml_parser = JplatpatXmlParser()

    @override
    async def extract(
        self,
        xml_binary: bytes,
        filename: str,
        temperature: float = 0.1,
        mode=None,  # XMLの場合は未使用
    ) -> dict | None:
        """
        XMLバイナリから特許情報を抽出する

        Args:
            xml_binary: XMLバイナリデータ
            filename: ファイル名（ログ表示用）
            temperature: 温度パラメータ（未使用）
            mode: 抽出モード（未使用）

        Returns:
            抽出された特許データ
        """

        self._console.print(
            f"読み込み完了: {filename} ({len(xml_binary):,} bytes)",
            style="dim",
        )

        try:
            # XMLをパース
            xml_content = xml_binary.decode("utf-8")
            parsed_data = self._xml_parser.parse(xml_content)

            # BasePatentImportPipeline形式に変換
            patent_data = {
                "patent_number": parsed_data["patent_number"],
                "patent_code": parsed_data["patent_number"],  # XMLの場合は同じ
                "kind_code": parsed_data.get("kind_code"),
                "title": parsed_data["title"],
                "summary": parsed_data["summary"],
                "claims": [],  # 後で変換
                "extraction_method": None,  # XMLの場合は抽出技術は不使用
                "application_date": parsed_data.get("application_date"),
                "publication_date": parsed_data.get("publication_date"),
                "registration_date": parsed_data.get("registration_date"),
                "applicant": parsed_data.get("applicant"),
                "inventor": parsed_data.get("inventor"),
            }

            # 請求項をパース（個別請求項リストを使用）
            claims_list = parsed_data.get("claims_list", [])
            if claims_list:
                patent_data["claims"] = [
                    {
                        "claim_number": claim["claim_number"],
                        "claim_text": claim["claim_text"],
                        "claim_type": claim["claim_type"],
                        "claim_items": [],  # XMLでは構成要素は抽出しない
                    }
                    for claim in claims_list
                ]

            return patent_data
        except Exception as e:
            self._console.print(
                f"[ERROR] XML解析エラー: {e}",
                style="red",
            )
            if self._verbose:
                self._console.print(traceback.format_exc(), style="dim red")

            return None

    async def process_single_xml(
        self,
        blob_name: str,
        temperature: float,
        overwrite: bool,
    ) -> bool:
        """
        Azure Blob Storageから単一XMLを処理する

        Args:
            blob_name: Blob Storage内のXMLファイルパス
            temperature: 温度パラメータ（XMLでは未使用）
            overwrite: 上書きするか

        Returns:
            True: 成功, False: 失敗
        """

        self._console.print(
            "特許XMLインポート処理 開始（Azure Blob Storage）", style="bold blue"
        )
        self._console.print(f"XMLファイル: {blob_name}", style="dim")
        self._console.print(f"MCPサーバー: {self._base_url}", style="dim")
        self._console.print(
            f"上書きモード: {'ON' if overwrite else 'OFF'}", style="dim"
        )

        # 履歴記録用の変数
        started_at = datetime.now()
        xml_size_bytes = None
        patent_number = None
        patent_id = None
        claims_count = 0
        claim_items_count = 0
        error_message = None
        extraction_method = None  # XMLの場合は抽出技術は不使用

        try:
            # Azure Blob StorageからXMLをダウンロード
            self._console.print(
                f"\nAzure Blob Storageからダウンロード中: {blob_name}", style="dim"
            )
            xml_binary = await self._blob_service.download_xml(blob_name)
            xml_size_bytes = len(xml_binary)

            # XMLから特許情報を抽出
            patent_data = await self.extract(
                xml_binary,
                blob_name.split("/")[-1],  # ファイル名のみ抽出
                temperature,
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
                        source_type=SourceType.AZURE_BLOB_XML,
                        source_path=blob_name,
                        extraction_mode=None,
                        extraction_method=extraction_method,
                        temperature=temperature,
                    ),
                    result=ImportResultEntity(
                        status=ImportStatus.ERROR,
                        is_overwrite=overwrite,
                        error_message=error_message,
                    ),
                    metrics=ImportMetricsEntity(
                        pdf_size_bytes=xml_size_bytes,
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

            # 抽出結果を表示
            self._display_extracted_info(patent_data)
            claims_count = len(patent_data.get("claims", []))
            claim_items_count = sum(
                len(c.get("claim_items", [])) for c in patent_data.get("claims", [])
            )

            # データベースに保存（PDFバイナリの代わりにXMLバイナリを渡す）
            success = self.save(patent_data, xml_binary, overwrite)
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
                                source_type=SourceType.AZURE_BLOB_XML,
                                source_path=blob_name,
                                extraction_mode=None,
                                extraction_method=extraction_method,
                                temperature=temperature,
                            ),
                            result=ImportResultEntity(
                                status=ImportStatus.SKIPPED,
                                is_overwrite=overwrite,
                                error_message="既に登録済み（上書きが無効）",
                            ),
                            metrics=ImportMetricsEntity(
                                pdf_size_bytes=xml_size_bytes,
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
                                source_type=SourceType.AZURE_BLOB_XML,
                                source_path=blob_name,
                                extraction_mode=None,
                                extraction_method=extraction_method,
                                temperature=temperature,
                            ),
                            result=ImportResultEntity(
                                status=ImportStatus.ERROR,
                                is_overwrite=overwrite,
                                error_message=error_message,
                            ),
                            metrics=ImportMetricsEntity(
                                pdf_size_bytes=xml_size_bytes,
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
                    source_type=SourceType.AZURE_BLOB_XML,
                    source_path=blob_name,
                    extraction_mode=None,
                    extraction_method=extraction_method,
                    temperature=temperature,
                ),
                result=ImportResultEntity(
                    status=ImportStatus.SUCCESS,
                    is_overwrite=overwrite,
                    error_message=None,
                ),
                metrics=ImportMetricsEntity(
                    pdf_size_bytes=xml_size_bytes,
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
                    source_type=SourceType.AZURE_BLOB,
                    source_path=blob_name,
                    extraction_mode=None,
                    extraction_method=extraction_method,
                    temperature=temperature,
                ),
                result=ImportResultEntity(
                    status=ImportStatus.ERROR,
                    is_overwrite=overwrite,
                    error_message=error_message,
                ),
                metrics=ImportMetricsEntity(
                    pdf_size_bytes=xml_size_bytes,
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
            # エラー履歴を記録
            completed_at = datetime.now()
            self._save_history(
                context=PatentImportContextEntity(
                    patent_id=None,
                    patent_number=patent_number or "UNKNOWN",
                    source_type=SourceType.AZURE_BLOB,
                    source_path=blob_name,
                    extraction_mode=None,
                    extraction_method=extraction_method,
                    temperature=temperature,
                ),
                result=ImportResultEntity(
                    status=ImportStatus.ERROR,
                    is_overwrite=overwrite,
                    error_message=error_message,
                ),
                metrics=ImportMetricsEntity(
                    pdf_size_bytes=xml_size_bytes,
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
                    source_type=SourceType.AZURE_BLOB,
                    source_path=blob_name,
                    extraction_mode=None,
                    extraction_method=extraction_method,
                    temperature=temperature,
                ),
                result=ImportResultEntity(
                    status=ImportStatus.ERROR,
                    is_overwrite=overwrite,
                    error_message=error_message,
                ),
                metrics=ImportMetricsEntity(
                    pdf_size_bytes=xml_size_bytes,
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
        skip_existing: bool = True,
    ) -> dict[str, int]:
        """
        Azure Blob Storageから複数XMLを一括処理する

        Args:
            prefix: Blob Storage内のプレフィックス
            temperature: 温度パラメータ（XMLでは未使用）
            overwrite: 上書きするか
            skip_existing: 既存ファイルをスキップするか（デフォルト: True）

        Returns:
            処理統計（success, failed, skipped）
        """

        stats = {"success": 0, "failed": 0, "skipped": 0}
        try:
            # XMLファイルのリストを取得
            self._console.print(f"\nXMLファイルをリスト取得中: {prefix}", style="dim")
            all_xml_files = await self._blob_service.list_xml_files(prefix)
            if not all_xml_files:
                self._console.print("XMLファイルが見つかりません", style="yellow")
                return stats

            self._console.print(
                f"{len(all_xml_files)} 件のXMLファイルを発見", style="dim"
            )
            # 差分検出
            if skip_existing:
                self._console.print("\n既存ファイルのチェック中...", style="dim")
                processed_files = self.get_processed_files(
                    source_type=SourceType.AZURE_BLOB_XML,
                    status=ImportStatus.SUCCESS,
                )
                xml_files = [f for f in all_xml_files if f not in processed_files]
                skipped_count = len(all_xml_files) - len(xml_files)
                if skipped_count > 0:
                    self._console.print(
                        f"既に処理済み: {skipped_count} 件 → スキップ",
                        style="yellow",
                    )
                    stats["skipped"] = skipped_count

                self._console.print(f"処理対象: {len(xml_files)} 件", style="bold cyan")
                if not xml_files:
                    self._console.print("\n全てのファイルが処理済みです", style="green")
                    return stats
            else:
                xml_files = all_xml_files
                self._console.print(
                    f"処理対象: {len(xml_files)} 件（既存ファイルもチェック）",
                    style="bold cyan",
                )

            # 各ファイルを処理
            for idx, blob_name in enumerate(xml_files, start=1):
                self._console.print(
                    f"\n{'=' * 80}\n[{idx}/{len(xml_files)}] 処理中: {blob_name}\n{'=' * 80}",
                    style="bold",
                )

                try:
                    success = await self.process_single_xml(
                        blob_name, temperature, overwrite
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
            table.add_row("合計", str(len(xml_files)))

            self._console.print(table)

            return stats
        except Exception as e:
            self._console.print(f"\n[ERROR] バッチ処理エラー: {e}", style="red")
            self._console.print(traceback.format_exc(), style="dim red")
            return stats
