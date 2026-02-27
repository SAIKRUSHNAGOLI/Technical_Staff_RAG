"""
特許画像サービス

- Blob Storageから画像をダウンロードし、Base64エンコードして返す
- MCPクライアントが外部URLに直接アクセスできない場合に対応する
"""

import base64
import logging
from typing import Optional

from app.api.infra.adapters import AzureBlobStorageAdapter
from app.decorators.access_control import protected

__all__ = [
    "PatentImageService",
]

logger = logging.getLogger(__name__)

# サイズ制限設定
MAX_IMAGE_SIZE_BYTES = 1 * 1024 * 1024  # 1MB
MAX_TOTAL_SIZE_BYTES = 5 * 1024 * 1024  # 5MB


class PatentImageService:
    """
    特許画像サービス

    - Blob Storageから画像をダウンロードし、Base64エンコードしてMCPレスポンスに含める
    """

    def __init__(
        self,
        blob_adapter: AzureBlobStorageAdapter,
    ):
        """
        コンストラクタ

        Args:
            blob_adapter: Azure Blob Storage アダプター
        """
        self._blob_adapter = blob_adapter
        self._cache: dict[str, str] = {}  # blob_path -> base64データのキャッシュ

    @protected
    async def fetch_image(
        self,
        blob_path: str,
        validate_size: bool = True,
    ) -> Optional[str]:
        """
        画像をBase64形式で取得する

        Args:
            blob_path: Blob Storageのパス（例: "v1/images/化1.tiff"）
            validate_size: サイズ検証を実施するか

        Returns:
            Base64エンコード済み画像データ（サイズ超過やエラーの場合はNone）
        """
        # キャッシュチェック
        if blob_path in self._cache:
            logger.debug(f"画像をキャッシュから取得: {blob_path}")
            return self._cache[blob_path]

        try:
            logger.info(f"画像をダウンロード中: {blob_path}")

            # Blob Storageから画像をダウンロード
            image_binary = self._blob_adapter.get_blob(blob_path)
            if validate_size and len(image_binary) > MAX_IMAGE_SIZE_BYTES:
                # サイズ検証
                logger.warning(
                    f"画像サイズが制限を超過: {blob_path} "
                    f"({len(image_binary):,} bytes > {MAX_IMAGE_SIZE_BYTES:,} bytes)"
                )
                return None

            # Base64エンコード
            base64_data = base64.b64encode(image_binary).decode("utf-8")
            logger.info(
                f"画像をBase64エンコード完了: {blob_path} "
                f"(元サイズ: {len(image_binary):,} bytes, "
                f"エンコード後: {len(base64_data):,} chars)"
            )

            # キャッシュに保存
            self._cache[blob_path] = base64_data
            return base64_data
        except FileNotFoundError:
            logger.warning(f"画像がBlob Storageに存在しません: {blob_path}")
            return None
        except Exception as e:
            logger.error(f"画像のダウンロードに失敗: {blob_path}, エラー: {e}")
            return None

    @protected
    async def fetch_images(
        self,
        blob_paths: list[str],
        max_total_size: int = MAX_TOTAL_SIZE_BYTES,
    ) -> dict[str, Optional[str]]:
        """
        複数の画像をBase64形式で取得する

        Args:
            blob_paths: Blob Storageパスのリスト
            max_total_size: 合計サイズの上限（バイト）

        Returns:
            blob_path -> Base64データの辞書
        """

        results: dict[str, Optional[str]] = {}
        total_size = 0
        for blob_path in blob_paths:
            # すでに合計サイズ制限を超えている場合はスキップ
            if total_size >= max_total_size:
                logger.warning(
                    f"合計サイズ制限に達したため残りの画像をスキップ: {blob_path}"
                )
                results[blob_path] = None
                continue

            # 画像を取得
            base64_data = await self.fetch_image(blob_path)
            if base64_data:
                # Base64文字列からバイトサイズを推定（約4/3倍）
                estimated_size = len(base64_data) * 3 // 4
                total_size += estimated_size
                if total_size > max_total_size:
                    logger.warning(
                        f"画像追加により合計サイズ制限を超過: {blob_path} "
                        f"(合計: {total_size:,} bytes > {max_total_size:,} bytes)"
                    )
                    results[blob_path] = None
                    continue

            results[blob_path] = base64_data

        logger.info(
            f"画像一括ダウンロード完了: "
            f"{len([v for v in results.values() if v is not None])}/{len(blob_paths)} 件成功, "
            f"合計サイズ: {total_size:,} bytes"
        )
        return results

    @protected
    def clear_cache(self) -> None:
        """
        キャッシュをクリアする
        """
        logger.info(f"画像キャッシュをクリア: {len(self._cache)} 件")
        self._cache.clear()

    @protected
    def get_cache_size(self) -> int:
        """
        キャッシュサイズ（エントリ数）を取得する

        Returns:
            キャッシュエントリ数
        """
        return len(self._cache)
