"""Chat AI Service"""

from typing import Dict, List

from app.api.application.prompt_builders.chat_ai import (
    ChatAiPromptBuilder,
    ThreadTitlePromptBuilder,
)
from app.api.infra.adapters.azure_openai_adapter import AzureOpenAIAdapter


class ChatAiService:
    """チャットAIサービス"""

    def __init__(
        self,
        openai_adapter: AzureOpenAIAdapter,
        chat_ai_prompt_builder: ChatAiPromptBuilder,
        thread_title_prompt_builder: ThreadTitlePromptBuilder,
        temperature: float = 0.7,
        max_tokens: int = 2048,
    ):
        self._openai_adapter = openai_adapter
        self._chat_ai_prompt_builder = chat_ai_prompt_builder
        self._thread_title_prompt_builder = thread_title_prompt_builder
        self._temperature = temperature
        self._max_tokens = max_tokens

    async def generate_response(self, user_message: str) -> str:
        """AI応答を生成"""
        # プロンプトを構築
        system_prompt = self._chat_ai_prompt_builder.build_system_prompt()

        # Azure OpenAI APIで応答を生成
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ]

        response = await self._openai_adapter.chat(
            messages=messages,
            temperature=self._temperature,
            max_tokens=self._max_tokens,
        )

        return response["content"]

    async def generate_title(
        self, messages: List[Dict[str, str]], agent_type: str
    ) -> str:
        """スレッドタイトルを生成"""
        # プロンプトを構築
        system_prompt = self._thread_title_prompt_builder.build_system_prompt(
            agent_type
        )
        user_prompt = self._thread_title_prompt_builder.build_user_prompt(messages)

        # Azure OpenAI APIでタイトルを生成
        chat_messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        response = await self._openai_adapter.chat(
            messages=chat_messages,
            temperature=0.7,
            max_tokens=300,  # タイトル生成用に短めに設定
        )

        # タイトルを抽出（前後の空白を削除）
        title = response["content"].strip()

        return title
