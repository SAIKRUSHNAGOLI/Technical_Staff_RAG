"""Chat AI Dependency Injection"""

from fastapi import Depends

from app.api.application.presenters import PresenterProtocol
from app.api.application.prompt_builders.chat_ai import (
    ChatAiPromptBuilder,
    ThreadTitlePromptBuilder,
)
from app.api.application.services.chat_ai import ChatAiService
from app.api.application.usecases.mcp.chat_ai import (
    GenerateResponseUsecase,
    GenerateTitleUsecase,
)
from app.api.di.infra_di import provide_azure_openai_adapter
from app.api.infra.adapters import AzureOpenAIAdapter
from app.api.presentation.presenter import Presenter
from app.api.presentation.request.mcp.chat_ai import (
    GenerateRequest,
    GenerateTitleRequest,
)
from app.api.presentation.response.mcp.chat_ai import (
    GenerateResponse,
    GenerateTitleResponse,
)

__all__ = [
    "provide_generate_response_presenter",
    "provide_generate_response_usecase",
    "provide_generate_title_presenter",
    "provide_generate_title_usecase",
]


# ========================================
# Generate Response
# ========================================


def provide_generate_response_presenter() -> PresenterProtocol[
    GenerateRequest,
    GenerateResponse,
]:
    """
    プレゼンターを提供する（応答生成）

    Returns:
        プレゼンター
    """
    return Presenter[
        GenerateRequest,
        GenerateResponse,
    ].create_presenter()


def provide_chat_ai_service(
    openai_adapter: AzureOpenAIAdapter = Depends(provide_azure_openai_adapter),
) -> ChatAiService:
    """
    ChatAIサービスを提供する

    Args:
        openai_adapter: OpenAIアダプター

    Returns:
        ChatAIサービス
    """
    chat_ai_prompt_builder = ChatAiPromptBuilder()
    thread_title_prompt_builder = ThreadTitlePromptBuilder()

    return ChatAiService(
        openai_adapter=openai_adapter,
        chat_ai_prompt_builder=chat_ai_prompt_builder,
        thread_title_prompt_builder=thread_title_prompt_builder,
        temperature=0.7,
        max_tokens=2048,
    )


def provide_generate_response_usecase(
    service: ChatAiService = Depends(provide_chat_ai_service),
) -> GenerateResponseUsecase:
    """
    ユースケースを提供する（応答生成）

    Args:
        service: ChatAIサービス

    Returns:
        ユースケース
    """
    return GenerateResponseUsecase(service=service)


# ========================================
# Generate Title
# ========================================


def provide_generate_title_presenter() -> PresenterProtocol[
    GenerateTitleRequest,
    GenerateTitleResponse,
]:
    """
    プレゼンターを提供する（タイトル生成）

    Returns:
        プレゼンター
    """
    return Presenter[
        GenerateTitleRequest,
        GenerateTitleResponse,
    ].create_presenter()


def provide_generate_title_usecase(
    service: ChatAiService = Depends(provide_chat_ai_service),
) -> GenerateTitleUsecase:
    """
    ユースケースを提供する（タイトル生成）

    Args:
        service: ChatAIサービス

    Returns:
        ユースケース
    """
    return GenerateTitleUsecase(service=service)
