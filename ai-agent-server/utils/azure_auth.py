"""
Azure 認証ユーティリティ

Azure OpenAI の認証方式を統一的に管理するモジュール
API Key 認証と Entra ID 認証の両方をサポート
"""

import logging
import os
from typing import Callable, Union

from azure.identity import ClientSecretCredential, DefaultAzureCredential

logger = logging.getLogger(__name__)


def get_azure_openai_auth() -> Union[str, Callable]:
    """
    Azure OpenAI 認証情報を取得

    優先順位:
    1. AZURE_OPENAI_API_KEY が設定されている場合 → API Key 認証
    2. それ以外 → Entra ID トークンプロバイダ（DefaultAzureCredential）

    Returns:
        Union[str, Callable]: API Key（文字列）または Token Provider（Callable）

    Raises:
        ImportError: azure-identity パッケージがインストールされていない場合
        RuntimeError: Entra ID 認証の初期化に失敗した場合
    """
    # 1. API Key 認証（優先）
    api_key = os.getenv("AZURE_OPENAI_API_KEY")
    if api_key:
        logger.info("Using API Key authentication for Azure OpenAI")
        return api_key

    # 2. Entra ID 認証（Token Provider）
    try:
        from azure.identity import get_bearer_token_provider

        logger.info("Using Entra ID authentication for Azure OpenAI")

        # 認証情報を取得
        credential = _get_azure_credential()

        # Token Provider を作成
        token_provider = get_bearer_token_provider(
            credential, "https://cognitiveservices.azure.com/.default"
        )

        return token_provider

    except ImportError as e:
        error_msg = (
            "azure-identity パッケージがインストールされていません。\n"
            "インストールするには: uv add azure-identity"
        )
        logger.error(error_msg)
        raise ImportError(error_msg) from e

    except Exception as e:
        error_msg = f"Entra ID 認証の初期化に失敗しました: {str(e)}"
        logger.error(error_msg)
        raise RuntimeError(error_msg) from e


def _get_azure_credential():
    """
    Azure 認証情報（Credential）を取得

    優先順位:
    1. Service Principal 認証（環境変数から）
    2. DefaultAzureCredential（Managed Identity、Azure CLI など）

    Returns:
        ClientSecretCredential | DefaultAzureCredential: Azure 認証情報
    """
    # 1. Service Principal 認証（優先）
    tenant_id = os.getenv("AZURE_TENANT_ID")
    client_id = os.getenv("AZURE_CLIENT_ID")
    client_secret = os.getenv("AZURE_CLIENT_SECRET")

    if all([tenant_id, client_id, client_secret]):
        logger.info("Using Service Principal authentication (ClientSecretCredential)")
        return ClientSecretCredential(
            tenant_id=tenant_id, client_id=client_id, client_secret=client_secret
        )

    # 2. DefaultAzureCredential（環境変数、Managed Identity、Azure CLI などを自動検出）
    logger.info(
        "Using DefaultAzureCredential (環境変数、Managed Identity、Azure CLI などを自動検出)"
    )
    return DefaultAzureCredential()


def is_entra_id_auth_enabled() -> bool:
    """
    Entra ID 認証が有効かどうかを判定

    Returns:
        bool: API Key が設定されていない場合 True（Entra ID 認証を使用）
    """
    return not bool(os.getenv("AZURE_OPENAI_API_KEY"))


def validate_azure_openai_env() -> None:
    """
    Azure OpenAI 環境変数を検証

    API Key と Entra ID のいずれかの認証情報が設定されているかを確認

    Raises:
        RuntimeError: 認証情報が不足している場合
    """
    # エンドポイントとデプロイメント名は必須
    missing = []
    if not os.getenv("AZURE_OPENAI_ENDPOINT"):
        missing.append("AZURE_OPENAI_ENDPOINT")
    if not os.getenv("AZURE_OPENAI_MODEL_DEPLOYMENT_NAME"):
        missing.append("AZURE_OPENAI_MODEL_DEPLOYMENT_NAME")

    if missing:
        raise RuntimeError("環境変数が不足しています: " + ", ".join(missing))

    # 認証情報の確認
    has_api_key = bool(os.getenv("AZURE_OPENAI_API_KEY"))
    has_entra_id_env = all(
        [
            os.getenv("AZURE_TENANT_ID"),
            os.getenv("AZURE_CLIENT_ID"),
            os.getenv("AZURE_CLIENT_SECRET"),
        ]
    )

    if not has_api_key and not has_entra_id_env:
        logger.warning(
            "API Key も Entra ID の環境変数（AZURE_TENANT_ID, AZURE_CLIENT_ID, AZURE_CLIENT_SECRET）も設定されていません。\n"
            "DefaultAzureCredential が Managed Identity または Azure CLI からの認証を試みます。\n"
            "ローカル開発環境では 'az login' を実行してください。"
        )
