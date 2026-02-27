# Core Directory

## 概要

このディレクトリには、AI Agent Server の基盤となる設定ファイルと Semantic Kernel の初期化処理が配置されています。

## 主要ファイル

- `config.py` - 環境変数の設定・管理
- `kernel.py` - Semantic Kernel の初期化処理

## config.py - 環境変数管理

環境変数の定義と管理を行います。

```python
import os
from dotenv import load_dotenv

load_dotenv()

# Azure OpenAI 設定
AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
AZURE_OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY")
AZURE_OPENAI_DEPLOYMENT_NAME = os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME")

# System Server 設定
SYSTEM_SERVER_URL = os.getenv("SYSTEM_SERVER_URL", "http://localhost:3755")

# MCP Server 設定
MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://localhost:8030")
```

## kernel.py - Semantic Kernel 初期化

Semantic Kernel を初期化し、Azure OpenAI サービスを接続します。

```python
from semantic_kernel import Kernel
from semantic_kernel.connectors.ai.open_ai import AzureChatCompletion
from core.config import (
    AZURE_OPENAI_ENDPOINT,
    AZURE_OPENAI_API_KEY,
    AZURE_OPENAI_DEPLOYMENT_NAME,
)

def create_kernel() -> Kernel:
    """
    Semantic Kernel インスタンスを作成

    Returns:
        初期化された Kernel インスタンス
    """
    kernel = Kernel()

    # Azure OpenAI サービス接続
    service = AzureChatCompletion(
        deployment_name=AZURE_OPENAI_DEPLOYMENT_NAME,
        endpoint=AZURE_OPENAI_ENDPOINT,
        api_key=AZURE_OPENAI_API_KEY,
    )
    kernel.add_service(service)

    return kernel
```

## 使用例

```python
from core.kernel import create_kernel

# Kernel 作成
kernel = create_kernel()

# AI Agent 実行
response = await kernel.invoke(prompt, user_message="Hello!")
```

## 設計原則

### 1. 環境変数の集中管理

環境変数は `config.py` で一元管理。

### 2. Kernel の再利用

Kernel インスタンスは各 AI Agent で再利用可能。

### 3. 依存性の明示化

環境変数の依存関係を明示的に記述し、設定漏れを防止。

## 関連ドキュメント

- [AI Agents](../ai_agents/README.md)
- [サービス層](../services/README.md)
- [環境変数設定](../README.md#環境変数の設定)
