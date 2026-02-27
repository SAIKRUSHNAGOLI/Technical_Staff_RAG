import logging
import re

import fitz  # PyMuPDF
import pytesseract
from PIL import Image

from app.api.application.prompt_builders.patent import ClaimTablePromptBuilder
from app.api.domain.entities.patent import ClaimTableEntity
from app.api.infra.adapters import AzureOpenAIAdapter
from app.decorators.access_control import private
from app.enums import ExtractionMethod, ExtractionMode, VisionDetail

logger = logging.getLogger(__name__)

__all__ = [
    "PatentAnalysisService",
]


class PatentAnalysisService:
    """
    特許分析サービス

    - 特許分析に関するビジネスロジックを実装
    - Azure OpenAI Adapterを使用してAI処理を実行
    """

    def __init__(self, openai_adapter: AzureOpenAIAdapter):
        """
        コンストラクタ

        Args:
            openai_adapter: Azure OpenAI アダプター
        """
        self._adapter = openai_adapter

    async def extract_claim_table_from_pdf(
        self,
        pdf_binary: bytes,
        temperature: float = 0.1,
        prompt_builder: ClaimTablePromptBuilder | None = None,
        mode: ExtractionMode = ExtractionMode.TEXT,
        vision_detail: VisionDetail = VisionDetail.HIGH,
    ) -> ClaimTableEntity:
        """
        PDFファイルから特許請求項表を抽出する

        modeパラメータで抽出方法を制御します：
        - mode=TEXT: 埋め込みテキスト→Tesseract OCR（高速、低コスト）
        - mode=VISION: Vision API使用（高コスト、レート制限あり）

        Args:
            pdf_binary: PDFファイルのバイナリデータ
            temperature: 温度パラメータ（0.0-2.0、低いほど決定論的）
            prompt_builder: プロンプトビルダー（未指定時はデフォルトを使用）
            mode: 抽出モード（TEXT/VISION）
            vision_detail: Vision API使用時の詳細度（LOW/HIGH/AUTO）

        Returns:
            請求項表エンティティ

        Raises:
            ValueError: PDF解析に失敗した場合
        """

        # PDFからテキストを抽出（モード別処理）
        extraction_method: ExtractionMethod
        if mode == ExtractionMode.VISION:
            # Visionモード: Vision APIを使用
            pdf_text = await self._extract_text_from_pdf_with_vision(
                pdf_binary,
                detail=vision_detail,
                temperature=temperature,
            )
            extraction_method = ExtractionMethod.VISION_API
        else:
            # Textモード: 埋め込みテキスト→Tesseract OCRの順で試す
            pdf_text = self._extract_text_from_pdf(pdf_binary)
            if len(pdf_text.strip()) > 100:
                # 埋め込みテキストが十分に抽出できた
                extraction_method = ExtractionMethod.TEXT_EMBEDDED
            else:
                # 埋め込みテキストが少ない→Tesseract OCRを使用
                pdf_text = self._extract_text_from_pdf_with_ocr(pdf_binary)
                extraction_method = ExtractionMethod.OCR

        if not pdf_text.strip():
            raise ValueError("PDFからテキストを抽出できませんでした")

        # プロンプトビルダーを使用してプロンプトを構築
        if prompt_builder is None:
            prompt_builder = ClaimTablePromptBuilder()

        system_prompt = prompt_builder.build_system_prompt()
        user_prompt = prompt_builder.build_user_prompt(pdf_text)

        # JSON形式で構成表を生成する
        try:
            result = await self._adapter.generate_json(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=None,
                response_model=ClaimTableEntity,
                max_tokens=None,
            )
        except Exception as e:
            logger.error(f"請求項テーブル生成に失敗しました: {str(e)}")
            raise

        entity = ClaimTableEntity(**result)
        entity.extraction_method = extraction_method
        return entity

    @private
    async def _extract_text_from_pdf_auto(
        self,
        pdf_binary: bytes,
        force_vision: bool = False,
        vision_detail: VisionDetail = VisionDetail.HIGH,
        temperature: float = 0.1,
    ) -> str:
        """
        PDFからテキストを自動抽出する（テキスト/画像の判定付き）

        Args:
            pdf_binary: PDFファイルのバイナリデータ
            force_vision: Trueの場合、強制的にVision APIを使用
            vision_detail: Vision API使用時の詳細度（LOW/HIGH/AUTO）
            temperature: Vision API使用時の温度パラメータ

        Returns:
            抽出されたテキスト
        """

        # 強制的にVision APIを使用する場合
        if force_vision:
            return await self._extract_text_from_pdf_with_vision(
                pdf_binary,
                detail=vision_detail,
                temperature=temperature,
            )

        # PDFからテキスト抽出を試みる
        text = self._extract_text_from_pdf(pdf_binary)
        # テキストが十分に抽出できた場合はそのまま返す
        if len(text.strip()) > 100:
            return text

        # テキストがほとんど抽出できない場合、PDFが画像ベースの場合と判定してVision APIを使用する
        return await self._extract_text_from_pdf_with_vision(
            pdf_binary,
            detail=vision_detail,
            temperature=temperature,
        )

    @private
    def _extract_text_from_pdf(self, pdf_binary: bytes) -> str:
        """
        PDFからテキストを抽出する（PyMuPDF）

        Args:
            pdf_binary: PDFファイルのバイナリデータ

        Returns:
            抽出されたテキスト

        Note:
            PyMuPDFを使用することで日本語PDFにも対応しています。
            テキストが埋め込まれていないスキャンPDFの場合、
            テキストが取得できない可能性があります。
        """

        # PDFデータを開く
        doc = fitz.open(stream=pdf_binary, filetype="pdf")
        # ページごとにテキストを抽出する
        text_parts = []
        for page in doc:
            text = page.get_text()
            if text and text.strip():
                text_parts.append(text)

        doc.close()
        return "\n\n".join(text_parts)

    @private
    async def _extract_text_from_pdf_with_vision(
        self,
        pdf_binary: bytes,
        detail: VisionDetail = VisionDetail.HIGH,
        temperature: float = 0.1,
    ) -> str:
        """
        PDFからテキストを抽出する（Vision API / OCR）

        スキャンPDFや画像のみのPDFに対応します。
        各ページを画像として抽出し、Vision APIで読み取ります。

        Args:
            pdf_binary: PDFファイルのバイナリデータ
            detail: 画像の詳細度（LOW/HIGH/AUTO）
            temperature: 温度パラメータ

        Returns:
            抽出されたテキスト
        """

        # PDFデータを開く
        doc = fitz.open(stream=pdf_binary, filetype="pdf")
        # ページごとにテキストを抽出する
        text_parts = []
        for page_num, page in enumerate(doc, start=1):
            # ページを画像として取得（高解像度）
            # dpi=150は良好な品質とファイルサイズのバランス
            pix = page.get_pixmap(dpi=150)
            # 画像をPNG形式でバイナリ化する
            image_binary = pix.tobytes(output="png")

            # Vision APIでテキストを抽出
            system_prompt = """あなたは特許文書のOCR専門家です。
画像に写っている特許文書のテキストを正確に抽出してください。
以下のルールを守ってください：
- レイアウトや段組みを維持する
- 請求項番号や構造を正確に再現する
- 参照符号（[10]、[20]など）を正確に記録する
- 画像中の全てのテキストを漏れなく抽出する
- OCRエラーや誤字は推測して修正する
"""

            user_prompt = f"ページ{page_num}の特許文書テキストを抽出してください。"
            result = await self._adapter.analyze_image(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                image_data=image_binary,
                temperature=temperature,
                detail=detail,
                max_tokens=4000,  # 特許文書は長いため多めに設定
            )

            extracted_text = result["content"]
            if extracted_text and extracted_text.strip():
                text_parts.append(f"=== ページ {page_num} ===\n{extracted_text}")

        doc.close()
        if not text_parts:
            raise ValueError("テキストの抽出に失敗しました。（Vision API）")

        return "\n\n".join(text_parts)

    @private
    def _normalize_ocr_text(self, text: str) -> str:
        """
        OCRの典型的な誤認識パターンを補正する

        特許文書に特化した後処理を行います：
        - 範囲記号の修正（て、ー、一 → 〜）
        - 単位の修正（以m、んm → μm）
        - 不要なスペースの削除

        Args:
            text: OCRの生テキスト

        Returns:
            補正後のテキスト
        """

        # 1. 範囲記号の修正（数字の間の「て」「ー」「一」を「〜」に）
        text = re.sub(r"(\d+)\s*[てー一]\s*(\d+)", r"\1〜\2", text)

        # 2. 単位の修正
        text = text.replace("以m", "μm")
        text = text.replace("んm", "μm")
        text = text.replace("んん", "")

        # 3. 日本語文字間の不要なスペースを削除
        text = re.sub(r"([ぁ-んァ-ヶー])\s+([ぁ-んァ-ヶー])", r"\1\2", text)

        return text

    @private
    def _extract_text_from_pdf_with_ocr(
        self,
        pdf_binary: bytes,
    ) -> str:
        """
        PDFからテキストを抽出する（Tesseract OCR）

        画像ベースのPDFに対応します。
        各ページを高解像度（600dpi）で画像として抽出し、Tesseract OCRで読み取ります。
        前処理は行わず、元画像の品質を最大限活用します。

        Args:
            pdf_binary: PDFファイルのバイナリデータ

        Returns:
            抽出されたテキスト

        Raises:
            ValueError: テキスト抽出に失敗した場合
        """

        doc = fitz.open(stream=pdf_binary, filetype="pdf")
        text_parts = []
        for page_num, page in enumerate(doc, start=1):
            # ページを画像として取得（超高解像度）
            # dpi=600で細かい文字も正確に認識
            pix = page.get_pixmap(dpi=600)
            # PIL Imageに変換
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)

            # OCRでテキストを抽出する
            extracted_text = pytesseract.image_to_string(
                img,
                lang="eng+jpn",  # 英語優先（数字に強い、漢字の誤認識が少ない）+ 日本語
                config="--psm 6 --oem 3",  # PSM 6: 単一の均一なテキストブロック, OEM 3: デフォルト+LSTM
            )
            if extracted_text and extracted_text.strip():
                # OCR誤認識を補正
                normalized_text = self._normalize_ocr_text(extracted_text)
                text_parts.append(f"=== ページ {page_num} ===\n{normalized_text}")

        doc.close()
        if not text_parts:
            raise ValueError("テキストの抽出に失敗しました。（Tesseract OCR）")

        return "\n\n".join(text_parts)
