# Azure OpenAI 認証方式の実装詳細調査レポート

## 概要

Azure OpenAI を使用しているすべてのファイルを調査し、現在の認証方式の実装詳細を収集しました。

---

## 1. AI Agent Server - Azure OpenAI 認証の現状

### 1.1 Chat AI Service (`services/chat_ai.py`)

**ファイルパス**: `/ai-agent-server/services/chat_ai.py`

#### 現在の認証方式

- **API Key 方式**: 環境変数 `AZURE_OPENAI_API_KEY` を直接使用
- **クライアント初期化**: Semantic Kernel + `AzureChatCompletion`

#### コード実装

```python
# 行 40-42: 環境変数から認証情報を取得
AZURE_OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY")
AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
AZURE_OPENAI_MODEL_DEPLOYMENT_NAME = os.getenv("AZURE_OPENAI_MODEL_DEPLOYMENT_NAME")

# 行 83-87: AzureChatCompletion の初期化（API Key 方式）
self.chat_completion = AzureChatCompletion(
    deployment_name=AZURE_OPENAI_MODEL_DEPLOYMENT_NAME,
    api_key=AZURE_OPENAI_API_KEY,  # ← 直接 API Key を指定
    endpoint=AZURE_OPENAI_ENDPOINT,
)
```

#### 関数

- `_ensure_azure_env()` (行 50-65): 環境変数の存在確認
- `_setup_kernel()` (行 68-93): Kernel と Chat Completion の初期化
- `generate_ai_response()` (行 96-143): AI 応答生成
- `generate_thread_title()` (行 146-235): スレッドタイトル自動生成

#### 変更が必要な理由

- **セキュリティ**: API Key を環境変数に保存するため、セキュリティリスクがある
- **Entra ID 統合**: Azure AD 認証による安全な認証方式に対応していない

---

### 1.2 Basic Agent (`ai_agents/basic_agent.py`)

**ファイルパス**: `/ai-agent-server/ai_agents/basic_agent.py`

#### 現在の認証方式

- **API Key 方式**: Semantic Kernel + `AzureChatCompletion`

#### コード実装

```python
# 行 43-45: 環境変数から認証情報を取得
api_key = os.getenv("AZURE_OPENAI_API_KEY")
endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
deployment_name = os.getenv("AZURE_OPENAI_MODEL_DEPLOYMENT_NAME")

# 行 70-74: AzureChatCompletion の初期化（API Key 方式）
self.chat_completion = AzureChatCompletion(
    deployment_name=deployment_name,
    api_key=api_key,  # ← 直接 API Key を指定
    endpoint=endpoint,
)
```

#### メソッド

- `initialize()` (行 30-94): エージェント初期化
- `chat()` (行 96-143): チャット処理

---

### 1.3 Patent Search Service (`services/patent_search.py`)

**ファイルパス**: `/ai-agent-server/services/patent_search.py`

#### 現在の認証方式

- **API Key 方式**: Semantic Kernel + `AzureChatCompletion`

#### コード実装

```python
# 行 31-33: 環境変数から認証情報を取得
AZURE_OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY")
AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
AZURE_OPENAI_MODEL_DEPLOYMENT_NAME = os.getenv("AZURE_OPENAI_MODEL_DEPLOYMENT_NAME")

# 行 74-78: AzureChatCompletion の初期化（API Key 方式）
_chat_completion = AzureChatCompletion(
    deployment_name=AZURE_OPENAI_MODEL_DEPLOYMENT_NAME,
    api_key=AZURE_OPENAI_API_KEY,  # ← 直接 API Key を指定
    endpoint=AZURE_OPENAI_ENDPOINT,
)
```

#### 関数

- `_ensure_azure_env()` (行 41-56): 環境変数の存在確認
- `_setup_kernel()` (行 59-84): Kernel と Chat Completion の初期化
- `generate_search_query()` (行 87-132): 特許検索式生成

---

### 1.4 Patent Word Search Service (`services/patent_word_search_service.py`)

**ファイルパス**: `/ai-agent-server/services/patent_word_search_service.py`

#### 現在の認証方式

