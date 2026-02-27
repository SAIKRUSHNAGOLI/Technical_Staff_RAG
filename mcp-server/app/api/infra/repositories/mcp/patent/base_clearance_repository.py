import asyncio
import logging

from app.api.application.prompt_builders.patent import (
    ClaimItemDetailPromptBuilder,
    ClaimItemFeatureEvaluationPromptBuilder,
    ClearancePromptBuilder,
    FeatureEvaluationPromptBuilder,
)
from app.api.domain.entities.patent import ClearanceResultEntity
from app.api.domain.types import PatentClearanceData
from app.api.infra.adapters import AzureAISearchAdapter, AzureOpenAIAdapter
from app.api.infra.services import (
    PatentAnalysisService,
    PatentCacheService,
    PatentImageService,
)
from app.api.presentation.response.mcp.patent.schema import (
    ClaimImageSchema,
    ClaimSchema,
)
from app.core.exceptions import NotFoundException
from app.decorators.access_control import private
from app.enums import ProductFeatureCategory
from app.utils.patent_utils import calculate_product_match, generate_uuid

__all__ = [
    "BaseClearanceRepository",
]


class BaseClearanceRepository:
    """
    ベースリポジトリ（特許クリアランス分析ツール共通処理）

    - 特許データのキャッシュを使用し、高速な取得を実現する
    - 複数のクリアランスツールで共通のロジックを提供する
    - Azure AI Searchインデックスから直接データを取得し、画像をBase64エンコードする

    データソース:
        - クリアランス分析: Redis キャッシュ → Azure AI Search
        - 請求項詳細取得: PostgreSQL（構成要素・画像の詳細情報）
    """

    def __init__(
        self,
        analysis_service: PatentAnalysisService,
        search_adapter: AzureAISearchAdapter | None = None,
        image_service: PatentImageService | None = None,
        cache_service: PatentCacheService | None = None,
        openai_adapter: AzureOpenAIAdapter | None = None,
    ):
        """
        コンストラクタ

        Args:
            analysis_service: 特許分析サービス
            search_adapter: Azure AI Searchアダプター（クリアランス分析用）
            image_service: 画像サービス（画像Base64エンコード用）
            cache_service: 特許キャッシュサービス（Redis）
            openai_adapter: Azure OpenAI アダプター（Embedding生成用、ベクトル検索に使用）
        """
        self._service = analysis_service
        self._search_adapter = search_adapter
        self._image_service = image_service
        self._cache_service = cache_service
        self._openai_adapter = openai_adapter
        self._logger = logging.getLogger(self.__class__.__name__)

    async def analyze_patent_clearance(
        self,
        invention_claims: str,
        target_patent_numbers: list[str],
        temperature: float = 0.1,
        use_latest_analysis: bool = False,
    ) -> ClearanceResultEntity:
        """
        特許クリアランス分析を実行する

        Args:
            invention_claims: 発明製品の請求項
            target_patent_numbers: クリアランス対象特許番号リスト（空の場合はベクトル検索で類似特許を抽出）
            temperature: 温度パラメータ
            use_latest_analysis: このパラメータは無視されます（後方互換性のため残しています）

        Returns:
            クリアランス分析結果エンティティ
        """

        # target_patent_numbersが空の場合、ベクトル検索で類似特許を抽出
        if not target_patent_numbers or len(target_patent_numbers) == 0:
            self._logger.info(
                "target_patent_numbersが空です。ベクトル検索で類似特許を抽出します。"
            )
            target_patent_numbers = await self._search_similar_patents_by_text(
                query_text=invention_claims,
                top=1000,
            )
            self._logger.info(
                f"ベクトル検索で類似特許を抽出しました: {len(target_patent_numbers)}件"
            )

        # 比較対象特許情報を取得する
        target_patents_info = await self._fetch_target_patents(target_patent_numbers)
        # プロンプトを構築する
        prompt_builder = ClearancePromptBuilder()
        system_prompt = prompt_builder.build_system_prompt()
        user_prompt = prompt_builder.build_user_prompt(
            invention_claims=invention_claims,
            target_patents_info=target_patents_info,
        )
        # JSON形式で一致可能性分析を実行する
        result = await self._service._adapter.generate_json(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=temperature,
            max_tokens=32000,  # 構成要件ごとの詳細評価を1回のAI呼び出しで生成するため大幅に増やす
        )

        # 対比表IDを設定する
        # - Azure OpenAI が comparison_id を生成しないため、手動で補完する
        for item in result.get("items", []):
            for table in item.get("comparison_tables", []):
                if "comparison_id" not in table or not table["comparison_id"]:
                    table["comparison_id"] = generate_uuid()

                # product_match を match_score から自動生成する
                for claim_detail in table.get("claim_details", []):
                    match_score = claim_detail.get("match_score", 0)
                    claim_detail["product_match"] = calculate_product_match(match_score)

        # フェーズ2-4を並列実行して速度改善
        await asyncio.gather(
            # フェーズ2: 構成要件ごとの詳細評価
            self._evaluate_claim_item_details(
                result=result,
                invention_claims=invention_claims,
                target_patents_info=target_patents_info,
                temperature=temperature,
            ),
            # フェーズ3: 構成要件レベルの製品特徴評価
            self._evaluate_claim_item_feature_evaluations(
                result=result,
                invention_claims=invention_claims,
                target_patents_info=target_patents_info,
                temperature=temperature,
            ),
            # フェーズ4: 請求項レベルの製品特徴評価
            self._evaluate_feature_evaluations(
                result=result,
                invention_claims=invention_claims,
                temperature=temperature,
            ),
        )

        # エンティティに変換する
        result_entity = ClearanceResultEntity(**result)
        # Google Patents URLを設定する（patent_codeを使用）
        # patent_numberからpatent_codeを逆引き
        patent_code_map = {
            p.get("patent_number"): p.get("patent_code", p.get("patent_number"))
            for p in target_patents_info
        }
        for item in result_entity.items:
            patent_code = patent_code_map.get(item.patent_number, item.patent_number)
            item.google_patents_url = self._generate_google_patents_url(patent_code)

        return result_entity

    @private
    async def _evaluate_claim_item_details(
        self,
        result: dict,
        invention_claims: str,
        target_patents_info: list[dict],
        temperature: float,
    ) -> None:
        """
        構成要件ごとの詳細評価を実行し、resultに追加する（2回目のAI呼び出し）

        Args:
            result: 1回目の分析結果（辞書形式）
            invention_claims: 開発製品の請求項
            target_patents_info: 比較対象特許情報リスト
            temperature: 温度パラメータ
        """

        self._logger.info("構成要件ごとの詳細評価を開始...")

        # 比較対象特許ごとに処理
        for item in result.get("items", []):
            patent_number = item.get("patent_number")
            # 対応する特許情報を取得
            patent_info = next(
                (
                    p
                    for p in target_patents_info
                    if p.get("patent_number") == patent_number
                ),
                None,
            )
            if not patent_info or not patent_info.get("claims_detail"):
                self._logger.warning(f"構成要件情報が見つかりません: {patent_number}")
                continue

            # 対比表ごとに処理
            for table in item.get("comparison_tables", []):
                # 全請求項の評価タスクを収集（並列処理用）
                tasks = []
                claim_details_list = []
                for claim_detail in table.get("claim_details", []):
                    claim_number = claim_detail.get("claim_number")
                    claim_details_list.append(claim_detail)
                    # 対応する構成要件リストを取得
                    claim_info = next(
                        (
                            c
                            for c in patent_info["claims_detail"]
                            if str(c.get("claim_number")) == str(claim_number)
                        ),
                        None,
                    )

                    if not claim_info or not claim_info.get("claim_items"):
                        self._logger.debug(
                            f"構成要件なし: {patent_number} 請求項{claim_number}"
                        )
                        # 空タスクを追加（インデックスを揃えるため）
                        tasks.append(None)
                        continue

                    # 構成要件詳細評価タスクを作成
                    claim_items = claim_info["claim_items"]
                    task = self._evaluate_single_claim_item_details(
                        invention_claims=invention_claims,
                        patent_number=patent_number,
                        claim_number=claim_number,
                        claim_items=claim_items,
                        temperature=temperature,
                    )
                    tasks.append(task)

                # 並列実行
                if tasks:
                    self._logger.info(
                        f"構成要件詳細評価を並列実行: {patent_number} ({len([t for t in tasks if t])}件)"
                    )
                    results = await asyncio.gather(
                        *[t if t else asyncio.sleep(0) for t in tasks]
                    )

                    # 結果をマージ
                    for claim_detail, task, result in zip(
                        claim_details_list, tasks, results, strict=True
                    ):
                        if task is None:
                            claim_detail["claim_item_details"] = []
                        else:
                            claim_detail["claim_item_details"] = result

        self._logger.info("構成要件ごとの詳細評価が完了しました")

    @private
    async def _evaluate_feature_evaluations(
        self,
        result: dict,
        invention_claims: str,
        temperature: float,
    ) -> None:
        """
        請求項レベルの製品特徴評価を実行し、resultに追加する（3回目のAI呼び出し）

        Args:
            result: 分析結果（辞書形式）
            invention_claims: 開発製品の請求項
            temperature: 温度パラメータ
        """

        self._logger.info("請求項レベルの製品特徴評価を開始...")

        # 比較対象特許ごとに処理
        for item in result.get("items", []):
            patent_number = item.get("patent_number")

            # 対比表ごとに処理
            for table in item.get("comparison_tables", []):
                # 全請求項の評価タスクを収集（並列処理用）
                tasks = []
                claim_details_list = []
                for claim_detail in table.get("claim_details", []):
                    claim_number = claim_detail.get("claim_number")
                    claim_content = claim_detail.get("claim_content", "")
                    claim_details_list.append(claim_detail)

                    # 製品特徴評価タスクを作成
                    task = self._evaluate_single_claim_features(
                        invention_claims=invention_claims,
                        patent_number=patent_number,
                        claim_number=claim_number,
                        claim_content=claim_content,
                        temperature=temperature,
                    )
                    tasks.append(task)

                # 並列実行
                if tasks:
                    self._logger.info(
                        f"製品特徴評価を並列実行: {patent_number} ({len(tasks)}件)"
                    )
                    results = await asyncio.gather(*tasks)

                    # 結果をマージ
                    for claim_detail, result_list in zip(
                        claim_details_list, results, strict=True
                    ):
                        claim_detail["feature_evaluations"] = result_list

        self._logger.info("請求項レベルの製品特徴評価が完了しました")

    @private
    async def _evaluate_claim_item_feature_evaluations(
        self,
        result: dict,
        invention_claims: str,
        target_patents_info: list[dict],
        temperature: float,
    ) -> None:
        """
        構成要件レベルの製品特徴評価を実行し、resultに追加する（3回目のAI呼び出し）

        Args:
            result: 分析結果（辞書形式）
            invention_claims: 開発製品の請求項
            target_patents_info: 比較対象特許情報リスト
            temperature: 温度パラメータ
        """

        self._logger.info("構成要件レベルの製品特徴評価を開始...")

        # 比較対象特許ごとに処理
        for item in result.get("items", []):
            patent_number = item.get("patent_number")
            patent_info = next(
                (
                    p
                    for p in target_patents_info
                    if p.get("patent_number") == patent_number
                ),
                None,
            )
            if not patent_info or not patent_info.get("claims_detail"):
                self._logger.warning(f"構成要件情報が見つかりません: {patent_number}")
                continue

            # 対比表ごとに処理
            for table in item.get("comparison_tables", []):
                # 全請求項の評価タスクを収集（並列処理用）
                tasks = []
                claim_details_list = []
                for claim_detail in table.get("claim_details", []):
                    claim_number = claim_detail.get("claim_number")
                    claim_details_list.append(claim_detail)

                    # 対応する構成要件リストを取得
                    claim_info = next(
                        (
                            c
                            for c in patent_info["claims_detail"]
                            if str(c.get("claim_number")) == str(claim_number)
                        ),
                        None,
                    )

                    if not claim_info or not claim_info.get("claim_items"):
                        self._logger.debug(
                            f"構成要件なし: {patent_number} 請求項{claim_number}"
                        )
                        tasks.append(None)
                        continue

                    # 構成要件レベルの製品特徴評価タスクを作成
                    claim_items = claim_info["claim_items"]
                    task = self._evaluate_single_claim_item_features(
                        invention_claims=invention_claims,
                        patent_number=patent_number,
                        claim_number=claim_number,
                        claim_items=claim_items,
                        temperature=temperature,
                    )
                    tasks.append(task)

                # 並列実行
                if tasks:
                    self._logger.info(
                        f"構成要件レベルの製品特徴評価を並列実行: {patent_number} ({len([t for t in tasks if t])}件)"
                    )
                    results = await asyncio.gather(
                        *[t if t else asyncio.sleep(0) for t in tasks]
                    )

                    # 結果をマージ
                    for claim_detail, task, result_list in zip(
                        claim_details_list, tasks, results, strict=True
                    ):
                        if task is None:
                            continue

                        # claim_item_detailsに製品特徴評価をマージ
                        claim_item_details = claim_detail.get("claim_item_details", [])
                        for item_detail in claim_item_details:
                            item_number = item_detail.get("item_number")
                            # result_listから対応するitem_numberを探す
                            matching_result = next(
                                (
                                    r
                                    for r in result_list
                                    if r.get("item_number") == item_number
                                ),
                                None,
                            )
                            if matching_result:
                                item_detail["feature_evaluations"] = (
                                    matching_result.get("feature_evaluations", [])
                                )

        self._logger.info("構成要件レベルの製品特徴評価が完了しました")

    @private
    async def _evaluate_single_claim_features(
        self,
        invention_claims: str,
        patent_number: str,
        claim_number: str,
        claim_content: str,
        temperature: float,
    ) -> list[dict]:
        """
        単一請求項の製品特徴評価を実行（並列処理用）

        Args:
            invention_claims: 開発製品の請求項
            patent_number: 特許番号
            claim_number: 請求項番号
            claim_content: 請求項内容
            temperature: 温度パラメータ

        Returns:
            製品特徴評価リスト
        """

        prompt_builder = FeatureEvaluationPromptBuilder()
        system_prompt = prompt_builder.build_system_prompt(
            ProductFeatureCategory.values()
        )
        user_prompt = prompt_builder.build_user_prompt(
            invention_claims=invention_claims,
            claim_number=claim_number,
            claim_content=claim_content,
            categories=ProductFeatureCategory.values(),
        )

        try:
            # AI呼び出し
            feature_result = await self._service._adapter.generate_json(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=temperature,
                max_tokens=8000,
            )

            result_list = feature_result.get("feature_evaluations", [])

            self._logger.info(
                f"製品特徴評価完了: {patent_number} 請求項{claim_number} ({len(result_list)}カテゴリ)"
            )
            return result_list
        except Exception as e:
            self._logger.error(
                f"製品特徴評価エラー: {patent_number} 請求項{claim_number}, {e}"
            )
            return []

    @private
    async def _evaluate_single_claim_item_details(
        self,
        invention_claims: str,
        patent_number: str,
        claim_number: str,
        claim_items: list[dict],
        temperature: float,
    ) -> list[dict]:
        """
        単一請求項の構成要件詳細評価を実行（並列処理用）

        Args:
            invention_claims: 開発製品の請求項
            patent_number: 特許番号
            claim_number: 請求項番号
            claim_items: 構成要件リスト
            temperature: 温度パラメータ

        Returns:
            構成要件詳細評価リスト
        """

        prompt_builder = ClaimItemDetailPromptBuilder()
        system_prompt = prompt_builder.build_system_prompt()
        user_prompt = prompt_builder.build_user_prompt(
            invention_claims=invention_claims,
            claim_number=claim_number,
            claim_items=claim_items,
        )

        try:
            # AI呼び出し
            item_result = await self._service._adapter.generate_json(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=temperature,
                max_tokens=8000,
            )

            result_list = item_result.get("claim_item_details", [])

            self._logger.info(
                f"構成要件詳細評価完了: {patent_number} 請求項{claim_number} ({len(result_list)}件)"
            )
            return result_list
        except Exception as e:
            self._logger.error(
                f"構成要件詳細評価エラー: {patent_number} 請求項{claim_number}, {e}"
            )
            return []

    @private
    async def _fetch_target_patents(
        self,
        target_patent_numbers: list[str],
    ) -> list[PatentClearanceData]:
        """
        比較対象特許情報を取得する

        優先順位:
        1. Redis キャッシュ
        2. Azure AI Search

        Args:
            target_patent_numbers: 比較対象特許番号

        Returns:
            比較対象特許情報
        """

        self._logger.info(f"比較対象特許を取得中: {target_patent_numbers}")

        filtered_patents = []
        cache_hits = 0
        cache_misses = 0
        search_hits = 0
        search_misses = 0
        not_found_patents = []
        for patent_number in target_patent_numbers:
            patent_data = None
            # 1. キャッシュをチェック
            if self._cache_service:
                patent_data = await self._cache_service.get_patent(patent_number)
                if patent_data:
                    cache_hits += 1
                    filtered_patents.append(patent_data)
                    continue
                else:
                    cache_misses += 1

            # 2. キャッシュミス → Azure AI Searchから取得
            if self._search_adapter:
                patent_data = await self._fetch_from_search_index(patent_number)
                if patent_data:
                    search_hits += 1
                    filtered_patents.append(patent_data)
                    # キャッシュに書き込み
                    if self._cache_service:
                        await self._cache_service.set_patent(patent_number, patent_data)
                        self._logger.debug(f"キャッシュに保存: {patent_number}")
                    continue
                else:
                    search_misses += 1

            # 3. どこにも見つからない場合は記録
            self._logger.warning(f"特許番号 {patent_number} のデータが見つかりません")
            not_found_patents.append(patent_number)

        # 全ての特許が見つからない場合はエラー
        if len(filtered_patents) == 0:
            not_found_list = ", ".join(not_found_patents)
            self._logger.error(
                f"特許データが全て見つかりませんでした: "
                f"見つからない特許: [{not_found_list}] | "
                f"検索対象: {len(target_patent_numbers)}件 | "
                f"検索結果: 0件 | "
                f"キャッシュ: {cache_hits}ヒット/{cache_misses}ミス | "
                f"Azure AI Search: {search_hits}ヒット/{search_misses}ミス"
            )
            raise NotFoundException(
                f"指定された特許番号のデータが全て見つかりませんでした。"
                f"見つからない特許番号: {not_found_list} | "
                f"特許番号のフォーマットを確認してください（例: JP200856939）"
            )

        # 一部見つからない場合は警告ログを出力
        if not_found_patents:
            not_found_list = ", ".join(not_found_patents)
            self._logger.warning(
                f"一部の特許番号が見つかりませんでした: "
                f"見つからない特許: [{not_found_list}] | "
                f"見つかった特許: {len(filtered_patents):,}/{len(target_patent_numbers):,} 件"
            )

        self._logger.info(
            f"特許データ取得完了: [{len(filtered_patents):,}/{len(target_patent_numbers):,} 件] | "
            f"キャッシュ: [{cache_hits:,} ヒット/{cache_misses:,} ミス] | "
            f"Azure AI Search: [{search_hits:,} ヒット/{search_misses:,} ミス]"
        )
        return filtered_patents

    @private
    async def _fetch_from_search_index(
        self,
        patent_number: str,
    ) -> PatentClearanceData | None:
        """
        Azure AI Searchインデックスから特許データを取得する

        Args:
            patent_number: 特許番号（ハイフン付き/なし両対応）

        Returns:
            特許データ
        """

        if not self._search_adapter:
            self._logger.warning("Azure AI Searchアダプターが設定されていません")
            return None

        try:
            self._logger.debug(
                f"Azure AI Searchで特許データを検索開始: {patent_number}"
            )
            # インデックスから取得（特許番号で検索）
            document = await self._search_adapter.search_by_patent_number(patent_number)
            if not document:
                self._logger.debug(
                    f"特許番号({patent_number})に対応する特許データがインデックスに存在しません"
                )
                return None

            patent_data: PatentClearanceData = {
                "patent_number": document.get("patent_number", patent_number),
                "patent_code": document.get("patent_code", patent_number),
                "title": document.get("title", ""),
                "abstract": document.get("summary", ""),
                "claims": document.get("claims", "請求項情報なし"),
                "description": document.get("summary", ""),
                # 拡張メタデータ
                "applicant": document.get("applicant"),
                "inventor": document.get("inventor"),
                "application_date": document.get("application_date"),
                "publication_date": document.get("publication_date"),
                "registration_date": document.get("registration_date"),
                "kind_code": document.get("kind_code"),
                "claim_images": document.get("claim_images", []),
                "claims_detail": document.get(
                    "claims_detail", []
                ),  # 請求項詳細（構成要件を含む）
            }

            self._logger.debug(f"インデックスから特許データを取得: {patent_number}")
            return patent_data
        except Exception as e:
            self._logger.error(
                f"インデックスからのデータ取得エラー: {patent_number}, {e}"
            )
            return None

    async def fetch_claim_details(
        self,
        patent_number: str,
    ) -> list[ClaimSchema]:
        """
        特許の請求項詳細を取得する（Azure AI Searchから）

        Args:
            patent_number: 特許番号

        Returns:
            請求項詳細
        """

        if not self._search_adapter:
            self._logger.warning("Azure AI Searchアダプターが設定されていません")
            return []

        # Azure AI Searchから取得
        try:
            results = await self._search_adapter.search(
                query="",
                filter_expression=f"patent_number eq '{patent_number}'",
                select=["claims_detail", "claim_images"],
                top=1,
            )

            if not results or len(results) == 0:
                self._logger.debug(f"特許番号 {patent_number} が見つかりません")
                return []

            document = results[0]
            claims_detail = document.get("claims_detail", [])
            claim_images_refs = document.get("claim_images", [])
            # 請求項ごとに画像を紐付け
            claim_schemas = []
            for claim_data in claims_detail:
                claim_number = claim_data["claim_number"]
                # この請求項に紐づく画像を取得
                claim_images = []
                for img_ref in claim_images_refs:
                    if img_ref.get("claim_number") == claim_number:
                        # Blob Storageから画像を取得してBase64エンコード
                        if self._image_service:
                            try:
                                image_data = await self._image_service.fetch_image(
                                    img_ref["blob_path"]
                                )
                                if image_data:  # 画像データが取得できた場合のみ追加
                                    # ファイル名から拡張子を抽出
                                    filename = img_ref.get("filename", "")
                                    file_extension = (
                                        filename.split(".")[-1].lower()
                                        if "." in filename
                                        else "tif"
                                    )
                                    claim_images.append(
                                        ClaimImageSchema(
                                            filename=filename,
                                            image_data=image_data,
                                            image_format=img_ref.get(
                                                "category", "Unknown"
                                            ),
                                            file_extension=file_extension,
                                            reference_tag=img_ref.get("reference_tag"),
                                        )
                                    )
                            except Exception as e:
                                self._logger.warning(
                                    f"画像取得エラー: {img_ref['blob_path']}, {e}"
                                )

                # 従属請求項番号を文字列に変換する
                dependent_nums = claim_data.get("dependent_claim_numbers")
                if dependent_nums:
                    dependent_nums = [str(n) for n in dependent_nums]

                claim_schemas.append(
                    ClaimSchema(
                        claim_number=str(claim_data["claim_number"]),  # 文字列に変換
                        claim_text=claim_data["claim_text"],
                        claim_type=claim_data.get("claim_type"),
                        dependent_claim_numbers=dependent_nums,
                        images=claim_images,
                    )
                )

            self._logger.debug(
                f"特許番号 {patent_number} の請求項詳細を取得: {len(claim_schemas)}件"
            )

            return claim_schemas

        except Exception as e:
            self._logger.error(f"請求項詳細の取得エラー: {patent_number}, {e}")
            return []

    @private
    async def _evaluate_single_claim_item_features(
        self,
        invention_claims: str,
        patent_number: str,
        claim_number: str,
        claim_items: list[dict],
        temperature: float,
    ) -> list[dict]:
        """
        単一請求項の構成要件レベルの製品特徴評価を実行（並列処理用）

        Args:
            invention_claims: 開発製品の請求項
            patent_number: 特許番号
            claim_number: 請求項番号
            claim_items: 構成要件リスト
            temperature: 温度パラメータ

        Returns:
            構成要件レベルの製品特徴評価リスト
        """

        prompt_builder = ClaimItemFeatureEvaluationPromptBuilder()
        system_prompt = prompt_builder.build_system_prompt()
        user_prompt = prompt_builder.build_user_prompt(
            invention_claims=invention_claims,
            claim_number=claim_number,
            claim_items=claim_items,
        )

        try:
            # AI呼び出し
            item_result = await self._service._adapter.generate_json(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=temperature,
                max_tokens=8000,
            )

            result_list = item_result.get("claim_item_details", [])

            self._logger.info(
                f"構成要件レベルの製品特徴評価完了: {patent_number} 請求項{claim_number} ({len(result_list)}件)"
            )
            return result_list
        except Exception as e:
            self._logger.error(
                f"構成要件レベルの製品特徴評価エラー: {patent_number} 請求項{claim_number}, {e}"
            )
            return []

    @private
    def _generate_google_patents_url(
        self,
        patent_code: str,
    ) -> str:
        """
        特許コードからGoogle Patents URLを生成する

        Args:
            patent_code: 特許コード（例: JP7748603, JP2021-123456）

        Returns:
            Google Patents URL
        """
        # ハイフンを除去して正規化
        normalized_code = patent_code.strip().replace("-", "")
        return f"https://patents.google.com/patent/{normalized_code}"

    @private
    async def _search_similar_patents_by_text(
        self,
        query_text: str,
        top: int = 1000,
    ) -> list[str]:
        """
        テキストからベクトル検索で類似特許番号を抽出する

        Args:
            query_text: 検索クエリテキスト（発明説明テキストまたはキーワード）
            top: 取得件数（1-1000件、デフォルト: 1000）

        Returns:
            類似特許番号リスト（上位top件）

        Raises:
            ExternalServiceException: Azure APIでエラーが発生した場合
        """

        if not self._openai_adapter:
            self._logger.error("Azure OpenAI アダプターが設定されていません")
            raise ValueError("Azure OpenAI アダプターが設定されていません")

        if not self._search_adapter:
            self._logger.error("Azure AI Search アダプターが設定されていません")
            raise ValueError("Azure AI Search アダプターが設定されていません")

        try:
            # 1. Azure OpenAI Embeddingでテキストをベクトル化
            self._logger.info(
                f"Embedding生成中... (テキスト長: {len(query_text)}文字)"
            )
            query_vector = await self._openai_adapter.create_embedding(query_text)
            self._logger.info(f"Embedding生成完了 (ベクトル次元: {len(query_vector)})")

            # 2. Azure AI Searchでベクトル検索を実行
            self._logger.info(f"ベクトル検索実行中... (取得件数: {top}件)")
            search_results = await self._search_adapter.vector_search(
                query_vector=query_vector,
                top=top,
                select=[
                    "patent_number",
                ],
            )
            self._logger.info(f"検索完了 (取得件数: {len(search_results)}件)")

            # 3. 特許番号リストを抽出
            patent_numbers = [
                result.get("patent_number", "")
                for result in search_results
                if result.get("patent_number")
            ]

            self._logger.info(
                f"類似特許番号を抽出完了: {len(patent_numbers)}件 / {top}件"
            )
            return patent_numbers

        except Exception as e:
            self._logger.error(f"類似特許検索でエラーが発生しました: {str(e)}")
            from app.core.exceptions import ExternalServiceException

            raise ExternalServiceException(
                message=f"類似特許検索に失敗しました: {str(e)}",
                service_name="Azure AI Search / Azure OpenAI",
            ) from e
