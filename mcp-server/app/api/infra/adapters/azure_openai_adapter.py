import base64
import json
import logging
import os
import re
from typing import Any

from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from openai import AsyncAzureOpenAI
from pydantic import BaseModel

from app.core.config import settings
from app.decorators.access_control import private
from app.enums import VisionDetail

logger = logging.getLogger(__name__)

__all__ = [
    "AzureOpenAIAdapter",
]


class AzureOpenAIAdapter:
    """
    AIアダプター（Azure OpenAI Service）

    - GPT-4oを使用した高精度な特許分析を行う
    - チャット補完、JSON形式のレスポンス、ストリーミングをサポート
    - o1系推論モデルにも対応（temperature、max_tokensの自動除外）
    """

    def __init__(
        self,
        api_key: str | None = None,
        api_version: str | None = None,
        azure_endpoint: str | None = None,
        deployment_name: str | None = None,
        embedding_deployment_name: str | None = None,
    ) -> None:
        """
        コンストラクタ

        API Key または Entra ID 認証を使用

        Args:
            api_key: Azure OpenAI APIキー（未指定時は設定値から取得、Entra ID使用時は不要）
            api_version: APIバージョン（未指定時は設定値から取得）
            azure_endpoint: Azure OpenAIエンドポイント（未指定時は設定値から取得）
            deployment_name: デプロイメント名（未指定時は設定値から取得）
            embedding_deployment_name: Embeddingデプロイメント名（未指定時は設定値から取得）
        """

        self._api_version = api_version or settings.AZURE_OPENAI_API_VERSION
        self._azure_endpoint = azure_endpoint or settings.AZURE_OPENAI_ENDPOINT
        self._deployment_name = deployment_name or settings.AZURE_OPENAI_DEPLOYMENT_NAME
        self._embedding_deployment_name = (
            embedding_deployment_name or settings.AZURE_OPENAI_EMBEDDING_DEPLOYMENT_NAME
        )

        if not self._azure_endpoint:
            raise ValueError("AZURE_OPENAI_ENDPOINT is required")

        # API Key または Entra ID Token Provider を取得
        api_key_from_settings = api_key or settings.AZURE_OPENAI_API_KEY

        if api_key_from_settings:
            # API Key 認証
            logger.info("Using API Key authentication for Azure OpenAI")
            self._client = AsyncAzureOpenAI(
                api_key=api_key_from_settings,
                api_version=self._api_version,
                azure_endpoint=self._azure_endpoint,
            )
        else:
            # Entra ID 認証
            logger.info("Using Entra ID authentication for Azure OpenAI")
            credential = self._get_azure_credential()
            token_provider = get_bearer_token_provider(
                credential, "https://cognitiveservices.azure.com/.default"
            )
            self._client = AsyncAzureOpenAI(
                azure_ad_token_provider=token_provider,
                api_version=self._api_version,
                azure_endpoint=self._azure_endpoint,
            )

    def _get_azure_credential(self):
        """
        Azure 認証情報（Credential）を取得

        優先順位:
        1. Service Principal 認証（環境変数から）
        2. DefaultAzureCredential（Managed Identity、Azure CLI など）

        Returns:
            ClientSecretCredential | DefaultAzureCredential: Azure 認証情報
        """
        from azure.identity import ClientSecretCredential

        # 1. Service Principal 認証（優先）
        tenant_id = os.getenv("AZURE_TENANT_ID")
        client_id = os.getenv("AZURE_CLIENT_ID")
        client_secret = os.getenv("AZURE_CLIENT_SECRET")

        if all([tenant_id, client_id, client_secret]):
            logger.info(
                "Using Service Principal authentication (ClientSecretCredential)"
            )
            return ClientSecretCredential(
                tenant_id=tenant_id, client_id=client_id, client_secret=client_secret
            )

        # 2. DefaultAzureCredential（環境変数、Managed Identity、Azure CLI などを自動検出）
        logger.info(
            "Using DefaultAzureCredential (環境変数、Managed Identity、Azure CLI などを自動検出)"
        )
        return DefaultAzureCredential()

    @private
    def _is_reasoning_model(self) -> bool:
        """
        推論モデル（o1系）かどうかを判定する

        Returns:
            o1系モデルの場合True
        """
        model_name = self._deployment_name.lower()
        # o1-preview, o1-mini などの推論モデルを判定
        # gpt-5-mini は通常のGPTモデルなので除外（o1系ではない）
        return any(keyword in model_name for keyword in ["o1-preview", "o1-mini", "reasoning"])

    @private
    def _requires_max_completion_tokens(self) -> bool:
        """
        max_completion_tokensを使用する必要があるモデルかどうかを判定する

        Returns:
            max_completion_tokensを使用する必要があるモデルの場合True
        """
        model_name = self._deployment_name.lower()
        # o1系推論モデルとgpt-5-miniはmax_completion_tokensを使用
        return any(
            keyword in model_name
            for keyword in ["o1-preview", "o1-mini", "reasoning", "gpt-5-mini"]
        )

    @private
    def _is_gpt5_mini(self) -> bool:
        """
        gpt-5-miniモデルかどうかを判定する

        Returns:
            gpt-5-miniモデルの場合True
        """
        model_name = self._deployment_name.lower()
        return "gpt-5-mini" in model_name

    async def chat(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.1,
        max_tokens: int | None = None,
        response_format: dict[str, str] | None = None,
        tools: list[dict[str, Any]] | None = None,
        tool_choice: str | None = None,
    ) -> dict[str, Any]:
        """
        非同期でチャット補完を実行する

        Args:
            messages: メッセージリスト
            temperature: 温度パラメータ（0.0-2.0）
            max_tokens: 最大トークン数
            response_format: レスポンス形式（例: {"type": "json_object"}）
            tools: 使用可能なツールのリスト
            tool_choice: ツール選択方法

        Returns:
            APIレスポンス
        """

        params = {
            "model": self._deployment_name,
            "messages": messages,
        }

        # o1系推論モデルとgpt-5-miniは特殊なパラメータを使用
        if self._requires_max_completion_tokens():
            # max_completion_tokens を使用（max_tokens は非サポート）
            if max_tokens is not None:
                params["max_completion_tokens"] = max_tokens
            # o1系推論モデルとgpt-5-miniの場合、temperature は完全に除外（デフォルト値も渡さない）
            # gpt-5-miniはtemperatureをサポートしていない（デフォルト値1のみ）
            if not self._is_reasoning_model() and not self._is_gpt5_mini():
                params["temperature"] = temperature
        else:
            params["temperature"] = temperature
            if max_tokens is not None:
                params["max_tokens"] = max_tokens

        if response_format is not None:
            params["response_format"] = response_format

        if tools is not None:
            params["tools"] = tools

        if tool_choice is not None:
            params["tool_choice"] = tool_choice

        response = await self._client.chat.completions.create(**params)

        return {
            "content": response.choices[0].message.content,
            "role": response.choices[0].message.role,
            "finish_reason": response.choices[0].finish_reason,
            "usage": {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens,
            },
            "tool_calls": (
                [
                    {
                        "id": tc.id,
                        "type": tc.type,
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments,
                        },
                    }
                    for tc in response.choices[0].message.tool_calls
                ]
                if response.choices[0].message.tool_calls
                else None
            ),
        }

    @private
    def _repair_incomplete_json(self, json_str: str) -> str:
        """
        不完全なJSONを修復する

        Args:
            json_str: 修復対象のJSON文字列

        Returns:
            修復されたJSON文字列
        """
        # 先頭と末尾の空白を削除
        json_str = json_str.strip()

        # 閉じ括弧のカウント
        open_braces = json_str.count("{")
        close_braces = json_str.count("}")
        open_brackets = json_str.count("[")
        close_brackets = json_str.count("]")

        # 不足している閉じ括弧を追加
        missing_braces = open_braces - close_braces
        missing_brackets = open_brackets - close_brackets

        # 文字列が途中で切れている可能性があるので、最後のカンマやクォートを調整
        if json_str.endswith(","):
            json_str = json_str[:-1]

        # 文字列が開いたまま終わっている場合は閉じる
        quote_count = json_str.count('"') - json_str.count('\\"')
        if quote_count % 2 != 0:
            json_str += '"'

        # 閉じ括弧を追加（配列より先にオブジェクトを閉じる）
        json_str += "]" * missing_brackets
        json_str += "}" * missing_braces

        return json_str

    async def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.1,
        response_model: type[BaseModel] | None = None,
        max_tokens: int | None = None,
        max_retries: int = 3,
    ) -> dict[str, Any]:
        """
        JSON形式のレスポンスを取得する（リトライ機能付き）

        Args:
            system_prompt: システムプロンプト
            user_prompt: ユーザープロンプト
            temperature: 温度パラメータ
            response_model: Pydanticモデル（検証用）
            max_tokens: 最大出力トークン数
            max_retries: 最大リトライ回数（デフォルト: 3）

        Returns:
            JSON形式のレスポンス

        Raises:
            json.JSONDecodeError: JSON解析に失敗した場合
        """

        current_max_tokens = max_tokens
        last_error = None

        for attempt in range(max_retries):
            try:
                # o1系推論モデルはresponse_formatをサポートしない可能性があるため、
                # プロンプトで明示的にJSON形式を要求する
                if self._is_reasoning_model():
                    enhanced_system_prompt = (
                        f"{system_prompt}\n\n必ずJSON形式で出力してください。"
                    )
                    result = await self.chat(
                        messages=[
                            {"role": "system", "content": enhanced_system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                        temperature=temperature,
                        max_tokens=current_max_tokens,
                    )
                else:
                    result = await self.chat(
                        messages=[
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                        temperature=temperature,
                        max_tokens=current_max_tokens,
                        response_format={"type": "json_object"},
                    )

                content = result["content"]
                finish_reason = result.get("finish_reason")

                # 制御文字をサニタイズ（JSON文字列内の不正な制御文字を削除）
                # タブ(\t)と改行(\n, \r)以外の制御文字を削除
                content = re.sub(r"[\x00-\x08\x0b-\x0c\x0e-\x1f\x7f]", "", content)

                try:
                    parsed_json = json.loads(content)

                    # Pydanticモデルで検証
                    if response_model is not None:
                        validated = response_model(**parsed_json)
                        return validated.model_dump()

                    return parsed_json

                except json.JSONDecodeError as e:
                    last_error = e

                    # finish_reasonがlengthの場合、max_tokensを超過している
                    if finish_reason == "length" and current_max_tokens is not None:
                        # max_tokensを1.5倍に増やして再試行
                        new_max_tokens = int(current_max_tokens * 1.5)
                        logger.warning(
                            f"JSON解析エラー（試行 {attempt + 1}/{max_retries}）: "
                            f"max_tokens超過の可能性。{current_max_tokens} -> {new_max_tokens}に増加して再試行"
                        )
                        current_max_tokens = new_max_tokens
                        continue

                    # JSON修復を試行
                    logger.warning(
                        f"JSON解析エラー（試行 {attempt + 1}/{max_retries}）: {e}。修復を試行します"
                    )

                    try:
                        repaired_content = self._repair_incomplete_json(content)
                        parsed_json = json.loads(repaired_content)

                        logger.info("JSON修復に成功しました")

                        # Pydanticモデルで検証
                        if response_model is not None:
                            validated = response_model(**parsed_json)
                            return validated.model_dump()

                        return parsed_json

                    except json.JSONDecodeError as repair_error:
                        logger.warning(f"JSON修復に失敗: {repair_error}")

                        # ログに詳細情報を出力（デバッグ用）
                        logger.error(
                            f"JSON解析エラー詳細: {e}\n"
                            f"finish_reason: {finish_reason}\n"
                            f"レスポンス全文（先頭1000文字）: {content[:1000]}\n"
                            f"レスポンス全文（末尾500文字）: {content[-500:]}"
                        )

                        # 最後の試行でなければ再試行
                        if attempt < max_retries - 1:
                            logger.info(f"リトライします（{attempt + 2}/{max_retries}）")
                            continue

            except Exception as e:
                # デバッグ情報を含めたエラーログ
                result_type = type(result).__name__ if "result" in locals() else "N/A"
                result_preview = str(result)[:500] if "result" in locals() else "N/A"
                logger.error(
                    f"generate_json実行エラー（試行 {attempt + 1}/{max_retries}）: {e}\n"
                    f"エラータイプ: {type(e).__name__}\n"
                    f"result型: {result_type}\n"
                    f"result値（先頭500文字）: {result_preview}"
                )
                last_error = e

                # 最後の試行でなければ再試行
                if attempt < max_retries - 1:
                    logger.info(f"リトライします（{attempt + 2}/{max_retries}）")
                    continue

        # 全ての試行が失敗した場合
        logger.error(f"全ての試行が失敗しました（{max_retries}回試行）")
        raise last_error if last_error else Exception("Unknown error in generate_json")

    async def stream(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.1,
    ):
        """
        ストリーミングでチャット補完を実行する

        Args:
            messages: メッセージリスト
            temperature: 温度パラメータ

        Yields:
            チャンクごとのレスポンス
        """

        params = {
            "model": self._deployment_name,
            "messages": messages,
            "stream": True,
        }

        # o1系推論モデルとgpt-5-miniはtemperatureをサポートしない
        if not self._is_reasoning_model() and not self._is_gpt5_mini():
            params["temperature"] = temperature

        stream = await self._client.chat.completions.create(**params)

        async for chunk in stream:
            if chunk.choices and len(chunk.choices) > 0:
                if chunk.choices[0].delta.content is not None:
                    yield chunk

    async def analyze_image(
        self,
        system_prompt: str,
        user_prompt: str,
        image_data: bytes,
        temperature: float = 0.1,
        max_tokens: int | None = None,
        detail: VisionDetail = VisionDetail.HIGH,
    ) -> dict[str, Any]:
        """
        画像を分析する（Vision API）

        Args:
            system_prompt: システムプロンプト
            user_prompt: ユーザープロンプト
            image_data: 画像のバイナリデータ（JPEG、PNG形式）
            temperature: 温度パラメータ（0.0-2.0）
            max_tokens: 最大トークン数
            detail: 画像の詳細度（VisionDetail.LOW/HIGH/AUTO）
                - LOW: 低解像度（512x512）、低コスト（85トークン）
                - HIGH: 高解像度（最大2048x2048）、高コスト（解像度により可変）
                - AUTO: 自動選択

        Returns:
            APIレスポンス
        """

        # 画像をbase64エンコード
        base64_image = base64.b64encode(image_data).decode("utf-8")

        # メッセージを構築（Vision API用）
        messages = [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": user_prompt},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{base64_image}",
                            "detail": detail.value,  # Enum値を文字列に変換
                        },
                    },
                ],
            },
        ]

        params = {
            "model": self._deployment_name,
            "messages": messages,
        }

        # o1系推論モデルとgpt-5-miniは特殊なパラメータを使用
        if self._requires_max_completion_tokens():
            # max_completion_tokens を使用（max_tokens は非サポート）
            if max_tokens is not None:
                params["max_completion_tokens"] = max_tokens
            # o1系推論モデルとgpt-5-miniの場合、temperature は完全に除外（デフォルト値も渡さない）
            # gpt-5-miniはtemperatureをサポートしていない（デフォルト値1のみ）
            if not self._is_reasoning_model() and not self._is_gpt5_mini():
                params["temperature"] = temperature
        else:
            params["temperature"] = temperature
            if max_tokens is not None:
                params["max_tokens"] = max_tokens

        response = await self._client.chat.completions.create(**params)

        return {
            "content": response.choices[0].message.content,
            "role": response.choices[0].message.role,
            "finish_reason": response.choices[0].finish_reason,
            "usage": {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens,
            },
        }

    async def analyze_image_as_json(
        self,
        system_prompt: str,
        user_prompt: str,
        image_data: bytes,
        temperature: float = 0.1,
        max_tokens: int | None = None,
        detail: VisionDetail = VisionDetail.HIGH,
        response_model: type[BaseModel] | None = None,
    ) -> dict[str, Any]:
        """
        画像を分析してJSON形式で結果を取得する（Vision API）

        Args:
            system_prompt: システムプロンプト
            user_prompt: ユーザープロンプト
            image_data: 画像のバイナリデータ
            temperature: 温度パラメータ
            max_tokens: 最大トークン数
            detail: 画像の詳細度（VisionDetail.LOW/HIGH/AUTO）
            response_model: Pydanticモデル（検証用）

        Returns:
            JSON形式のレスポンス
        """

        # JSON形式での出力を指示するプロンプトを追加
        enhanced_system_prompt = f"{system_prompt}\n\n必ずJSON形式で出力してください。"

        result = await self.analyze_image(
            system_prompt=enhanced_system_prompt,
            user_prompt=user_prompt,
            image_data=image_data,
            temperature=temperature,
            max_tokens=max_tokens,
            detail=detail,
        )

        content = result["content"]

        # JSONとして解析
        try:
            parsed_json = json.loads(content)
        except json.JSONDecodeError:
            # JSONとして解析できない場合、```json ... ```で囲まれている可能性があるので抽出を試みる
            json_match = re.search(r"```json\s*\n(.*?)\n```", content, re.DOTALL)
            if json_match:
                parsed_json = json.loads(json_match.group(1))
            else:
                raise ValueError(
                    f"Failed to parse JSON from Vision API response: {content}"
                ) from None

        # Pydanticモデルで検証
        if response_model is not None:
            validated = response_model(**parsed_json)
            return validated.model_dump()

        return parsed_json

    async def create_embedding(
        self,
        text: str | list[str],
    ) -> list[float] | list[list[float]]:
        """
        テキストからEmbeddingベクトルを生成する

        Args:
            text: Embedding化するテキスト（単一または複数）

        Returns:
            Embeddingベクトル（単一テキストの場合はlist[float]、複数の場合はlist[list[float]]）
        """

        # テキストが単一かリストかを判定
        is_single = isinstance(text, str)
        input_text = [text] if is_single else text

        response = await self._client.embeddings.create(
            model=self._embedding_deployment_name,
            input=input_text,
        )

        # Embeddingベクトルを抽出
        embeddings = [item.embedding for item in response.data]

        # 単一テキストの場合は1次元リストを返す
        return embeddings[0] if is_single else embeddings
