import logging
import re

import fitz

from app.api.domain.entities.patent import (
    ExtractedImageEntity,
)
from app.decorators.access_control import private

logger = logging.getLogger(__name__)


class PdfImageExtractionService:
    """
    PDF画像抽出サービス

    PDFから化学構造式などの画像を抽出し、フィルタリングします。
    """

    # フィルタリング設定
    MIN_IMAGE_SIZE = 35  # 最小画像サイズ（ピクセル）- 化学式などの小さな画像も含める
    # 参照タグパターン（全角・半角両対応）
    REFERENCE_TAG_PATTERN = (
        r"【化\d+】|【図\d+】|【表\d+】|\[化\d+\]|\[図\d+\]|\[表\d+\]"
    )

    def __init__(self, pdf_binary: bytes) -> None:
        """
        コンストラクタ

        Args:
            pdf_binary: PDFバイナリデータ
        """
        self._pdf_binary = pdf_binary
        self._doc = None
        self._all_text = ""
        self._reference_tags = set()
        self._claim_regions = []

    def extract_images(self) -> list[ExtractedImageEntity]:
        """
        PDFから画像を抽出する

        Returns:
            抽出した画像データ
        """

        try:
            self._doc = fitz.open(stream=self._pdf_binary, filetype="pdf")
            self._extract_reference_tags()
            self._extract_claim_regions()
            logger.info(f"[画像抽出] 検出された参照タグ: {self._reference_tags}")
            logger.info(
                f"[画像抽出] 検出された請求項範囲: {len(self._claim_regions)}件"
            )

            images = self._extract_all_images()
            logger.info(f"[画像抽出] 抽出された全画像数: {len(images)}")
            for idx, img in enumerate(images, 1):
                logger.info(
                    f"  画像{idx}: ページ{img.page_number}, "
                    f"サイズ={img.width}x{img.height}px, "
                    f"位置=({img.position_x:.1f}, {img.position_y:.1f})"
                )

            filtered_images = self._filter_images(images)
            logger.info(f"[画像抽出] フィルタリング後の画像数: {len(filtered_images)}")
            for idx, img in enumerate(filtered_images, 1):
                logger.info(
                    f"  フィルタ後{idx}: ページ{img.page_number}, "
                    f"参照タグ={img.reference_tag or 'なし'}"
                )

            return filtered_images
        finally:
            if self._doc:
                self._doc.close()

    def extract_tag_mappings(self) -> dict[str, list[str]]:
        """
        PDFから参照タグの対応関係を抽出する

        例: 【化１】 → ["構造（Ｉａ）", "式(Ia)"]

        Returns:
            参照タグのマッピング辞書
        """

        try:
            self._doc = fitz.open(stream=self._pdf_binary, filetype="pdf")
            mappings = self._extract_tag_mappings()
            return mappings
        finally:
            if self._doc:
                self._doc.close()

    @private
    def _extract_reference_tags(self) -> None:
        """
        PDFテキストから参照タグを抽出する

        Returns:
            参照タグ
        """
        for page in self._doc:
            text = page.get_text()
            self._all_text += text
            tags = re.findall(self.REFERENCE_TAG_PATTERN, text)
            self._reference_tags.update(tags)

    @private
    def _extract_claim_regions(self) -> None:
        """
        請求項の範囲（ページと座標）を抽出する

        請求項の開始位置と終了位置を検出し、
        各請求項のページ番号とy座標範囲を保存します。

        【請求項xx】や【化図表X】以外の【】見出しが出現したら、
        そこで請求項範囲を中断します。
        """
        # 請求項関連パターン（範囲に含める）
        claim_pattern = r"【請求項\d+】"
        reference_pattern = r"【[化図表]\d+】"  # 参照タグ

        # 除外する見出しパターン（請求項範囲を中断）
        # 【請求項xx】と【化図表X】以外の全ての【】見出し
        interrupting_section_pattern = r"【(?!請求項\d+】)(?![化図表]\d+】).*】"

        all_positions = []

        for page_num, page in enumerate(self._doc, start=1):
            # ページ内のテキストブロックを取得（位置情報付き）
            blocks = page.get_text("dict")["blocks"]

            for block in blocks:
                if block.get("type") != 0:  # テキストブロックのみ
                    continue

                for line in block.get("lines", []):
                    for span in line.get("spans", []):
                        text = span.get("text", "")
                        y_position = span["bbox"][1]  # y座標（上端）

                        # 請求項の開始を検出
                        if re.search(claim_pattern, text):
                            all_positions.append(
                                {
                                    "type": "claim_start",
                                    "page": page_num,
                                    "y": y_position,
                                    "text": text,
                                }
                            )
                            logger.info(
                                f"[請求項範囲] 請求項開始を検出: ページ{page_num}, y={y_position:.1f}, テキスト={text}"
                            )

                        # 参照タグを検出（請求項範囲内で許可）
                        elif re.search(reference_pattern, text):
                            all_positions.append(
                                {
                                    "type": "reference_tag",
                                    "page": page_num,
                                    "y": y_position,
                                    "text": text,
                                }
                            )
                            logger.info(
                                f"[請求項範囲] 参照タグを検出: ページ{page_num}, y={y_position:.1f}, テキスト={text}"
                            )

                        # 中断する見出しを検出
                        elif re.search(interrupting_section_pattern, text):
                            all_positions.append(
                                {
                                    "type": "section_interrupt",
                                    "page": page_num,
                                    "y": y_position,
                                    "text": text,
                                }
                            )
                            logger.info(
                                f"[請求項範囲] 中断セクションを検出: ページ{page_num}, y={y_position:.1f}, テキスト={text}"
                            )

        # 請求項範囲を構築
        if not all_positions:
            logger.warning("[請求項範囲] マーカーが見つかりませんでした")
            return

        claim_starts = [p for p in all_positions if p["type"] == "claim_start"]
        if not claim_starts:
            logger.warning("[請求項範囲] 請求項開始マーカーが見つかりませんでした")
            return

        # 請求項範囲の区間を構築
        # 【請求項xx】で開始、次の【請求項xx】以外の【】見出しで終了
        in_claim_region = False
        current_region_start = None

        for _i, pos in enumerate(all_positions):
            if pos["type"] == "claim_start":
                # 請求項開始
                if not in_claim_region:
                    current_region_start = pos
                    in_claim_region = True
                    logger.info(
                        f"[請求項範囲] 範囲開始: ページ{pos['page']}, y={pos['y']:.1f}"
                    )

            elif pos["type"] == "section_interrupt":
                # 中断セクション検出
                if in_claim_region and current_region_start:
                    # 現在の区間を終了
                    self._add_claim_region(
                        current_region_start["page"],
                        current_region_start["y"],
                        pos["page"],
                        pos["y"],
                    )
                    logger.info(
                        f"[請求項範囲] 範囲中断: ページ{pos['page']}, y={pos['y']:.1f}, セクション={pos['text']}"
                    )
                    in_claim_region = False
                    current_region_start = None

        # 最後の区間を処理（終了マーカーがない場合）
        if in_claim_region and current_region_start:
            last_page = len(self._doc)
            last_y = self._doc[last_page - 1].rect.height
            self._add_claim_region(
                current_region_start["page"],
                current_region_start["y"],
                last_page,
                last_y,
            )
            logger.info(f"[請求項範囲] 範囲終了（PDFの終わりまで）: ページ{last_page}")

    @private
    def _add_claim_region(
        self, start_page: int, start_y: float, end_page: int, end_y: float
    ) -> None:
        """
        請求項範囲の区間を追加する

        Args:
            start_page: 開始ページ番号
            start_y: 開始y座標
            end_page: 終了ページ番号
            end_y: 終了y座標
        """
        # ページごとに範囲を分割
        for page_num in range(start_page, end_page + 1):
            page = self._doc[page_num - 1]

            if page_num == start_page and page_num == end_page:
                # 開始ページと終了ページが同じ
                y_start = start_y
                y_end = end_y
            elif page_num == start_page:
                # 開始ページ
                y_start = start_y
                y_end = page.rect.height
            elif page_num == end_page:
                # 終了ページ
                y_start = 0
                y_end = end_y
            else:
                # 中間ページ
                y_start = 0
                y_end = page.rect.height

            self._claim_regions.append(
                {"page": page_num, "y_start": y_start, "y_end": y_end}
            )
            logger.info(f"[請求項範囲] ページ{page_num}: y={y_start:.1f}〜{y_end:.1f}")

    @private
    def _is_in_claim_region(self, img: ExtractedImageEntity) -> bool:
        """
        画像が請求項範囲内にあるかチェックする

        Args:
            img: 画像データ

        Returns:
            請求項範囲内ならTrue、範囲外ならFalse
        """
        # 請求項範囲が検出されていない場合は、すべての画像を許可（フォールバック）
        if not self._claim_regions:
            logger.debug("[請求項範囲チェック] 請求項範囲未検出のため、画像を許可")
            return True

        # 画像のページと座標をチェック
        for region in self._claim_regions:
            if region["page"] == img.page_number:
                # 画像の中心点が請求項範囲内にあるかチェック
                img_center_y = img.position_y + (img.height / 2)
                if region["y_start"] <= img_center_y <= region["y_end"]:
                    logger.debug(
                        f"[請求項範囲チェック] ✅ 画像は請求項範囲内: "
                        f"ページ{img.page_number}, y={img_center_y:.1f} "
                        f"(範囲: {region['y_start']:.1f}〜{region['y_end']:.1f})"
                    )
                    return True

        logger.debug(
            f"[請求項範囲チェック] ❌ 画像は請求項範囲外: "
            f"ページ{img.page_number}, y={img.position_y:.1f}"
        )
        return False

    @private
    def _extract_all_images(self) -> list[ExtractedImageEntity]:
        """
        PDFから全画像を抽出する

        Returns:
            抽出した画像データ
        """

        images = []
        for page_num, page in enumerate(self._doc, start=1):
            image_list = page.get_images(full=True)
            for img_info in image_list:
                xref = img_info[0]
                base_image = self._doc.extract_image(xref)
                # バウンディングボックスを取得
                bbox = page.get_image_bbox(img_info)
                if bbox:
                    x0, y0, x1, y1 = bbox
                    position_x = x0
                    position_y = y0
                    width = x1 - x0
                    height = y1 - y0
                else:
                    # バウンディングボックスが取得できない場合
                    position_x = 0
                    position_y = 0
                    width = base_image["width"]
                    height = base_image["height"]

                images.append(
                    ExtractedImageEntity(
                        page_number=page_num,
                        image_binary=base_image["image"],
                        image_format=base_image["ext"],
                        position_x=position_x,
                        position_y=position_y,
                        width=width,
                        height=height,
                    )
                )

        return images

    @private
    def _filter_images(
        self,
        images: list[ExtractedImageEntity],
    ) -> list[ExtractedImageEntity]:
        """
        画像をフィルタリングする

        フィルタリング条件:
        1. サイズが最小サイズ以上
        2. 参照タグが存在する画像のみ
        3. 請求項範囲内の画像のみ

        Args:
            images: 全画像データ

        Returns:
            フィルタリング後の画像データ
        """

        filtered = []
        for idx, img in enumerate(images, 1):
            # サイズフィルタ（小さすぎる画像を除外）
            if img.width < self.MIN_IMAGE_SIZE or img.height < self.MIN_IMAGE_SIZE:
                logger.info(
                    f"[フィルタ] 画像{idx}を除外: サイズ不足 "
                    f"({img.width}x{img.height}px < {self.MIN_IMAGE_SIZE}px)"
                )
                continue

            # 参照タグとマッチングを試みる（請求項範囲チェック込み）
            logger.info(f"[フィルタ] 画像{idx}のタグマッチング開始...")
            matched_tag = self._find_matching_tag(img)
            if matched_tag:
                img.reference_tag = matched_tag
                filtered.append(img)
                logger.info(f"[フィルタ] ✅ 画像{idx}を保持: タグ={matched_tag}")

        return filtered

    @private
    def _find_matching_tag(
        self,
        img: ExtractedImageEntity,
    ) -> str | None:
        """
        画像に対応する参照タグを探す

        画像の座標周辺（上下左右）のテキストを検索して、
        最も近い参照タグを検出します。

        請求項範囲外の画像は除外されます。

        Args:
            img: 画像データ

        Returns:
            マッチした参照タグ（請求項範囲外の場合はNone）
        """

        # まず、画像が請求項範囲内にあるかチェック
        if not self._is_in_claim_region(img):
            logger.info(
                f"[タグ検索] ❌ 画像は請求項範囲外のため除外: "
                f"ページ{img.page_number}, y={img.position_y:.1f}"
            )
            return None

        page = self._doc[img.page_number - 1]
        # 画像の周辺エリアを定義（画像の上下に余裕を持たせる）
        search_margin = 50  # 画像の上下50pt範囲を検索
        search_rect = fitz.Rect(
            0,  # ページの左端から
            max(0, img.position_y - search_margin),  # 画像の上
            page.rect.width,  # ページの右端まで
            min(
                page.rect.height, img.position_y + img.height + search_margin
            ),  # 画像の下
        )

        # 検索エリア内のテキストを取得
        nearby_text = page.get_text("text", clip=search_rect)
        logger.debug(
            f"[タグ検索] ページ{img.page_number} 画像周辺テキスト(50pt範囲): "
            f"{nearby_text[:100]}..."
            if len(nearby_text) > 100
            else nearby_text
        )

        # 参照タグを検索
        tags = re.findall(self.REFERENCE_TAG_PATTERN, nearby_text)
        if tags:
            # 最初に見つかったタグを返す
            logger.info(f"[タグ検索] ✅ 画像周辺でタグ発見: {tags[0]}")
            return tags[0]

        # 周辺で見つからない場合は、ページ全体から探す（フォールバック）
        logger.debug("[タグ検索] 画像周辺にタグなし、ページ全体を検索中...")
        page_text = page.get_text()
        all_tags = re.findall(self.REFERENCE_TAG_PATTERN, page_text)
        if all_tags:
            # ページ内の最初のタグを返す
            logger.info(f"[タグ検索] ⚠️ ページ全体からタグ発見: {all_tags[0]}")
            return all_tags[0]

        logger.warning(
            f"[タグ検索] ❌ ページ{img.page_number}の画像にマッチするタグが見つかりませんでした"
        )
        return None

    @private
    def _extract_tag_mappings(self) -> dict[str, list[str]]:
        """
        PDF全体から参照タグの対応関係を抽出する

        Returns:
            参照タグのマッピング辞書（例: {"【化１】": ["構造（Ｉａ）", "式(Ia)"]})
        """

        mappings = {}
        # PDF全体のテキストを取得
        full_text = ""
        for page in self._doc:
            full_text += page.get_text()

        # 対応関係のパターンを検索
        # パターン1: 構造（Ｉａ）...【化１】（【化】の前に構造名）
        # パターン2: 【化１】は、構造（Ｉａ）で表される
        # パターン3: 構造（Ｉａ）（【化１】）
        patterns = [
            # 構造(Y)で...【化X】（最も一般的）- 300文字以内
            r"((?:構造|式)\s*[（\(][^）\)]+[）\)])[^【]{0,300}?(【[化図表]\d+】)",
            # 【化X】は、構造(Y)で表される
            r"(【[化図表]\d+】)は[、,]*\s*((?:構造|式)\s*[（\(][^）\)]+[）\)])(?:で表される|を示す|である)",
            # 【化X】は構造(Y)
            r"(【[化図表]\d+】)は\s*((?:構造|式)\s*[（\(][^）\)]+[）\)])",
            # 構造(Y)（【化X】）
            r"((?:構造|式)\s*[（\(][^）\)]+[）\)])[、,]*\s*[（\(]*(【[化図表]\d+】)[）\)]*",
            # 【化X】の構造(Y)
            r"(【[化図表]\d+】)の\s*((?:構造|式)\s*[（\(][^）\)]+[）\)])",
        ]

        for pattern in patterns:
            matches = re.findall(pattern, full_text)
            for match in matches:
                # マッチした順序によって、図番号と構造名が逆の場合がある
                if "【" in match[0]:
                    tag = match[0]
                    structure = match[1]
                else:
                    tag = match[1]
                    structure = match[0]

                if tag not in mappings:
                    mappings[tag] = []
                # 改行や余分な空白を削除して正規化
                structure_normalized = (
                    structure.replace("\n", "").replace("\r", "").strip()
                )
                if structure_normalized and structure_normalized not in mappings[tag]:
                    mappings[tag].append(structure_normalized)

        return mappings
