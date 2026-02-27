"""
構成要件抽出サービス

請求項テキストから構成要件（claim items）を抽出します。
"""

import json
import logging
from typing import Any

from pydantic import BaseModel, Field

from app.api.application.prompt_builders.patent import ClaimItemExtractPromptBuilder
from app.api.infra.adapters import AzureOpenAIAdapter

logger = logging.getLogger(__name__)

__all__ = [
    "ClaimItemExtractionService",
]


class ClaimItemsResponse(BaseModel):
    """
    構成要件抽出レスポンス

    複数の構成要件をリストで保持します。
    """

    claim_items: list[dict[str, Any]] = Field(
        default_factory=list,
        description="構成要件のリスト",
    )


class ClaimItemExtractionService:
    """
    構成要件抽出サービス

    Azure OpenAIを使用して請求項テキストから構成要件を抽出します。
    """

    def __init__(
        self,
        openai_adapter: AzureOpenAIAdapter,
        prompt_builder: ClaimItemExtractPromptBuilder,
        temperature: float = 0.1,
        max_tokens: int = 16000,
    ) -> None:
        """
        コンストラクタ

        Args:
            openai_adapter: Azure OpenAI Adapter
            prompt_builder: プロンプトビルダー
            temperature: 温度パラメータ（0.0-2.0、デフォルト: 0.1）
            max_tokens: 最大トークン数（デフォルト: 16000）
        """
        self._openai_adapter = openai_adapter
        self._prompt_builder = prompt_builder
        self._temperature = temperature
        self._max_tokens = max_tokens

    async def extract(
        self,
        claim_text: str,
    ) -> list[dict[str, Any]]:
        """
        請求項テキストから構成要件を抽出する

        Args:
            claim_text: 請求項テキスト

        Returns:
            構成要件のリスト [{"item_number": "1", "description": "...", "reference_numbers": []}]
        """

        if not claim_text or not claim_text.strip():
            logger.warning("請求項テキストが空です")
            return []

        try:
            # プロンプトを構築する
            system_prompt = self._prompt_builder.build_system_prompt()
            user_prompt = self._prompt_builder.build_user_prompt(claim_text)

            # Azure OpenAI で構成要件を抽出する
            result = await self._openai_adapter.generate_json(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=self._temperature,
                max_tokens=self._max_tokens,
                response_model=ClaimItemsResponse,
            )

            # 検証済みのデータを取得する
            claim_items = result.get("claim_items", [])
            if not claim_items:
                logger.warning(f"構成要件が抽出できませんでした: {claim_text[:100]}...")
                return []

            logger.info(f"構成要件を抽出しました（{len(claim_items):,} 件）")
            return claim_items
        except json.JSONDecodeError as e:
            # JSON解析エラー時は元のレスポンスも出力する
            try:
                response_preview = str(result)[:200] if "result" in locals() else "N/A"
                logger.error(
                    f"JSON解析エラー: {e} (レスポンス先頭200文字: {response_preview})"
                )
            except Exception:
                logger.error(f"JSON解析エラー: {e}")
            return []
        except Exception as e:
            logger.error(f"構成要件抽出エラー: {e}")
            return []

    async def extract_batch(
        self,
        claim_texts: list[str],
    ) -> list[list[dict[str, Any]]]:
        """
        複数の請求項から構成要件を一括抽出する

        Args:
            claim_texts: 請求項テキスト

        Returns:
            各請求項の構成要件
        """

        results = []
        for idx, claim_text in enumerate(claim_texts, 1):
            logger.info(f"請求項({idx}/{len(claim_texts)}) の構成要件を抽出中...")
            claim_items = await self.extract(claim_text)
            results.append(claim_items)

        return results