- **API Key 方式**: Semantic Kernel + `AzureChatCompletion`

#### コード実装

```python
# 行 49-51: 環境変数から認証情報を取得
AZURE_OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY")
AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
AZURE_OPENAI_MODEL_DEPLOYMENT_NAME = os.getenv("AZURE_OPENAI_MODEL_DEPLOYMENT_NAME")

# 行 100-104: AzureChatCompletion の初期化（API Key 方式）
_chat_completion = AzureChatCompletion(
    deployment_name=AZURE_OPENAI_MODEL_DEPLOYMENT_NAME,
    api_key=AZURE_OPENAI_API_KEY,  # ← 直接 API Key を指定
    endpoint=AZURE_OPENAI_ENDPOINT,
)
```

## 2. MCP Server - Azure OpenAI 認証の現状

### 2.1 Azure OpenAI Adapter (`app/api/infra/adapters/azure_openai_adapter.py`)

**ファイルパス**: `/mcp-server/app/api/infra/adapters/azure_openai_adapter.py`

#### 現在の認証方式

- **API Key 方式**: `AsyncAzureOpenAI` クライアント

#### コード実装

```python
# 行 46-62: Azure OpenAI クライアントの初期化（API Key 方式）
self._api_key = api_key or settings.AZURE_OPENAI_API_KEY
self._api_version = api_version or settings.AZURE_OPENAI_API_VERSION
self._azure_endpoint = azure_endpoint or settings.AZURE_OPENAI_ENDPOINT
self._deployment_name = deployment_name or settings.AZURE_OPENAI_DEPLOYMENT_NAME

if not self._api_key:
    raise ValueError("AZURE_OPENAI_API_KEY is required")

if not self._azure_endpoint:
    raise ValueError("AZURE_OPENAI_ENDPOINT is required")

self._client = AsyncAzureOpenAI(
    api_key=self._api_key,  # ← 直接 API Key を指定
    api_version=self._api_version,
    azure_endpoint=self._azure_endpoint,
)
```

#### メソッド

- `__init__()` (行 27-63): 初期化（API Key 方式）
- `_is_reasoning_model()` (行 65-75): 推論モデル判定
- `chat()` (行 77-150): チャット実行

#### 変更が必要な理由

- **セキュリティ**: API Key を直接指定するため、セキュリティリスクがある
- **Entra ID 統合**: Azure AD 認証に対応していない

---

## 3. 設定ファイルの現状

### 3.1 AI Agent Server 設定 (`core/config.py`)

**ファイルパス**: `/ai-agent-server/core/config.py`

#### 環境変数定義

```python
# 行 54-58: Azure OpenAI 関連
OPENAI_API_KEY: Optional[str] = None
AZURE_OPENAI_ENDPOINT: Optional[str] = None
AZURE_OPENAI_API_KEY: Optional[str] = None
AZURE_OPENAI_DEPLOYMENT_NAME: Optional[str] = None
AZURE_OPENAI_MODEL_DEPLOYMENT_NAME: Optional[str] = None

# 行 65-68: Azure 認証（Service Principal）
AZURE_TENANT_ID: Optional[str] = None
AZURE_CLIENT_ID: Optional[str] = None
AZURE_CLIENT_SECRET: Optional[str] = None
```

#### DeepResearchConfig クラス

```python
# 行 107-120: Deep Research 設定に Entra ID 対応
azure_openai_endpoint: Optional[str] = None
azure_openai_api_key: Optional[str] = None  # ← API Key（必須）
azure_openai_deployment_name: Optional[str] = None

# 認証設定（Service Principal 用）
azure_tenant_id: Optional[str] = None
azure_client_id: Optional[str] = None
azure_client_secret: Optional[str] = None
```

#### 現状分析

- **API Key**: 必須（ChatCompletion 用）
- **Entra ID**: Service Principal のサポート済み（Azure AI Agent Service 用）
- **DefaultAzureCredential**: サポート済み（フォールバック用）

---

### 3.2 MCP Server 設定 (`app/core/config.py`)

**ファイルパス**: `/mcp-server/app/core/config.py`

#### 環境変数定義

