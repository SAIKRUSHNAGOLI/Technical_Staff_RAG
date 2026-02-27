import base64
import logging

from typing_extensions import override

from app.api.application.presenters import PresenterProtocol
from app.api.application.repositories.mcp.patent import ClaimExtractRepositoryProtocol
from app.api.application.services.patent import PdfImageExtractionService
from app.api.application.usecases.abstract_async_usecase import AbstractAsyncUsecase
from app.api.domain.entities.patent import ClaimEntity
from app.api.presentation.request.mcp.patent import ClaimExtractRequest
from app.api.presentation.response.mcp.patent import ClaimExtractResponse
from app.api.presentation.response.mcp.patent.schema import (
    ClaimExtractSchema,
    ClaimImageSchema,
    ClaimItemSchema,
)
from app.core.exceptions import BadRequestException
from app.decorators.access_control import private
from app.utils.patent_utils import (
    generate_tag_patterns,
    normalize_patent_number,
    normalize_reference_tag,
)

logger = logging.getLogger(__name__)

__all__ = [
    "ClaimExtractUsecase",
]


class ClaimExtractUsecase(
    AbstractAsyncUsecase[
        PresenterProtocol[
            ClaimExtractRequest,
            ClaimExtractResponse,
        ]
    ]
):
    """
    ユースケース（特許請求項抽出ツール）
    """

    def __init__(self, repository: ClaimExtractRepositoryProtocol) -> None:
        """
        コンストラクタ

        Args:
            repository: リポジトリ
        """
        self._repository = repository

    @override
    async def execute(
        self,
        presenter: PresenterProtocol[
            ClaimExtractRequest,
            ClaimExtractResponse,
        ],
    ) -> None:
        request = presenter.request

        # Base64デコードしてPDFバイナリに変換する
        try:
            pdf_binary = base64.b64decode(request.pdf_content, validate=True)
        except Exception as e:
            raise BadRequestException(
                f"PDFのBase64デコードに失敗しました: {str(e)}"
            ) from e

        # PDFバイナリデータの検証
        if not pdf_binary:
            raise BadRequestException("PDFデータが空です")

        # PDFから特許クレームを抽出する
        entity = await self._repository.extract_claims_from_pdf(
            pdf_binary=pdf_binary,
            temperature=request.temperature,
            mode=request.mode,
        )

        # PDFから画像を抽出し、請求項にマッピング
        image_mapping = self._build_claim_image_mapping(pdf_binary, entity.claims)

        # レスポンスデータを構築する
        claims: list[ClaimExtractSchema] = []
        for claim_entity in entity.claims:
            # 各請求項の構成要素をスキーマに変換（画像を含む）
            claim_items = []
            for item in claim_entity.claim_items:
                # 構成要素に紐づく画像を取得
                item_key = f"{claim_entity.claim_number}:{item.item_number}"
                item_images = image_mapping.get(("item", item_key), [])

                claim_items.append(
                    ClaimItemSchema(
                        item_number=item.item_number,
                        description=item.description,
                        reference_numbers=item.reference_numbers,
                        images=item_images,
                    )
                )

            # 請求項に紐づく画像を取得（構成要素に紐づかない画像）
            claim_images = image_mapping.get(("claim", claim_entity.claim_number), [])

            # 請求項スキーマを作成
            claims.append(
                ClaimExtractSchema(
                    claim_number=claim_entity.claim_number,
                    claim_text=claim_entity.claim_text,
                    claim_type=claim_entity.claim_type,
                    dependent_claim_numbers=claim_entity.dependent_claim_numbers,
                    claim_items=claim_items,
                    summary=claim_entity.summary,
                    images=claim_images,
                )
            )

        # 特許コードを設定（LLMが返さない場合は特許番号を正規化）
        patent_code = entity.patent_code
        if not patent_code and entity.patent_number:
            patent_code = normalize_patent_number(entity.patent_number)

        presenter.response = ClaimExtractResponse(
            patent_code=patent_code,
            patent_number=entity.patent_number,
            kind_code=entity.kind_code,
            title=entity.title,
            application_date=entity.application_date,
            publication_date=entity.publication_date,
            registration_date=entity.registration_date,
            applicant=entity.applicant,
            inventor=entity.inventor,
            claims=claims,
            summary=entity.summary,
            extraction_method=entity.extraction_method,
        )

    @private
    def _build_claim_image_mapping(
        self,
        pdf_binary: bytes,
        claims: list[ClaimEntity],
    ) -> dict[tuple[str, str], list[ClaimImageSchema]]:
        """
        PDFから画像を抽出し、請求項にマッピングする

        Args:
            pdf_binary: PDFバイナリデータ
            claims: 請求項エンティティのリスト

        Returns:
            画像マッピング辞書
            - キー: ("claim", claim_number) または ("item", "claim_number:item_number")
            - 値: ClaimImageSchemaのリスト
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

            # 画像マッピング辞書を初期化
            image_mapping: dict[tuple[str, str], list[ClaimImageSchema]] = {}
            # 各画像について、マッピング先の請求項を探す
            for img in images:
                if not img.reference_tag:
                    # 参照タグなしの画像はスキップ
                    logger.warning(
                        f"参照タグなしの画像をスキップ: ページ{img.page_number}"
                    )
                    continue

                # 直接マッピング用のパターンを生成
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

                # ファイル拡張子を取得（PyMuPDFが返す実際の形式）
                # img.image_format には "png", "jpeg", "jpg", "tiff" 等が入っている
                file_extension = img.image_format.lower()

                # ファイル名を生成（PDFから抽出した場合）
                # 形式: page_{ページ番号}_{参照タグ}.{拡張子}
                if img.reference_tag:
                    # 参照タグから特殊文字を除去
                    safe_tag = img.reference_tag.replace("【", "").replace("】", "")
                    filename = f"page_{img.page_number}_{safe_tag}.{file_extension}"
                else:
                    filename = f"page_{img.page_number}_image.{file_extension}"

                # 画像スキーマを作成
                image_schema = ClaimImageSchema(
                    filename=filename,
                    image_data=base64.b64encode(img.image_binary).decode("utf-8"),
                    image_format=img.image_format,
                    file_extension=file_extension,
                    page_number=img.page_number,
                    position_x=img.position_x,
                    position_y=img.position_y,
                    width=img.width,
                    height=img.height,
                    reference_tag=img.reference_tag,
                )
                # 各請求項をチェックする
                found_mapping = False
                for claim in claims:
                    # 構成要素の説明文をチェックする
                    mapped = False
                    for item in claim.claim_items:
                        for pattern in search_patterns:
                            if pattern in item.description:
                                item_key = f"{claim.claim_number}:{item.item_number}"
                                key = ("item", item_key)
                                if key not in image_mapping:
                                    image_mapping[key] = []
                                image_mapping[key].append(image_schema)
                                mapped = True
                                found_mapping = True
                                break
                        if mapped:
                            break

                    # 構成要素で見つからなければ請求項全文をチェック
                    if not mapped:
                        for pattern in search_patterns:
                            if claim.claim_text and pattern in claim.claim_text:
                                key = ("claim", claim.claim_number)
                                if key not in image_mapping:
                                    image_mapping[key] = []
                                image_mapping[key].append(image_schema)
                                found_mapping = True
                                break

                if not found_mapping:
                    logger.warning(
                        f"マッピング先の請求項が見つかりませんでした: タグ={img.reference_tag}"
                    )

            return image_mapping
        except Exception as e:
            # 画像抽出に失敗しても、クレーム抽出は成功として扱う
            logger.error(f"画像抽出中にエラー: {str(e)}", exc_info=True)
            return {}
