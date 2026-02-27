#!/usr/bin/env python3
"""
特許PDFデータ投入器

Azure Blob StorageからPDFファイルを取得し、
パース・ベクトル化してAzure AI Searchに投入します。

PDF処理フォールバック:
    1. PatentNumberExtractor (特許番号抽出)
    2. PyMuPDF (埋め込みテキスト抽出)
    3. Tesseract OCR (画像からOCR)
    TODO: 4. Vision API (AI解析)

Usage:
    cd mcp-server
    # 環境変数から自動取得
    docker compose exec app python scripts/data/ingestion/patent_pdf_ingester.py --purpose clearance --prefix sample-pdfs/
    docker compose exec app python scripts/data/ingestion/patent_pdf_ingester.py --purpose whitespace --prefix sample-pdfs/

    # 明示的に指定（従来の方法）
    docker compose exec app python scripts/data/ingestion/patent_pdf_ingester.py --container clearance-patents --index-name patents-clearance-index --prefix sample-pdfs/
"""

import asyncio
import logging
import sys
import time
from datetime import datetime
from typing import Any, TypedDict

import fitz  # PyMuPDF
import typer
from azure.core.credentials import AzureKeyCredential
from azure.search.documents import SearchClient
from azure.storage.blob import BlobServiceClient, ContainerClient
from rich.console import Console

from app.api.application.prompt_builders.patent import ClaimItemExtractPromptBuilder
from app.api.application.services.patent import (
    ClaimItemExtractionService,
    PdfImageExtractionService,
)
from app.api.domain.entities.patent import ExtractedImageEntity
from app.api.infra.adapters import AzureOpenAIAdapter
from app.api.infra.services import PatentNumberExtractor
from app.core.config import settings
from app.decorators.access_control import private
from app.utils import PatentMetadataLoader
from app.utils.patent_utils import truncate_by_tokens

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)

logger = logging.getLogger(__name__)

# CLI アプリケーション
app = typer.Typer(help="特許PDFデータ投入器")
console = Console()

__all__ = [
    "PatentPdfIngester",
]


def _resolve_data_source(
    container: str | None,
    index_name: str | None,
    purpose: str | None,
) -> tuple[str, str]:
    """
    データソース（コンテナ名とインデックス名）を解決する

    優先順位: --container / --index-name > --purpose > エラー

    Args:
        container: 明示的に指定されたコンテナ名
        index_name: 明示的に指定されたインデックス名
        purpose: 用途 (clearance/whitespace)

    Returns:
        (コンテナ名, インデックス名) のタプル

    Raises:
        ValueError: 無効な purpose が指定された場合、または必要な情報が不足している場合
    """
    resolved_container = None
    resolved_index = None

    # purpose から環境変数を取得
    if purpose == "clearance":
        resolved_container = settings.AZURE_STORAGE_CLEARANCE_CONTAINER_NAME
        resolved_index = settings.AZURE_SEARCH_CLEARANCE_INDEX_NAME
    elif purpose == "whitespace":
        resolved_container = settings.AZURE_STORAGE_WHITESPACE_CONTAINER_NAME
        resolved_index = settings.AZURE_SEARCH_WHITESPACE_INDEX_NAME
    elif purpose is not None:
        raise ValueError(
            f"Invalid purpose: {purpose}. Must be 'clearance' or 'whitespace'."
        )

    # 明示的に指定された場合は上書き
    if container:
        resolved_container = container
    if index_name:
        resolved_index = index_name

    # 最終チェック
    if not resolved_container:
        raise ValueError(
            "Container name must be specified either via --container or --purpose option."
        )
    if not resolved_index:
        raise ValueError(
            "Index name must be specified either via --index-name or --purpose option."
        )

    return resolved_container, resolved_index


class IngestionStats(TypedDict):
    """
    投入処理の統計情報

    Attributes:
        total_files: 対象ファイル数
        processed_files: 処理成功ファイル数
        skipped_files: スキップファイル数
        failed_files: 失敗ファイル数
        ingested_documents: 投入完了ドキュメント数
    """

    total_files: int
    processed_files: int
    skipped_files: int
    failed_files: int
    ingested_documents: int