```python
# 行 67-72: Azure OpenAI 関連
AZURE_OPENAI_API_KEY: str | None = None  # ← API Key（必須）
AZURE_OPENAI_ENDPOINT: str | None = None
AZURE_OPENAI_API_VERSION: str = "2024-10-21"
AZURE_OPENAI_DEPLOYMENT_NAME: str = "gpt-4o-mini"
AZURE_OPENAI_EMBEDDING_DEPLOYMENT_NAME: str = "text-embedding-ada-002"
```

#### 現状分析

- **API Key のみ対応**: Entra ID 認証には対応していない
- **変更が必要**: Entra ID 認証のサポートを追加する必要がある

---

## 4. 既存の Entra ID 実装例

### 4.1 Azure DB Connection Scripts

**ファイルパス**: `/ai-agent-server/scripts/azure_db_connect.py`

#### Entra ID 認証の実装例

```python
from azure.identity import ClientSecretCredential, DefaultAzureCredential

def _get_credential():
    """認証情報を取得"""
    # Service Principalによる認証（優先）
    if all([AZURE_TENANT_ID, AZURE_CLIENT_ID, AZURE_CLIENT_SECRET]):
        print("認証方式: Service Principal (ClientSecretCredential)")
        return ClientSecretCredential(
            tenant_id=AZURE_TENANT_ID,
            client_id=AZURE_CLIENT_ID,
            client_secret=AZURE_CLIENT_SECRET,
        )

    # DefaultAzureCredential（環境変数やManagedIdentityを自動検出）
    print("認証方式: DefaultAzureCredential")
    return DefaultAzureCredential()
```

#### 参考実装パターン

- Service Principal 優先
- 環境変数で設定
- フォールバック機構あり
- Managed Identity 対応

---

## 5. Semantic Kernel での Entra ID 対応の可能性

### 5.1 AzureChatCompletion の認証方式

**Semantic Kernel のサポート**:

- `api_key` パラメータ: API Key 方式
- `credential` パラメータ: Entra ID 認証対応（DefaultAzureCredential など）

**実装可能な認証方式**:

```python
from azure.identity import DefaultAzureCredential

# パターン 1: API Key（現在の実装）
chat_completion = AzureChatCompletion(
    deployment_name="deployment",
    api_key="key",
    endpoint="endpoint",
)

# パターン 2: Entra ID（推奨）
credential = DefaultAzureCredential()
chat_completion = AzureChatCompletion(
    deployment_name="deployment",
    credential=credential,  # ← Entra ID 認証
    endpoint="endpoint",
)
```

---

## 6. 変更が必要なファイル一覧

### 優先度: **高** - Semantic Kernel + Entra ID

| ファイル                                           | 現在の方式 | 変更内容                | 理由             |
| -------------------------------------------------- | ---------- | ----------------------- | ---------------- |
| `services/chat_ai.py`                              | API Key    | Entra ID 対応を追加     | セキュリティ向上 |
| `ai_agents/basic_agent.py`                         | API Key    | Entra ID 対応を追加     | セキュリティ向上 |
| `services/patent_search.py`                        | API Key    | Entra ID 対応を追加     | セキュリティ向上 |
| `services/patent_word_search_service.py`           | API Key    | Entra ID 対応を追加     | セキュリティ向上 |
| `ai_agents/deep_research/azure/chat_completion.py` | API Key    | Entra ID 対応を追加     | セキュリティ向上 |
| `core/config.py`                                   | 設定のみ   | Entra ID 用環境変数追加 | 設定の整備       |

### 優先度: **中** - OpenAI SDK + Entra ID

| ファイル                                                    | 現在の方式 | 変更内容                | 理由             |
| ----------------------------------------------------------- | ---------- | ----------------------- | ---------------- |
| `mcp-server/app/api/infra/adapters/azure_openai_adapter.py` | API Key    | Entra ID 対応を追加     | セキュリティ向上 |
| `mcp-server/app/core/config.py`                             | 設定のみ   | Entra ID 用環境変数追加 | 設定の整備       |

### 優先度: **低** - 既に対応

