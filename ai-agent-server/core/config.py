"""
アプリケーション設定
"""

import logging
import os
from dataclasses import dataclass
from typing import Optional

from pydantic import ConfigDict, field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """アプリケーション設定"""

    model_config = ConfigDict(
        env_file=".env",
        case_sensitive=True,
        extra="ignore",  # 定義されていない環境変数を無視
    )

    # API設定
    API_TITLE: str = "AI Agent Server"
    API_VERSION: str = "1.0.0"
    API_DESCRIPTION: str = "AI Agent Server"

    # サーバー設定
    HOST: str = "0.0.0.0"
    PORT: int = 8222
    DEBUG: bool = True

    # 環境設定
    APP_ENV: str = "development"  # "development" or "production"

    # CORS設定
    ALLOWED_ORIGINS: list[str] = ["*"]

    @field_validator("ALLOWED_ORIGINS", mode="before")
    @classmethod
    def parse_origins(cls, v):
        """カンマ区切りの文字列をリストに変換"""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v

    # System Server設定
    SYSTEM_SERVER_URL: Optional[str] = None

    # MCP Server設定
    MCP_SERVER_URL: Optional[str] = None


# 設定インスタンスを作成
settings = Settings()


# NOTE: DeepResearch機能削除により、DeepResearchConfigクラスは削除されました


@dataclass
class AgentPromptConfig:
    """エージェントプロンプト設定"""

    hearing_system_prompt: str = ""
    instruction_system_prompt: str = ""
    research_system_prompt: str = ""
    quality_system_prompt: str = ""

    @classmethod
    def load_defaults(cls) -> "AgentPromptConfig":
        """デフォルトプロンプトをロード"""
        # プロンプトファイルから読み込み（実装予定）
        return cls(
            hearing_system_prompt="あなたは調査要件をヒアリングする専門的なAIアシスタントです。",
            instruction_system_prompt="あなたは調査指示を作成する専門的なAIアシスタントです。",
            research_system_prompt="あなたは市場調査を実行する専門的なAIリサーチャーです。",
            quality_system_prompt="あなたは調査品質を評価する専門的なAI評価者です。",
        )