class PatentPdfIngester:
    """
    特許PDFデータ投入器

    Azure Blob StorageからPDFファイルを取得し、
    パース・ベクトル化してAzure AI Searchに投入します。

    依存関係:
    - container_client: Azure Blob Storageコンテナクライアント
    - search_client: Azure AI Searchクライアント
    - openai_adapter: Azure OpenAI Adapter
    - patent_number_extractor: 特許番号抽出器
    """

    def __init__(
        self,
        container_client: ContainerClient,
        search_client: SearchClient,
        openai_adapter: AzureOpenAIAdapter,
        patent_number_extractor: PatentNumberExtractor,
        metadata_csv_path: str | None = None,
        prefix: str = "",
        batch_size: int = 1000,
        skip_existing: bool = False,
        max_files: int | None = None,
        force_reimport: bool = False,
        max_concurrent: int = 5,
        start_index: int | None = None,
        end_index: int | None = None,
    ) -> None:
        """
        コンストラクタ

        Args:
            container_client: Azure Blob Storageコンテナクライアント
            search_client: Azure AI Searchクライアント
            openai_adapter: Azure OpenAI Adapter
            patent_number_extractor: 特許番号抽出器
            metadata_csv_path: メタデータCSVファイルのパス（オプション）
            prefix: PDFファイルのプレフィックス（フォルダ指定）
            batch_size: バッチサイズ
            skip_existing: 既存データをスキップ
            max_files: 処理する最大ファイル数（テスト用）
            force_reimport: 強制インポート
            max_concurrent: 最大並列処理数（デフォルト: 5）
            start_index: 処理開始ファイル番号（1始まり、包含的、複数プロセス並列実行時に使用）
            end_index: 処理終了ファイル番号（1始まり、包含的、複数プロセス並列実行時に使用）
        """
        self._container_client = container_client
        self._search_client = search_client
        self._openai_adapter = openai_adapter
        self._patent_number_extractor = patent_number_extractor
        self._prefix = prefix
        self._batch_size = batch_size
        self._skip_existing = skip_existing
        self._max_files = max_files
        self._force_reimport = force_reimport
        self._max_concurrent = max_concurrent
        self._start_index = start_index
        self._end_index = end_index

        # メタデータローダーの初期化（ベストエフォート）
        self._metadata_loader: PatentMetadataLoader | None = None
        if metadata_csv_path:
            try:
                self._metadata_loader = PatentMetadataLoader(metadata_csv_path)
                logger.info(
                    f"メタデータCSVを読み込みました: {self._metadata_loader.get_stats()['total_records']}件"
                )
            except Exception as e:
                logger.warning(f"メタデータCSVの読み込みに失敗しました: {e}")
                logger.warning("メタデータなしで処理を続行します")

        # 構成要件抽出サービスを初期化
        prompt_builder = ClaimItemExtractPromptBuilder()
        self._claim_item_extraction_service = ClaimItemExtractionService(
            openai_adapter=openai_adapter,
            prompt_builder=prompt_builder,
        )

        # 構成要件抽出の並列数制限（レート制限対策）
        self._claim_extraction_semaphore = asyncio.Semaphore(max_concurrent * 2)

        # 並列処理制御
        self._semaphore = asyncio.Semaphore(max_concurrent)
        self._document_buffer: list[dict[str, Any]] = []
        self._buffer_lock = asyncio.Lock()

        # 統計情報
        self._stats: IngestionStats = {
            "total_files": 0,
            "processed_files": 0,
            "skipped_files": 0,
            "failed_files": 0,
            "ingested_documents": 0,
        }
        self._stats_lock = asyncio.Lock()

        # エラーログ
        self._error_log: list[dict[str, str]] = []
        self._error_lock = asyncio.Lock()

        # Blob Storageのプレフィックス設定（画像保存用）
        self._image_prefix = "patents"  # または設定から取得

    @private
    async def _process_single_file(
        self,
        file_info: dict[str, str | datetime],
        idx: int,
        total: int,
    ) -> dict[str, Any] | None:
        """
        1ファイルを処理する（並列実行用）

        Args:
            file_info: ファイル情報（name, last_modified）
            idx: ファイルインデックス
            total: 総ファイル数

        Returns:
            処理済みドキュメント、スキップまたはエラー時はNone
        """

        blob_name = file_info["name"]
        file_start_time = time.time()

        # 並列実行の可視化のため、セマフォ取得前にログ出力
        logger.info(f"[{idx}/{total}] 処理開始: {blob_name}")

        async with self._semaphore:
            try:
                # PDFをダウンロードして解析
                pdf_binary = await self._download_pdf(blob_name)

                # PDFファイル名から特許番号を抽出
                filename = blob_name.split("/")[-1]
                extraction_result = await self._patent_number_extractor.extract_patent_number(
                    pdf_binary=pdf_binary,
                    filename=filename,
                )

                patent_code = extraction_result.get("patent_code", "")
                patent_number = extraction_result.get("patent_number", "")

                if not patent_code or patent_code.startswith("UNKNOWN_"):
                    # 特許番号抽出失敗
                    logger.warning(
                        f"特許番号抽出失敗: {blob_name} "
                        f"(method={extraction_result.get('extraction_method')}, "
                        f"confidence={extraction_result.get('confidence')})"
                    )
                    async with self._stats_lock:
                        self._stats["failed_files"] += 1
                    return None

                # 差分判定
                should_process, reason = await self._should_process_file(patent_code)
                if not should_process:
                    # スキップ
                    async with self._stats_lock:
                        self._stats["skipped_files"] += 1

                    logger.debug(f"スキップ: {blob_name} (理由: {reason})")
                    return None

                # 処理対象
                logger.debug(f"処理対象: {blob_name} (理由: {reason})")

                # PDFから特許データを抽出
                patent_data = await self._extract_patent_data_from_pdf(
                    pdf_binary=pdf_binary,
                    patent_code=patent_code,
                    patent_number=patent_number,
                )

                vector = await self._create_embedding(patent_data)
                document = await self._create_document(patent_data, vector)

                async with self._stats_lock:
                    self._stats["processed_files"] += 1

                processing_time = time.time() - file_start_time
                logger.debug(
                    f"処理成功: {blob_name} "
                    f"(特許番号: {patent_number}, 処理時間: {processing_time:.2f}秒)"
                )

                return document
            except Exception as e:
                # 特許番号を取得（抽出できている場合）
                patent_number = "UNKNOWN"
                try:
                    if extraction_result:
                        patent_number = extraction_result.get("patent_number", "UNKNOWN")
                except Exception:
                    pass

                logger.error(
                    f"処理失敗: {blob_name} "
                    f"(特許番号: {patent_number}, エラー: {str(e)})"
                )

                async with self._stats_lock:
                    self._stats["failed_files"] += 1

                async with self._error_lock:
                    self._error_log.append(
                        {
                            "file": blob_name,
                            "error": str(e),
                        }
                    )

                return None

    @private
    async def _add_to_buffer(self, document: dict[str, Any]) -> None:
        """
        ドキュメントをバッファに追加する（スレッドセーフ）

        Args:
            document: ドキュメント
        """

        async with self._buffer_lock:
            self._document_buffer.append(document)
            # バッチサイズに達したら投入
            if len(self._document_buffer) >= self._batch_size:
                await self._flush_buffer()

    @private
    async def _flush_buffer(self) -> None:
        """
        バッファ内のドキュメントを投入する
        """

        if not self._document_buffer:
            return

        documents_to_ingest = self._document_buffer.copy()
        self._document_buffer.clear()

        await self._ingest_documents(documents_to_ingest)

    async def run(self) -> None:
        """
        データ投入処理を実行する
        """

        logger.info("=" * 60)
        logger.info("特許PDFデータ投入処理を開始します")
        logger.info("=" * 60)
        logger.info(f"プレフィックス: {self._prefix or '(なし)'}")
        logger.info(f"バッチサイズ: {self._batch_size}")
        logger.info(f"既存データスキップ: {self._skip_existing}")
        logger.info(f"強制再処理: {self._force_reimport}")
        logger.info(f"最大並列処理数: {self._max_concurrent}")
        if self._max_files:
            logger.info(f"最大ファイル数: {self._max_files} (テストモード)")

        logger.info("=" * 60)
        start_time = time.time()
        try:
            # PDFファイル一覧とメタデータを取得
            pdf_files = await self._list_pdf_files_with_metadata()
            if not pdf_files:
                logger.warning("処理対象のPDFファイルが見つかりませんでした")
                return

            logger.info(f"検出ファイル数: {len(pdf_files):,} 件")
            logger.info(f"並列処理を開始します（最大{self._max_concurrent:,} 並列）")

            # チャンク単位で並列処理（メモリ効率とログの可視化）
            total_files = len(pdf_files)
            for chunk_start in range(0, total_files, self._max_concurrent):
                chunk_end = min(chunk_start + self._max_concurrent, total_files)
                chunk = pdf_files[chunk_start:chunk_end]

                logger.info(
                    f"処理中 [{chunk_start + 1:,} - {chunk_end:,} / {total_files:,} ] "
                    f"({len(chunk):,} ファイル並列)"
                )

                # チャンク内のタスクを作成
                tasks = [
                    self._process_single_file(
                        file_info, chunk_start + idx + 1, total_files
                    )
                    for idx, file_info in enumerate(chunk)
                ]

                # チャンクを並列実行（エラーも返却）
                results = await asyncio.gather(*tasks, return_exceptions=True)

                # 成功したドキュメントをバッファに追加
                for result in results:
                    if isinstance(result, Exception):
                        # 例外が発生した場合（すでにログ済み）
                        continue
                    elif result is not None:
                        # ドキュメントが返却された場合（処理成功）
                        await self._add_to_buffer(result)

            # 残りのドキュメントを投入
            async with self._buffer_lock:
                if self._document_buffer:
                    await self._flush_buffer()

        except Exception as e:
            logger.error(f"投入処理でエラーが発生しました: {e}")
            raise
        finally:
            # 結果サマリー表示
            elapsed_time = time.time() - start_time
            self._print_summary(elapsed_time)

    @private
    async def _list_pdf_files_with_metadata(
        self,
    ) -> list[dict[str, str | datetime]]:
        """
        Blob StorageからPDFファイル一覧とメタデータを取得する

        Returns:
            PDFファイル情報のリスト（name, last_modified）
        """

        logger.info("PDFファイル一覧を取得中...")
        pdf_files = []
        blob_list = self._container_client.list_blobs(name_starts_with=self._prefix)
        for blob in blob_list:
            if blob.name.lower().endswith(".pdf"):
                pdf_files.append(
                    {
                        "name": blob.name,
                        "last_modified": blob.last_modified,
                    }
                )
                # 最大ファイル数チェック
                if self._max_files and len(pdf_files) >= self._max_files:
                    logger.info(f"最大ファイル数({self._max_files:,})に達しました")
                    break

        # 複数プロセス並列実行のため、ファイル名で明示的にソート（順序を保証）
        pdf_files.sort(key=lambda x: x["name"])

        # 範囲指定がある場合、スライスする
        # ユーザー入力（1始まり、包含的）をPythonインデックス（0始まり、排他的）に変換
        if self._start_index is not None or self._end_index is not None:
            # 1始まり → 0始まりに変換
            start = (self._start_index - 1) if self._start_index else 0
            # 包含的にするためendはそのまま使用（files[0:3]でファイル1,2,3を取得）
            end = self._end_index if self._end_index else None

            original_count = len(pdf_files)
            pdf_files = pdf_files[start:end]

            start_display = self._start_index or 1
            end_display = self._end_index or "末尾"
            logger.info(
                f"範囲指定適用: {original_count:,}件 → {len(pdf_files):,}件 "
                f"（ファイル{start_display} 〜 {end_display}、両端を含む）"
            )

        self._stats["total_files"] = len(pdf_files)
        return pdf_files

    @private
    async def _check_patent_exists_in_index(self, patent_code: str) -> bool:
        """
        インデックスに特許が存在するかチェックする

        Args:
            patent_code: 特許コード（例: JP7748603A）

        Returns:
            True: 存在する, False: 存在しない
        """

        try:
            # インデックスを検索する
            results = await asyncio.to_thread(
                self._search_client.search,
                search_text="*",
                filter=f"patent_code eq '{patent_code}'",
                top=1,
            )
            # 結果が1件以上あれば存在する
            result_list = list(results)
            return len(result_list) > 0
        except Exception as e:
            logger.warning(f"インデックス検索エラー: {str(e)}")
            return False

    @private
    async def _should_process_file(
        self,
        patent_code: str,
    ) -> tuple[bool, str]:
        """
        ファイルを処理すべきかどうかを判定する

        Args:
            patent_code: 特許コード（例: JP7748603A）

        Returns:
            (True: 処理すべき, False: 処理しない, 理由)
        """

        # 強制再処理モード
        if self._force_reimport:
            return True, "force_reimport"

        # インデックスに存在するかチェック
        exists = await self._check_patent_exists_in_index(patent_code)
        if exists:
            return False, "already_exists"
        else:
            return True, "new_file"

    @private
    async def _download_pdf(self, blob_name: str) -> bytes:
        """
        Blob StorageからPDFファイルをダウンロードする

        Args:
            blob_name: Blob名

        Returns:
            PDFバイナリデータ
        """

        blob_client = self._container_client.get_blob_client(blob_name)
        download_stream = await asyncio.to_thread(blob_client.download_blob)
        pdf_binary = download_stream.readall()
        return pdf_binary

    @private
    async def _extract_claims_list_from_text(
        self,
        claims_text: str,
    ) -> list[dict[str, Any]]:
        """
        claimsテキストからclaims_listを生成する

        Args:
            claims_text: 請求項テキスト

        Returns:
            請求項リスト
        """
        import re

        if not claims_text or not claims_text.strip():
            return []

        claims_list = []
        # 「請求項1」「請求項２」などのパターンで分割
        claim_pattern = r"請求項[０-９0-9]+"
        matches = list(re.finditer(claim_pattern, claims_text))

        if not matches:
            # パターンが見つからない場合は、簡易的に1つの請求項として扱う
            if claims_text.strip():
                claims_list.append({
                    "claim_number": "1",
                    "claim_text": claims_text.strip(),
                    "claim_type": "independent",
                    "dependent_claim_numbers": [],
                })
            return claims_list

        for i, match in enumerate(matches):
            start_pos = match.start()
            end_pos = matches[i + 1].start() if i + 1 < len(matches) else len(claims_text)
            claim_text = claims_text[start_pos:end_pos].strip()

            # 請求項番号を抽出
            claim_number_match = re.search(r"請求項([０-９0-9]+)", claim_text)
            if claim_number_match:
                claim_number = claim_number_match.group(1)
                # 全角数字を半角に変換
                claim_number = claim_number.translate(
                    str.maketrans("０１２３４５６７８９", "0123456789")
                )

                # 請求項テキストの検証: 空または短すぎる場合はスキップ
                # 請求項番号だけ（例: "請求項14"）の場合はスキップ
                claim_text_without_number = re.sub(
                    r"請求項[０-９0-9]+", "", claim_text
                ).strip()

                if not claim_text_without_number or len(claim_text_without_number) < 10:
                    logger.warning(
                        f"請求項{claim_number}のテキストが空または短すぎます（スキップ）: "
                        f"'{claim_text[:100]}...'"
                    )
                    continue

                # 従属請求項の判定
                claim_type = "independent"
                dependent_claim_numbers = []
                if re.search(r"請求項[０-９0-9]", claim_text):
                    claim_type = "dependent"
                    dependent_matches = re.findall(r"請求項([０-９0-9]+)", claim_text)
                    for dep_match in dependent_matches:
                        dep_num = dep_match.translate(
                            str.maketrans("０１２３４５６７８９", "0123456789")
                        )
                        if dep_num.isdigit() and dep_num != claim_number:
                            dependent_claim_numbers.append(int(dep_num))
                    dependent_claim_numbers = sorted(set(dependent_claim_numbers))

                claims_list.append({
                    "claim_number": claim_number,
                    "claim_text": claim_text,
                    "claim_type": claim_type,
                    "dependent_claim_numbers": dependent_claim_numbers,
                })

        return claims_list

    @private
    async def _extract_claim_items(
        self,
        claim_text: str,
        max_retries: int = 3,
    ) -> list[dict[str, Any]]:
        """
        請求項テキストから構成要件を抽出する（レート制限対策付き）

        Args:
            claim_text: 請求項テキスト
            max_retries: 最大リトライ回数

        Returns:
            構成要件リスト
        """
        if not claim_text or not claim_text.strip():
            return []

        async with self._claim_extraction_semaphore:
            for attempt in range(1, max_retries + 1):
                try:
                    claim_items = await self._claim_item_extraction_service.extract(
                        claim_text
                    )
                    return claim_items
                except Exception as e:
                    error_str = str(e)
                    claim_preview = (
                        claim_text[:100] + "..."
                        if len(claim_text) > 100
                        else claim_text
                    )
                    # 429エラー（レート制限）の場合はリトライ
                    if "429" in error_str or "RateLimitReached" in error_str:
                        if attempt < max_retries:
                            wait_time = 2**attempt  # 指数バックオフ: 2, 4, 8秒
                            logger.warning(
                                f"レート制限エラー（リトライ {attempt}/{max_retries}）"
                                f"- {wait_time}秒待機: 請求項=[{claim_preview}]"
                            )
                            await asyncio.sleep(wait_time)
                            continue
                        else:
                            logger.error(
                                f"構成要件抽出失敗（レート制限、{max_retries}回リトライ）"
                                f": 請求項=[{claim_preview}]"
                            )
                            return []
                    # その他のエラー
                    logger.error(
                        f"構成要件抽出エラー: {claim_preview}, {e}"
                    )
                    return []

        return []

    @private
    async def _extract_images_from_pdf(
        self,
        pdf_binary: bytes,
        claims_list: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """
        PDFから画像を抽出し、請求項と紐付ける

        Args:
            pdf_binary: PDFバイナリデータ
            claims_list: 請求項リスト

        Returns:
            claim_imagesリスト
        """
        try:
            # PdfImageExtractionServiceを使用して画像を抽出
            service = PdfImageExtractionService(pdf_binary)
            extracted_images = service.extract_images()

            if not extracted_images:
                logger.debug("PDFから画像が抽出されませんでした")
                return []

            logger.info(f"抽出された画像数: {len(extracted_images)}件")

            # 請求項テキストから参照タグを抽出してマッピング
            claim_tag_mapping = self._build_claim_tag_mapping(claims_list)

            # 画像を請求項に紐付ける
            claim_images = []
            image_prefix = self._get_image_prefix()

            for img in extracted_images:
                if not img.reference_tag:
                    logger.debug(f"参照タグなしの画像をスキップ: ページ{img.page_number}")
                    continue

                # 参照タグから請求項番号を特定
                claim_number = self._find_claim_number_for_tag(
                    img.reference_tag,
                    claim_tag_mapping
                )

                if claim_number is None:
                    logger.debug(
                        f"請求項が見つからない画像をスキップ: "
                        f"タグ={img.reference_tag}, ページ={img.page_number}"
                    )
                    continue

                # 画像ファイル名を生成（特許コード + 参照タグ + 拡張子）
                # 例: JP7748603A_化1.png
                filename = self._generate_image_filename(
                    img.reference_tag,
                    img.image_format
                )

                # Blob Storageパスを構築
                blob_path = f"{image_prefix}/{filename}"

                # カテゴリを判定（参照タグから）
                category = self._determine_image_category(img.reference_tag)

                claim_images.append({
                    "claim_number": claim_number,
                    "filename": filename,
                    "category": category,
                    "blob_path": blob_path,
                    "reference_tag": img.reference_tag,
                })

                logger.debug(
                    f"画像を請求項に紐付け: 請求項{claim_number}, "
                    f"タグ={img.reference_tag}, ファイル={filename}"
                )

            logger.info(f"請求項に紐付けられた画像数: {len(claim_images)}件")
            return claim_images

        except Exception as e:
            logger.error(f"画像抽出エラー: {e}")
            return []

    @private
    def _build_claim_tag_mapping(
        self,
        claims_list: list[dict[str, Any]],
    ) -> dict[str, int]:
        """
        請求項テキストから参照タグを抽出してマッピングを構築する

        Args:
            claims_list: 請求項リスト

        Returns:
            参照タグ → 請求項番号のマッピング
        """
        import re

        mapping = {}
        reference_pattern = r"【[化図表]\d+】"

        for claim in claims_list:
            claim_number = int(claim.get("claim_number", 0))
            claim_text = claim.get("claim_text", "")

            # 請求項テキストから参照タグを抽出
            tags = re.findall(reference_pattern, claim_text)
            for tag in tags:
                if tag not in mapping:
                    mapping[tag] = []
                mapping[tag].append(claim_number)

            # 構成要件からも参照タグを抽出
            claim_items = claim.get("claim_items", [])
            for item in claim_items:
                item_text = item.get("description", "")
                item_tags = re.findall(reference_pattern, item_text)
                for tag in item_tags:
                    if tag not in mapping:
                        mapping[tag] = []
                    mapping[tag].append(claim_number)

        # 複数の請求項にマッチするタグは最初の請求項に紐付ける
        # （より正確なマッピングが必要な場合は改善可能）
        simplified_mapping = {}
        for tag, claim_numbers in mapping.items():
            simplified_mapping[tag] = claim_numbers[0]  # 最初の請求項

        logger.debug(f"参照タグマッピング: {len(simplified_mapping)}件")
        return simplified_mapping

    @private
    def _find_claim_number_for_tag(
        self,
        reference_tag: str,
        claim_tag_mapping: dict[str, int],
    ) -> int | None:
        """
        参照タグから請求項番号を特定する

        Args:
            reference_tag: 参照タグ（例: "【化１】"）
            claim_tag_mapping: 参照タグ → 請求項番号のマッピング

        Returns:
            請求項番号、見つからない場合はNone
        """
        # 直接マッチング
        if reference_tag in claim_tag_mapping:
            return claim_tag_mapping[reference_tag]

        # 正規化してマッチング（全角・半角の違いを考慮）
        normalized_tag = reference_tag.replace("【", "【").replace("】", "】")
        if normalized_tag in claim_tag_mapping:
            return claim_tag_mapping[normalized_tag]

        return None

    @private
    def _generate_image_filename(
        self,
        reference_tag: str,
        image_format: str,
    ) -> str:
        """
        画像ファイル名を生成する

        Args:
            reference_tag: 参照タグ（例: "【化１】"）
            image_format: 画像フォーマット（例: "png", "jpeg"）

        Returns:
            ファイル名（例: "化1.png"）
        """
        import re

        # 参照タグから番号を抽出（例: "【化１】" → "化1"）
        match = re.search(r"【([化図表])(\d+)】", reference_tag)
        if match:
            category_char = match.group(1)
            number = match.group(2)
            # 全角数字を半角に変換
            number = number.translate(str.maketrans("０１２３４５６７８９", "0123456789"))
            base_name = f"{category_char}{number}"
        else:
            # フォールバック: タグ全体を使用
            base_name = reference_tag.replace("【", "").replace("】", "")

        # 拡張子を設定
        ext = image_format.lower() if image_format else "png"
        if ext not in ["png", "jpeg", "jpg", "gif", "tif", "tiff"]:
            ext = "png"  # デフォルト

        return f"{base_name}.{ext}"

    @private
    def _determine_image_category(
        self,
        reference_tag: str,
    ) -> str:
        """
        参照タグから画像カテゴリを判定する

        Args:
            reference_tag: 参照タグ（例: "【化１】"）

        Returns:
            カテゴリ名
        """
        if "化" in reference_tag:
            return "化学式"
        elif "図" in reference_tag:
            return "図面"
        elif "表" in reference_tag:
            return "表"
        else:
            return "Unknown"

    @private
    async def _extract_patent_data_from_pdf(
        self,
        pdf_binary: bytes,
        patent_code: str,
        patent_number: str,
    ) -> dict[str, Any]:
        """
        PDFから特許データを抽出する

        メタデータCSVが提供されている場合は、
        出願人、出願日などのメタデータを補完します。

        Args:
            pdf_binary: PDFバイナリデータ
            patent_code: 特許コード（例: JP7748603A）
            patent_number: 特許番号（例: 特許7748603号）

        Returns:
            特許データ辞書
        """

        # PyMuPDFでテキスト抽出
        doc = fitz.open(stream=pdf_binary, filetype="pdf")

        # 全ページのテキストを抽出
        full_text = ""
        for page in doc:
            full_text += page.get_text()

        doc.close()

        # テキストから主要フィールドを抽出（簡易版）
        # TODO: より高度なパース処理（Vision API活用など）
        title = self._extract_title_from_text(full_text)
        summary = self._extract_summary_from_text(full_text)
        claims = self._extract_claims_from_text(full_text)

        # claims_listを生成（claimsテキストから）
        claims_list = await self._extract_claims_list_from_text(claims)

        # 画像参照情報を抽出（claims_listが必要）
        image_references = await self._extract_images_from_pdf(pdf_binary, claims_list)

        # メタデータCSVから補完
        applicant = None
        application_date = None
        publication_date = None
        registration_date = None

        if self._metadata_loader:
            metadata = self._metadata_loader.get_metadata(patent_code)
            if metadata:
                logger.debug(f"メタデータマッチング成功: {patent_code}")
                applicant = metadata.get("出願人/権利者")
                application_date = self._metadata_loader.parse_date(
                    metadata.get("出願日", "")
                )
                publication_date = self._metadata_loader.parse_date(
                    metadata.get("公知日", "")
                )
                # 登録日は直接CSVに存在しないため、イベント詳細から推測可能
                # （今回は省略）
            else:
                logger.debug(f"メタデータマッチング失敗: {patent_code}")

        return {
            "patent_number": patent_number,
            "patent_code": patent_code,
            "title": title,
            "summary": summary,
            "claims": claims,
            "applicant": applicant,              # CSVから補完
            "inventor": None,                    # CSVにinventorカラムなし
            "application_date": application_date, # CSVから補完
            "publication_date": publication_date, # CSVから補完
            "registration_date": registration_date, # CSVから補完（今回は省略）
            "kind_code": patent_code[-2:] if len(patent_code) >= 2 else None,
            "claims_list": claims_list,  # 生成したclaims_listを設定
            "image_references": image_references,  # 画像参照情報を設定
        }

    @private
    def _extract_title_from_text(self, text: str) -> str:
        """
        テキストからタイトルを抽出する（簡易版）

        Args:
            text: 全文テキスト

        Returns:
            タイトル
        """
        # 簡易的に最初の100文字から抽出
        lines = text.split("\n")
        for line in lines[:20]:  # 最初の20行を探索
            line = line.strip()
            if len(line) > 10 and len(line) < 200:
                # タイトルらしい長さの行を返す
                return line

        return "タイトル未抽出"

    @private
    def _extract_summary_from_text(self, text: str) -> str:
        """
        テキストから要約を抽出する（簡易版）

        Args:
            text: 全文テキスト

        Returns:
            要約
        """
        # 簡易的に「要約」または「課題」セクションを探す
        if "【要約】" in text:
            start_idx = text.find("【要約】")
            end_idx = text.find("【", start_idx + 10)
            if end_idx > start_idx:
                return text[start_idx:end_idx].strip()

        # フォールバック: 最初の500文字
        return text[:500].strip()

    @private
    def _extract_claims_from_text(self, text: str) -> str:
        """
        テキストから請求項を抽出する（簡易版）

        Args:
            text: 全文テキスト

        Returns:
            請求項全文
        """
        # 簡易的に「請求項」セクションを探す
        if "【請求項" in text:
            start_idx = text.find("【請求項")
            # 次のセクションまで、または1000文字まで
            end_idx = text.find("【発明の詳細な説明】", start_idx)
            if end_idx > start_idx:
                return text[start_idx:end_idx].strip()
            else:
                return text[start_idx:start_idx + 1000].strip()

        # フォールバック: 請求項が見つからない場合は空文字
        return ""

    @private
    async def _create_embedding(
        self,
        patent_data: dict[str, str],
        max_retries: int = 3,
    ) -> list[float]:
        """
        特許データからEmbeddingベクトルを生成する

        トークン数が上限を超える場合は自動的に切り詰めます。

        Args:
            patent_data: 特許データ
            max_retries: 最大リトライ回数

        Returns:
            Embeddingベクトル

        Raises:
            Exception: Embedding生成に失敗した場合
        """

        # トークン数制限内に切り詰め（8192の余裕を持って8000に設定）
        combined_text, stats = truncate_by_tokens(patent_data, max_tokens=8000)
        # 切り詰めが発生した場合は警告ログ
        if stats["truncated"]:
            logger.warning(
                f"特許 {patent_data.get('patent_number', 'UNKNOWN')}: "
                f"トークン数 {stats['original_tokens']} → {stats['final_tokens']} に切り詰めました"
            )

        for attempt in range(1, max_retries + 1):
            try:
                vector = await self._openai_adapter.create_embedding(combined_text)
                return vector
            except Exception as e:
                if attempt < max_retries:
                    logger.warning(
                        f"Embedding生成リトライ {attempt}/{max_retries}: {str(e)}"
                    )
                    await asyncio.sleep(1 * attempt)  # 指数バックオフ
                else:
                    raise Exception(
                        f"Embedding生成に失敗しました（{max_retries}回リトライ）: {str(e)}"
                    ) from e

    @private
    def _get_image_prefix(self) -> str:
        """
        画像ディレクトリのプレフィックスを取得する

        Returns:
            画像プレフィックス（デフォルト: "patents"）
        """
        return self._image_prefix

    @private
    async def _create_document(
        self,
        patent_data: dict[str, str],
        vector: list[float],
    ) -> dict[str, Any]:
        """
        Azure AI Search用のドキュメントを作成する

        Args:
            patent_data: 特許データ
            vector: Embeddingベクトル

        Returns:
            ドキュメント
        """

        patent_number = patent_data.get("patent_number", "UNKNOWN")

        # IDはpatent_codeから生成
        patent_code = patent_data.get("patent_code", patent_data["patent_number"])
        doc_id = patent_code.lower().replace("-", "")

        # 請求項詳細の準備（構成要件抽出を並列化）
        claims_list = patent_data.get("claims_list", [])

        # バリデーション: claims_listが空の場合
        if not claims_list:
            logger.warning(
                f"⚠️  claims_listが空です: {patent_number} "
                f"(claimsフィールド: {bool(patent_data.get('claims'))})"
            )

        # 全請求項の構成要件を並列抽出
        claim_items_tasks = []
        for claim in claims_list:
            claim_text = claim.get("claim_text", "")
            claim_number = claim.get("claim_number", "?")

            # 請求項テキストの検証: 空または短すぎる場合はスキップ
            if not claim_text or not claim_text.strip():
                logger.warning(
                    f"請求項{claim_number}のテキストが空です（スキップ）: {patent_number}"
                )
                claim_items_tasks.append(None)
                continue

            # 請求項番号だけの場合はスキップ（例: "請求項14"）
            import re
            claim_text_without_number = re.sub(
                r"請求項[０-９0-9]+", "", claim_text
            ).strip()

            if len(claim_text_without_number) < 10:
                logger.warning(
                    f"請求項{claim_number}のテキストが短すぎます（スキップ）: "
                    f"'{claim_text[:100]}...' ({patent_number})"
                )
                claim_items_tasks.append(None)
                continue

            claim_items_tasks.append(
                self._extract_claim_items(claim_text)
            )

        # 並列実行（Noneタスクは空配列を返す）
        claim_items_results = await asyncio.gather(
            *[task if task else asyncio.sleep(0) for task in claim_items_tasks],
            return_exceptions=True  # 例外も返す
        )

        # 結果をマージ
        claims_detail = []
        failed_claims = []
        for claim, task, result in zip(claims_list, claim_items_tasks, claim_items_results, strict=True):
            # Noneタスクまたは例外の場合は空配列
            if task is None or isinstance(result, Exception):
                claim_items = []
                if isinstance(result, Exception):
                    claim_number = claim.get("claim_number", "?")
                    logger.error(
                        f"構成要件抽出例外: {patent_number} 請求項{claim_number}, {result}"
                    )
                    failed_claims.append(claim_number)
            else:
                claim_items = result if result else []

            # 構成要件抽出が失敗した場合の警告
            if not claim_items:
                claim_number = claim.get("claim_number", "?")
                if task is not None:  # Noneタスクの場合は既に警告済み
                    logger.warning(
                        f"⚠️  構成要件抽出失敗: {patent_number} 請求項{claim_number}"
                    )
                    failed_claims.append(claim_number)

            dependent_nums = claim.get("dependent_claim_numbers", [])
            if dependent_nums:
                dependent_nums = [int(n) for n in dependent_nums if str(n).isdigit()]

            claims_detail.append({
                "claim_number": int(claim["claim_number"]),
                "claim_text": claim["claim_text"],
                "claim_type": claim.get("claim_type", "independent"),
                "dependent_claim_numbers": dependent_nums,
                "claim_items": claim_items,  # 空配列でも設定
            })

        # 最終バリデーション
        if not claims_detail:
            logger.error(
                f"❌ claims_detailが空です: {patent_number} "
                f"(claims_list: {len(claims_list)}件, 失敗: {failed_claims})"
            )
            # 必要に応じて、このドキュメントの投入をスキップするか、警告のみで続行

        # 画像参照情報の準備（patent_search_ingester.pyと同様）
        claim_images = []
        image_prefix = self._get_image_prefix()
        for img_ref in patent_data.get("image_references", []):
            # Blob Storageパスを構築
            blob_path = img_ref.get("blob_path", "")
            if not blob_path:
                # blob_pathが設定されていない場合は生成
                blob_path = f"{image_prefix}/{img_ref['filename']}"

            claim_images.append({
                "claim_number": img_ref.get("claim_number", 0),
                "filename": img_ref.get("filename", ""),
                "category": img_ref.get("category", "Unknown"),
                "blob_path": blob_path,
                "reference_tag": img_ref.get("reference_tag", ""),
            })

        return {
            "id": doc_id,
            "patent_number": patent_data["patent_number"],
            "patent_code": patent_data.get("patent_code", patent_data["patent_number"]),
            "title": patent_data["title"],
            "summary": patent_data["summary"],
            "claims": patent_data["claims"],
            "applicant": patent_data.get("applicant"),
            "inventor": patent_data.get("inventor"),
            "application_date": patent_data.get("application_date"),
            "publication_date": patent_data.get("publication_date"),
            "registration_date": patent_data.get("registration_date"),
            "kind_code": patent_data.get("kind_code"),
            "claims_detail": claims_detail,  # 生成したclaims_detailを設定
            "claim_images": claim_images,  # 生成したclaim_imagesを設定
            "content_vector": vector,
        }

    @private
    async def _ingest_documents(
        self,
        documents: list[dict[str, Any]],
        max_retries: int = 3,
    ) -> None:
        """
        Azure AI Searchにドキュメントを投入する

        Args:
            documents: ドキュメントリスト
            max_retries: 最大リトライ回数

        Raises:
            Exception: 投入に失敗した場合
        """

        if not documents:
            return

        logger.info(f"ドキュメントを投入中: {len(documents)}件")
        for attempt in range(1, max_retries + 1):
            try:
                # merge_or_upload で上書き
                action = "merge_or_upload" if not self._skip_existing else "upload"
                if action == "merge_or_upload":
                    result = await asyncio.to_thread(
                        self._search_client.merge_or_upload_documents,
                        documents,
                    )
                else:
                    result = await asyncio.to_thread(
                        self._search_client.upload_documents,
                        documents,
                    )

                # 成功したドキュメント数をカウント
                succeeded_count = sum(1 for r in result if r.succeeded)
                self._stats["ingested_documents"] += succeeded_count
                logger.info(f"投入完了: {succeeded_count:,}件")
                return
            except Exception as e:
                if attempt < max_retries:
                    logger.warning(f"投入リトライ {attempt}/{max_retries}: {str(e)}")
                    await asyncio.sleep(2 * attempt)  # 指数バックオフ
                else:
                    raise Exception(
                        f"投入に失敗しました（{max_retries:,}回リトライ）: {str(e)}"
                    ) from e

    @private
    def _print_summary(self, elapsed_time: float) -> None:
        """
        処理結果サマリーを出力する

        Args:
            elapsed_time: 処理時間（秒）
        """

        logger.info("=" * 60)
        logger.info("処理完了")
        logger.info("=" * 60)
        logger.info(f"処理時間: {elapsed_time:.2f}秒")
        logger.info(f"対象ファイル数: {self._stats['total_files']}件")
        logger.info(f"処理成功: {self._stats['processed_files']}件")
        logger.info(f"スキップ: {self._stats['skipped_files']}件")
        logger.info(f"失敗: {self._stats['failed_files']}件")
        logger.info(f"投入完了: {self._stats['ingested_documents']}件")
        logger.info("=" * 60)

        # エラーログがあれば表示
        if self._error_log:
            logger.error("=" * 60)
            logger.error(f"エラーログ ({len(self._error_log)}件)")
            logger.error("=" * 60)
            for error in self._error_log[:10]:  # 最大10件まで表示
                logger.error(f"ファイル: {error['file']}")
                logger.error(f"エラー: {error['error']}")
                logger.error("-" * 60)

    @private
    async def _save_images_to_blob(
        self,
        patent_code: str,
        extracted_images: list[ExtractedImageEntity],
        claim_images: list[dict[str, Any]],
    ) -> None:
        """
        画像をBlob Storageに保存する

        Args:
            patent_code: 特許コード
            extracted_images: 抽出された画像データ
            claim_images: claim_imagesリスト（blob_pathを含む）
        """
        if not self._container_client:
            logger.warning("Blob Storageクライアントが設定されていません")
            return

        # 画像データとファイル名のマッピング
        image_map = {
            img.reference_tag: img
            for img in extracted_images
            if img.reference_tag
        }

        # 各画像をBlob Storageに保存
        for claim_image in claim_images:
            reference_tag = claim_image.get("reference_tag")
            if not reference_tag or reference_tag not in image_map:
                continue

            img = image_map[reference_tag]
            blob_path = claim_image.get("blob_path")

            try:
                blob_client = self._container_client.get_blob_client(blob_path)
                await asyncio.to_thread(
                    blob_client.upload_blob,
                    img.image_binary,
                    overwrite=True,
                )
                logger.debug(f"画像をBlob Storageに保存: {blob_path}")
            except Exception as e:
                logger.error(f"画像保存エラー: {blob_path}, {e}")


@app.command(help="特許PDFデータを投入する")
def main(
    container: str = typer.Option(
        None,
        "--container",
        help="Blob Storageコンテナ名",
    ),
    index_name: str = typer.Option(
        None,
        "--index-name",
        help="Azure AI Searchインデックス名",
    ),
    purpose: str = typer.Option(
        None,
        "--purpose",
        "-p",
        help="用途 (clearance/whitespace) - 環境変数から自動取得",
    ),
    metadata_csv: str = typer.Option(
        None,
        "--metadata-csv",
        help="メタデータCSVファイルのパス（オプション）",
    ),
    prefix: str = typer.Option(
        "",
        "--prefix",
        help="PDFファイルのプレフィックス（フォルダ指定）",
    ),
    batch_size: int = typer.Option(
        1000,
        "--batch-size",
        help="バッチサイズ（デフォルト: 1000）",
    ),
    skip_existing: bool = typer.Option(
        False,
        "--skip-existing",
        help="既存データをスキップ（デフォルト: False）",
    ),
    max_files: int = typer.Option(
        None,
        "--max-files",
        help="処理する最大ファイル数（テスト用）",
    ),
    force_reimport: bool = typer.Option(
        False,
        "--force-reimport",
        help="強制インポート（デフォルト: False）",
    ),
    max_concurrent: int = typer.Option(
        5,
        "--max-concurrent",
        help="最大並列処理数（デフォルト: 5）",
    ),
    start_index: int = typer.Option(
        None,
        "--start-index",
        help="処理開始ファイル番号（1始まり、包含的）",
    ),
    end_index: int = typer.Option(
        None,
        "--end-index",
        help="処理終了ファイル番号（1始まり、包含的）",
    ),
) -> None:
    """
    特許PDFデータを投入する

    Args:
        container: Blob Storageコンテナ名
        index_name: Azure AI Searchインデックス名
        purpose: 用途 (clearance/whitespace)
        metadata_csv: メタデータCSVファイルのパス
        prefix: PDFファイルのプレフィックス
        batch_size: バッチサイズ
        skip_existing: 既存データをスキップ
        max_files: 処理する最大ファイル数
        force_reimport: 強制インポート
        max_concurrent: 最大並列処理数
        start_index: 処理開始ファイル番号
        end_index: 処理終了ファイル番号
    """

    # データソースを解決
    try:
        resolved_container, resolved_index = _resolve_data_source(
            container, index_name, purpose
        )
    except ValueError as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(code=1)

    console.print(f"コンテナ名: {resolved_container}")
    console.print(f"インデックス名: {resolved_index}")
    console.print(f"プレフィックス: {prefix or '(なし)'}")
    console.print(f"バッチサイズ: {batch_size:,}")
    console.print(f"最大並列処理数: {max_concurrent}")
    if metadata_csv:
        console.print(f"メタデータCSV: {metadata_csv}")
    if max_files:
        console.print(f"最大ファイル数: {max_files:,}")
    if start_index or end_index:
        console.print(
            f"処理範囲: {start_index or '先頭'} - {end_index or '末尾'}"
        )
    console.print()

    # 設定チェック
    if not settings.AZURE_STORAGE_CONNECTION_STRING:
        console.print("[red]Error: AZURE_STORAGE_CONNECTION_STRING is not set[/red]")
        raise typer.Exit(code=1)
    if not settings.AZURE_SEARCH_ENDPOINT:
        console.print("[red]Error: AZURE_SEARCH_ENDPOINT is not set[/red]")
        raise typer.Exit(code=1)
    if not settings.AZURE_SEARCH_API_KEY:
        console.print("[red]Error: AZURE_SEARCH_API_KEY is not set[/red]")
        raise typer.Exit(code=1)
    if not settings.AZURE_OPENAI_ENDPOINT:
        console.print("[red]Error: AZURE_OPENAI_ENDPOINT is not set[/red]")
        raise typer.Exit(code=1)
    if not settings.AZURE_OPENAI_API_KEY:
        console.print("[red]Error: AZURE_OPENAI_API_KEY is not set[/red]")
        raise typer.Exit(code=1)

    # クライアント作成
    console.print("クライアントを作成中...")
    blob_service_client = BlobServiceClient.from_connection_string(
        settings.AZURE_STORAGE_CONNECTION_STRING
    )
    container_client = blob_service_client.get_container_client(resolved_container)
    search_client = SearchClient(
        endpoint=settings.AZURE_SEARCH_ENDPOINT,
        index_name=resolved_index,
        credential=AzureKeyCredential(settings.AZURE_SEARCH_API_KEY),
    )
    openai_adapter = AzureOpenAIAdapter()
    patent_number_extractor = PatentNumberExtractor()

    # Ingester 作成
    ingester = PatentPdfIngester(
        container_client=container_client,
        search_client=search_client,
        openai_adapter=openai_adapter,
        patent_number_extractor=patent_number_extractor,
        metadata_csv_path=metadata_csv,
        prefix=prefix,
        batch_size=batch_size,
        skip_existing=skip_existing,
        max_files=max_files,
        force_reimport=force_reimport,
        max_concurrent=max_concurrent,
        start_index=start_index,
        end_index=end_index,
    )

    # 投入処理実行
    try:
        asyncio.run(ingester.run())
        console.print("[green]投入処理が完了しました[/green]")
    except Exception as e:
        console.print(f"[red]投入処理に失敗しました: {e}[/red]")
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