| ファイル                                              | 現在の方式        | ステータス |
| ----------------------------------------------------- | ----------------- | ---------- |
| `ai_agents/deep_research/azure/ai_agent_service.py`   | Entra ID 対応済み | 変更不要   |
| `ai_agents/deep_research/azure/ai_projects_client.py` | Entra ID 対応済み | 変更不要   |
| `ai_agents/deep_research/agents/research.py`          | 混在型            | 検証のみ   |

---

## 7. 提案する変更内容のサマリー

### 統一された認証パターン

```python
# パターン: Entra ID + API Key フォールバック

from azure.identity import ClientSecretCredential, DefaultAzureCredential

def _get_credential(config):
    """認証情報を取得（Entra ID + API Key フォールバック）"""

    # 1. Service Principal による認証（優先）
    if all([config.azure_tenant_id, config.azure_client_id, config.azure_client_secret]):
        logger.info("Using Service Principal authentication")
        return ClientSecretCredential(
            tenant_id=config.azure_tenant_id,
            client_id=config.azure_client_id,
            client_secret=config.azure_client_secret,
        )

    # 2. DefaultAzureCredential（Managed Identity、Azure CLI など）
    if config.use_default_credential:
        logger.info("Using DefaultAzureCredential")
        return DefaultAzureCredential()

    # 3. API Key フォールバック（従来方式）
    if config.azure_openai_api_key:
        logger.warning("Using API Key authentication (deprecated for production)")
        return None  # None を返すと SDK が API Key を使用

    raise RuntimeError("No authentication method configured")
```

---

## 8. 環境変数の統一案

```bash
# Azure OpenAI ChatCompletion（全サービス共通）
AZURE_OPENAI_ENDPOINT=https://xxx.openai.azure.com/
AZURE_OPENAI_API_KEY=sk-xxx  # API Key（オプション、フォールバック用）
AZURE_OPENAI_MODEL_DEPLOYMENT_NAME=gpt-4o
AZURE_OPENAI_API_VERSION=2024-10-21

# Entra ID 認証（全サービス共通）
AZURE_TENANT_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
AZURE_CLIENT_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
AZURE_CLIENT_SECRET=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxx

# MCP Server（オプション）
AZURE_OPENAI_EMBEDDING_DEPLOYMENT_NAME=text-embedding-ada-002

# 認証方式の選択
USE_ENTRA_ID_AUTHENTICATION=true  # Entra ID を使用
USE_DEFAULT_AZURE_CREDENTIAL=true  # Managed Identity を使用
```

---

## 9. まとめ

### 現状

1. **API Agent Server**: API Key 方式が主流（ChatCompletion）

   - 例外: Azure AI Agent Service は既に Entra ID 対応

2. **MCP Server**: API Key 方式のみ対応

3. **設定**: Service Principal 環境変数は存在するが、ChatCompletion では使用されていない

### 推奨される変更方針

1. **段階的な移行**: API Key → Entra ID + API Key フォールバック
2. **統一された認証パターン**: 全サービスで `_get_credential()` パターンを採用
3. **セキュリティ**: API Key を不要にする（本番環境では Managed Identity 使用）
4. **後方互換性**: API Key も引き続きサポート（レガシーシステム対応）

---

## 付録: ファイル別の詳細分析

### A. API Key 直接指定ファイル

各ファイルで API Key を直接指定している箇所:

1. `services/chat_ai.py` - 行 83-87
2. `ai_agents/basic_agent.py` - 行 70-74
3. `services/patent_search.py` - 行 74-78
4. `services/patent_word_search_service.py` - 行 100-104
5. `ai_agents/deep_research/azure/chat_completion.py` - 行 50-54
6. `mcp-server/app/api/infra/adapters/azure_openai_adapter.py` - 行 59-62

### B. 既に Entra ID に対応しているファイル

1. `ai_agents/deep_research/azure/ai_agent_service.py`

   - `ClientSecretCredential` と `DefaultAzureCredential` をサポート
   - `_get_credential()` メソッドで段階的な認証方式選択を実装

2. `ai_agents/deep_research/azure/ai_projects_client.py`
   - `AIProjectClient` に `credential` パラメータを渡している
