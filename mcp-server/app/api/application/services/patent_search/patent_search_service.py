"""Patent Search Service"""

from app.api.application.prompt_builders.patent_search import PatentSearchPromptBuilder
from app.api.infra.adapters.azure_openai_adapter import AzureOpenAIAdapter


class PatentSearchService:
    """特許検索式生成サービス"""

    def __init__(
        self,
        openai_adapter: AzureOpenAIAdapter,
        prompt_builder: PatentSearchPromptBuilder,
        temperature: float = 0.0,
        max_tokens: int = 2048,
    ):
        self._openai_adapter = openai_adapter
        self._prompt_builder = prompt_builder
        self._temperature = temperature
        self._max_tokens = max_tokens

    async def generate_search_query(
        self, invention_description: str, search_type: str
    ) -> str:
        """
        特許検索式を生成

        Args:
            invention_description: 発明内容の説明
            search_type: 検索タイプ（J_PLATPAT / GOOGLE_PATENTS / PATENT_SQUARE）

        Returns:
            生成された検索式

        Raises:
            ValueError: サポートされていない検索タイプの場合
        """
        # プロンプトを構築
        system_prompt = self._prompt_builder.build_system_prompt(search_type)
        user_prompt = self._prompt_builder.build_user_prompt(invention_description)

        # Azure OpenAI APIで検索式を生成
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        response = await self._openai_adapter.chat(
            messages=messages,
            temperature=self._temperature,
            max_tokens=self._max_tokens,
        )

        return response["content"].strip()
