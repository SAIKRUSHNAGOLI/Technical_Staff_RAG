"""
チャットAI関連ツール用MCPルーター

- generate: チャットAI応答生成
- generate-title: スレッドタイトル生成
"""

from fastapi import APIRouter, Depends, status

from app.api.application.presenters import PresenterProtocol
from app.api.application.usecases.mcp.chat_ai import (
    GenerateResponseUsecase,
    GenerateTitleUsecase,
)
from app.api.di.mcp.chat_ai import (
    provide_generate_response_presenter,
    provide_generate_response_usecase,
    provide_generate_title_presenter,
    provide_generate_title_usecase,
)
from app.api.presentation.request.mcp.chat_ai import (
    GenerateRequest,
    GenerateTitleRequest,
)
from app.api.presentation.response.mcp.chat_ai import (
    GenerateResponse,
    GenerateTitleResponse,
)

router = APIRouter()


@router.post(
    "/generate",
    operation_id="chat_ai_generate",
    description="ユーザーメッセージに対してAI応答を生成します。",
    summary="チャットAI応答生成ツール",
    response_model=GenerateResponse,
    status_code=status.HTTP_200_OK,
)
async def generate(
    request: GenerateRequest,
    presenter: PresenterProtocol[
        GenerateRequest,
        GenerateResponse,
    ] = Depends(provide_generate_response_presenter),
    usecase: GenerateResponseUsecase = Depends(provide_generate_response_usecase),
) -> GenerateResponse:
    """
    チャットAI応答生成（MCPツール）

    ユーザーメッセージに対してAI応答を生成します。

    Args:
        request: リクエストデータ（ユーザーメッセージ）
        presenter: プレゼンター
        usecase: ユースケース

    Returns:
        AI応答テキスト

    Note:
        このエンドポイントは /mcp 経由でMCPツールとして利用可能です
        Azure OpenAI APIを使用してAI応答を生成します
    """

    presenter.request = request
    await usecase.execute(presenter)
    return presenter.response


@router.post(
    "/generate-title",
    operation_id="chat_ai_generate_title",
    description="会話履歴からスレッドタイトルを生成します。AI Agent タイプに応じた最適なタイトルを生成します。",
    summary="スレッドタイトル生成ツール",
    response_model=GenerateTitleResponse,
    status_code=status.HTTP_200_OK,
)
async def generate_title(
    request: GenerateTitleRequest,
    presenter: PresenterProtocol[
        GenerateTitleRequest,
        GenerateTitleResponse,
    ] = Depends(provide_generate_title_presenter),
    usecase: GenerateTitleUsecase = Depends(provide_generate_title_usecase),
) -> GenerateTitleResponse:
    """
    スレッドタイトル生成（MCPツール）

    会話履歴からスレッドタイトルを生成します。
    AI Agent タイプに応じた最適なタイトル生成プロンプトを使用します。

    Args:
        request: リクエストデータ（会話履歴、AI Agent タイプ）
        presenter: プレゼンター
        usecase: ユースケース

    Returns:
        生成されたタイトル（30文字以内）

        Note:
        このエンドポイントは /mcp 経由でMCPツールとして利用可能です
        対応AI Agent タイプ: CHAT_AI, PATENT_SEARCH, PATENT_WORD_SEARCH,
        PATENT_STRUCTURE_TABLE, PATENT_CLEARANCE, PATENT_WHITESPACE, PATENT_WHITESPACE_V2
    """

    presenter.request = request
    await usecase.execute(presenter)
    return presenter.response
