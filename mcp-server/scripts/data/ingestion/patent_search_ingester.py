"""
特許データ投入器

Azure Blob StorageからXMLファイルを取得し、
パース・ベクトル化してAzure AI Searchに投入します。
"""

import asyncio
import logging
import time
from datetime import datetime
from typing import Any, TypedDict

from azure.search.documents import SearchClient
from azure.storage.blob import ContainerClient

from app.api.application.parsers.patent import JplatpatXmlParser
from app.api.application.prompt_builders.patent import ClaimItemExtractPromptBuilder
from app.api.application.services.patent import ClaimItemExtractionService
from app.api.infra.adapters import AzureOpenAIAdapter
from app.decorators.access_control import private
from app.utils.patent_utils import truncate_by_tokens

logger = logging.getLogger(__name__)

__all__ = [
    "PatentSearchIngester",
]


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


class PatentSearchIngester:
    """
    特許データ投入器

    Azure Blob StorageからXMLファイルを取得し、
    パース・ベクトル化してAzure AI Searchに投入します。

    依存関係:
    - container_client: Azure Blob Storageコンテナクライアント
    - search_client: Azure AI Searchクライアント
    - openai_adapter: Azure OpenAI Adapter
    - xml_parser: J-PlatPat XMLパーサー
    """

    def __init__(
        self,
        container_client: ContainerClient,
        search_client: SearchClient,
        openai_adapter: AzureOpenAIAdapter,
        xml_parser: JplatpatXmlParser,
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
            xml_parser: J-PlatPat XMLパーサー
            prefix: XMLファイルのプレフィックス（フォルダ指定）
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
        self._xml_parser = xml_parser
        self._prefix = prefix
        self._batch_size = batch_size
        self._skip_existing = skip_existing
        self._max_files = max_files
        self._force_reimport = force_reimport
        self._max_concurrent = max_concurrent
        self._start_index = start_index
        self._end_index = end_index

        # 並列処理制御
        self._semaphore = asyncio.Semaphore(max_concurrent)
        # 構成要件抽出の並列数制限（レート制限対策）
        # ファイル並列数 × 請求項並列数 がレート制限内に収まるように調整
        self._claim_extraction_semaphore = asyncio.Semaphore(max_concurrent * 2)
        self._document_buffer: list[dict[str, Any]] = []
        self._buffer_lock = asyncio.Lock()

        # 構成要件抽出サービスを初期化（依存を外部で作成して注入）
        prompt_builder = ClaimItemExtractPromptBuilder()
        self._claim_item_extraction_service = ClaimItemExtractionService(
            openai_adapter=openai_adapter,
            prompt_builder=prompt_builder,
        )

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
                # XMLをダウンロードしてパース
                xml_content = await self._download_xml(blob_name)
                patent_data = self._xml_parser.parse(xml_content)
                patent_code = patent_data.get("patent_code", "")
                patent_number = patent_data.get("patent_number", "")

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
                # 特許番号を取得（パースできている場合）
                patent_number = "UNKNOWN"
                try:
                    if patent_data:
                        patent_number = patent_data.get("patent_number", "UNKNOWN")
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
        logger.info("特許データ投入処理を開始します")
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
            # XMLファイル一覧とメタデータを取得
            xml_files = await self._list_xml_files_with_metadata()
            if not xml_files:
                logger.warning("処理対象のXMLファイルが見つかりませんでした")
                return

            logger.info(f"検出ファイル数: {len(xml_files):,} 件")
            logger.info(f"並列処理を開始します（最大{self._max_concurrent:,} 並列）")

            # チャンク単位で並列処理（メモリ効率とログの可視化）
            total_files = len(xml_files)
            for chunk_start in range(0, total_files, self._max_concurrent):
                chunk_end = min(chunk_start + self._max_concurrent, total_files)
                chunk = xml_files[chunk_start:chunk_end]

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
    async def _list_xml_files_with_metadata(
        self,
    ) -> list[dict[str, str | datetime]]:
        """
        Blob StorageからXMLファイル一覧とメタデータを取得する

        Returns:
            XMLファイル情報のリスト（name, last_modified）
        """

        logger.info("XMLファイル一覧を取得中...")
        xml_files = []
        blob_list = self._container_client.list_blobs(name_starts_with=self._prefix)
        for blob in blob_list:
            if blob.name.lower().endswith(".xml"):
                xml_files.append(
                    {
                        "name": blob.name,
                        "last_modified": blob.last_modified,
                    }
                )
                # 最大ファイル数チェック
                if self._max_files and len(xml_files) >= self._max_files:
                    logger.info(f"最大ファイル数({self._max_files:,})に達しました")
                    break

        # 複数プロセス並列実行のため、ファイル名で明示的にソート（順序を保証）
        xml_files.sort(key=lambda x: x["name"])

        # 範囲指定がある場合、スライスする
        # ユーザー入力（1始まり、包含的）をPythonインデックス（0始まり、排他的）に変換
        if self._start_index is not None or self._end_index is not None:
            # 1始まり → 0始まりに変換
            start = (self._start_index - 1) if self._start_index else 0
            # 包含的にするためendはそのまま使用（files[0:3]でファイル1,2,3を取得）
            end = self._end_index if self._end_index else None

            original_count = len(xml_files)
            xml_files = xml_files[start:end]

            start_display = self._start_index or 1
            end_display = self._end_index or "末尾"
            logger.info(
                f"範囲指定適用: {original_count:,}件 → {len(xml_files):,}件 "
                f"（ファイル{start_display} 〜 {end_display}、両端を含む）"
            )

        self._stats["total_files"] = len(xml_files)
        return xml_files

    @private
    async def _check_patent_exists_in_index(self, patent_code: str) -> bool:
        """
        インデックスに特許が存在するかチェックする

        Args:
            patent_code: 特許コード（例: JP7748603）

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
            patent_code: 特許コード（例: JP7748603）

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
    async def _download_xml(self, blob_name: str) -> str:
        """
        Blob StorageからXMLファイルをダウンロードする

        Args:
            blob_name: Blob名

        Returns:
            XMLコンテンツ
        """

        blob_client = self._container_client.get_blob_client(blob_name)
        download_stream = await asyncio.to_thread(blob_client.download_blob)
        xml_content = download_stream.readall().decode("utf-8")
        return xml_content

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
                    # コンテンツフィルタエラー
                    elif (
                        "content_filter" in error_str
                        or "ResponsibleAIPolicyViolation" in error_str
                    ):
                        logger.warning(
                            f"コンテンツフィルタ検出（構成要件抽出スキップ）"
                            f": 請求項=[{claim_preview}]"
                        )
                        return []
                    else:
                        logger.warning(
                            f"構成要件抽出に失敗しました: {error_str[:200]} "
                            f"請求項=[{claim_preview}]"
                        )
                        return []

            # すべてのリトライが失敗
            return []

    @private
    def _get_image_prefix(self) -> str:
        """
        画像ディレクトリのプレフィックスを生成する

        例:
            - "" → "images"
            - "xmls" → "images"
            - "v1/xmls" → "v1/images"
            - "v2/xmls" → "v2/images"
            - "v1/images" → "v1/images" (既にimagesの場合はそのまま)
            - "data/patents" → "images" (xmlsが含まれていない場合)

        Returns:
            "images" または "v1/images" などのプレフィックス
        """

        if not self._prefix:
            return "images"

        # 末尾のスラッシュを削除する
        prefix = self._prefix.rstrip("/")
        # 既に"images"が含まれている場合はそのまま返す
        if "images" in prefix:
            return prefix

        # xmls を images に置換
        if prefix == "xmls":
            return "images"
        elif "/xmls" in prefix:
            return prefix.replace("/xmls", "/images")
        else:
            # xmlsが含まれていない場合はデフォルトで"images"を返す
            return "images"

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

        # IDはpatent_codeから生成（例: JP7748603 → jp7748603）
        # patent_codeは常にJP{番号}形式で、Azure AI Searchのキーとして使用可能
        patent_code = patent_data.get("patent_code", patent_data["patent_number"])
        doc_id = patent_code.lower().replace("-", "")

        # 請求項詳細の準備（構成要件抽出を並列化）
        claims_list = patent_data.get("claims_list", [])

        # 全請求項の構成要件を並列抽出
        claim_items_tasks = [
            self._extract_claim_items(claim["claim_text"]) for claim in claims_list
        ]
        claim_items_results = await asyncio.gather(*claim_items_tasks)

        # 結果をマージ
        claims_detail = []
        for claim, claim_items in zip(claims_list, claim_items_results, strict=True):
            dependent_nums = claim.get("dependent_claim_numbers", [])
            if dependent_nums:
                dependent_nums = [int(n) for n in dependent_nums if str(n).isdigit()]

            claims_detail.append(
                {
                    "claim_number": int(claim["claim_number"]),
                    "claim_text": claim["claim_text"],
                    "claim_type": claim.get("claim_type", "independent"),
                    "dependent_claim_numbers": dependent_nums,
                    "claim_items": claim_items,
                }
            )

        # 画像参照情報の準備（blob_path、reference_tagを追加）
        claim_images = []
        image_prefix = self._get_image_prefix()
        for img_ref in patent_data.get("image_references", []):
            # Blob Storageパスを構築（動的にプレフィックスを生成）
            blob_path = f"{image_prefix}/{img_ref['filename']}"
            # 表番号を請求項番号として使用する
            table_number = img_ref.get("table_number", "")
            claim_number = (
                int(table_number) if table_number and str(table_number).isdigit() else 0
            )
            claim_images.append(
                {
                    "claim_number": claim_number,
                    "filename": img_ref["filename"],
                    "category": img_ref.get("category", "Unknown"),
                    "blob_path": blob_path,
                    "reference_tag": img_ref.get("reference_tag", ""),
                }
            )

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
            "claims_detail": claims_detail,
            "claim_images": claim_images,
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
