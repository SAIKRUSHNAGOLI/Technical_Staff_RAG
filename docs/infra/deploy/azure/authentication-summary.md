# Azure OpenAI 認証方式 - 実装サマリー

## 調査日: 2025-11-25
## ステータス: 完了

---

## 1. 調査対象のファイル一覧

### AI Agent Server（11ファイル）
1. ✅ `services/chat_ai.py` - Chat AI 応答生成 
2. ✅ `ai_agents/basic_agent.py` - Basic Agent 実装
3. ✅ `services/patent_search.py` - 特許検索式生成
4. ✅ `services/patent_word_search_service.py` - 特許ワード検索
5. ✅ `services/patent_clearance_service.py` - 特許クリアランス
6. ✅ `ai_agents/deep_research/azure/chat_completion.py` - Deep Research Chat
7. ✅ `ai_agents/deep_research/azure/ai_agent_service.py` - Azure AI Agent Service
8. ✅ `ai_agents/deep_research/azure/ai_projects_client.py` - AI Projects Client
9. ✅ `ai_agents/deep_research/agents/research.py` - Research Agent
10. ✅ `core/config.py` - 設定管理
11. ✅ `plugins/document_analyzer_plugin.py` - Document Analyzer Plugin

### MCP Server（2ファイル）
1. ✅ `app/api/infra/adapters/azure_openai_adapter.py` - Azure OpenAI Adapter
2. ✅ `app/core/config.py` - MCP Server 設定

### その他（参考資料）
1. ✅ `scripts/azure_db_connect.py` - Entra ID 実装例
2. ✅ `scripts/azure_db_import_data.py` - Entra ID 実装例

---

## 2. 現在の認証方式の分類

### Type A: API Key 直接指定（セキュリティリスク）
**該当ファイル: 6個**

| # | ファイル | 位置 | 認証方式 |
|---|---------|------|--------|
| 1 | `services/chat_ai.py` | 行 83-87 | `AzureChatCompletion(api_key=...)` |
| 2 | `ai_agents/basic_agent.py` | 行 70-74 | `AzureChatCompletion(api_key=...)` |
| 3 | `services/patent_search.py` | 行 74-78 | `AzureChatCompletion(api_key=...)` |
| 4 | `services/patent_word_search_service.py` | 行 100-104 | `AzureChatCompletion(api_key=...)` |
| 5 | `ai_agents/deep_research/azure/chat_completion.py` | 行 50-54 | `AzureChatCompletion(api_key=...)` |
| 6 | `mcp-server/app/api/infra/adapters/azure_openai_adapter.py` | 行 59-62 | `AsyncAzureOpenAI(api_key=...)` |

**問題点:**
- 環境変数に API Key が直接保存される
- API Key のローテーション時に複数ファイルの変更が必要
- CI/CD パイプラインで API Key が露出するリスク
- 本番環境での Key 管理が困難

---

### Type B: Entra ID 認証（部分実装）
**該当ファイル: 2個**

| # | ファイル | 認証方式 | 機能 |
|---|---------|--------|------|
| 1 | `ai_agents/deep_research/azure/ai_agent_service.py` | `ClientSecretCredential` + `DefaultAzureCredential` | Azure AI Agent Service 用 |
| 2 | `ai_agents/deep_research/azure/ai_projects_client.py` | `credential` パラメータ | AI Projects API 用 |

**特徴:**
- Service Principal（ClientSecretCredential）をサポート
- 自動フォールバック機構（DefaultAzureCredential）
- Azure Managed Identity 対応可能
- API Key に依存しない設計

---

### Type C: 混在型（API Key + Entra ID）
**該当ファイル: 1個**

| # | ファイル | 詳細 |
|---|---------|-----|
| 1 | `ai_agents/deep_research/agents/research.py` | API Key（ChatCompletion）と Entra ID（Azure Agent Service）の混在 |

---

## 3. 認証方式の詳細比較

### API Key 方式の特徴
```
メリット:
- 設定がシンプル
- API Key さえあれば動作する
- 従来のシステムとの互換性がある

デメリット:
- セキュリティリスク（Key 露出）
- Key ローテーションが複雑
- Key 管理にコストがかかる
- 監査トレイルが不明確
```

### Entra ID 方式の特徴
```
メリット:
- セキュリティが高い（Key 不要）
- Azure AD の中央管理
- Managed Identity により Key ローテーション不要
- 監査ログが自動記録される
- CI/CD パイプラインが簡潔

デメリット:
- 初期設定が複雑
- Azure AD テナントが必須
- Service Principal の管理が必要（場合による）
```

---

## 4. 優先度別の変更計画

### 優先度 1: 高リスク（API Agent Server - ChatCompletion）
```
対象: 5ファイル
影響度: 高（直接の API Key 使用）
セキュリティ: 要対応
```

1. `services/chat_ai.py`
   - 現状: `api_key=AZURE_OPENAI_API_KEY`
   - 変更: Entra ID + API Key フォールバック

2. `ai_agents/basic_agent.py`
   - 現状: `api_key=api_key`
   - 変更: Entra ID + API Key フォールバック

3. `services/patent_search.py`
   - 現状: `api_key=AZURE_OPENAI_API_KEY`
   - 変更: Entra ID + API Key フォールバック

4. `services/patent_word_search_service.py`
   - 現状: `api_key=AZURE_OPENAI_API_KEY`
   - 変更: Entra ID + API Key フォールバック

5. `ai_agents/deep_research/azure/chat_completion.py`
   - 現状: `api_key=self.config.azure_openai_api_key`
   - 変更: Entra ID + API Key フォールバック

### 優先度 2: 中リスク（MCP Server）
```
対象: 1ファイル + 設定
影響度: 中（OpenAI SDK 使用）
セキュリティ: 要対応
```

1. `mcp-server/app/api/infra/adapters/azure_openai_adapter.py`
   - 現状: `api_key=self._api_key`
   - 変更: Entra ID + API Key フォールバック

### 優先度 3: 低（既に対応済み）
```
対象: 2ファイル
ステータス: 変更不要（既にEntra ID対応）
```

1. `ai_agents/deep_research/azure/ai_agent_service.py` ✅ 
2. `ai_agents/deep_research/azure/ai_projects_client.py` ✅ 

---

## 5. 実装パターン - 推奨例

### パターン 1: Semantic Kernel を使用する場合（AI Agent Server）

```python
from azure.identity import ClientSecretCredential, DefaultAzureCredential
from semantic_kernel import Kernel
from semantic_kernel.connectors.ai.open_ai import AzureChatCompletion

async def _setup_kernel_with_entra_id(config):
    """Entra ID 対応の Kernel セットアップ"""
    
    # 認証情報を取得
    credential = _get_credential(config)
    
    kernel = Kernel()
    
    # Entra ID 認証を使用する場合
    if credential is not None:
        chat_completion = AzureChatCompletion(
            deployment_name=config.azure_openai_deployment_name,
            credential=credential,  # ← Entra ID 使用
            endpoint=config.azure_openai_endpoint,
        )
    else:
        # フォールバック: API Key を使用
        chat_completion = AzureChatCompletion(
            deployment_name=config.azure_openai_deployment_name,
            api_key=config.azure_openai_api_key,  # ← API Key フォールバック
            endpoint=config.azure_openai_endpoint,
        )
    
    kernel.add_service(chat_completion)
    return kernel, chat_completion


def _get_credential(config):
    """認証情報を取得（Entra ID 優先）"""
    
    # Service Principal による認証（優先）
    if all([config.azure_tenant_id, config.azure_client_id, config.azure_client_secret]):
        return ClientSecretCredential(
            tenant_id=config.azure_tenant_id,
            client_id=config.azure_client_id,
            client_secret=config.azure_client_secret,
        )
    
    # DefaultAzureCredential（Managed Identity など）
    if config.use_default_credential:
        return DefaultAzureCredential()
    
    # API Key フォールバック
    if config.azure_openai_api_key:
        return None  # None を返すと SDK が API Key を使用
    
    raise RuntimeError("No authentication method configured")
```

### パターン 2: OpenAI SDK を使用する場合（MCP Server）

```python
from azure.identity import ClientSecretCredential, DefaultAzureCredential
from openai import AsyncAzureOpenAI

class AzureOpenAIAdapterEntraID:
    """Entra ID 対応の Azure OpenAI Adapter"""
    
    def __init__(self, config):
        self._credential = self._get_credential(config)
        self._api_key = config.AZURE_OPENAI_API_KEY
        
        if self._credential is not None:
            # Entra ID 認証を使用
            self._client = AsyncAzureOpenAI(
                api_version=config.AZURE_OPENAI_API_VERSION,
                azure_endpoint=config.AZURE_OPENAI_ENDPOINT,
                azure_ad_token_provider=self._get_token_provider(),
            )
        else:
            # API Key フォールバック
            self._client = AsyncAzureOpenAI(
                api_key=self._api_key,
                api_version=config.AZURE_OPENAI_API_VERSION,
                azure_endpoint=config.AZURE_OPENAI_ENDPOINT,
            )
    
    def _get_credential(self, config):
        """認証情報を取得"""
        # ... Service Principal と DefaultAzureCredential の処理 ...
        pass
    
    def _get_token_provider(self):
        """Token provider を生成"""
        async def token_provider():
            token = self._credential.get_token("https://cognitiveservices.azure.com/.default")
            return token.token
        return token_provider
```

---

## 6. 環境変数の統一案

### 開発環境用 (`.env.dev`)
```env
# API Key（フォールバック用）
AZURE_OPENAI_API_KEY=sk-xxxxxxxxxxxxxxxx

# Entra ID 認証（推奨）
AZURE_TENANT_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
AZURE_CLIENT_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
AZURE_CLIENT_SECRET=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxx

# または DefaultAzureCredential を使用
USE_DEFAULT_AZURE_CREDENTIAL=false

# Azure OpenAI エンドポイント
AZURE_OPENAI_ENDPOINT=https://xxx.openai.azure.com/
AZURE_OPENAI_MODEL_DEPLOYMENT_NAME=gpt-4o
AZURE_OPENAI_API_VERSION=2024-10-21
```

### 本番環境用 (`.env.prod`)
```env
# API Key（不使用）
# AZURE_OPENAI_API_KEY は設定しない

# Entra ID 認証（必須）
AZURE_TENANT_ID=${AZURE_TENANT_ID}  # 環境変数から取得
AZURE_CLIENT_ID=${AZURE_CLIENT_ID}
AZURE_CLIENT_SECRET=${AZURE_CLIENT_SECRET}

# または Managed Identity を使用
USE_DEFAULT_AZURE_CREDENTIAL=true

# Azure OpenAI エンドポイント
AZURE_OPENAI_ENDPOINT=${AZURE_OPENAI_ENDPOINT}
AZURE_OPENAI_MODEL_DEPLOYMENT_NAME=${AZURE_OPENAI_MODEL_DEPLOYMENT_NAME}
AZURE_OPENAI_API_VERSION=2024-10-21
```

---

## 7. 移行ロードマップ

### Phase 1: 準備（1-2週間）
- [x] 現状分析（完了）
- [ ] 認証パターンの実装テンプレート作成
- [ ] Entra ID 認証の検証（Test 環境）

### Phase 2: 実装（3-4週間）
- [ ] AI Agent Server の 5 ファイルを更新
- [ ] MCP Server の 1 ファイルを更新
- [ ] ユニットテスト作成
- [ ] 統合テスト実施

### Phase 3: デプロイ（1-2週間）
- [ ] ステージング環境でのテスト
- [ ] 本番環境への段階的デプロイ
- [ ] 監視と ログ確認

### Phase 4: クリーンアップ（オプション）
- [ ] API Key フォールバックの削除（本番環境のみ）
- [ ] 古い API Key の削除

---

## 8. テスト戦略

### 単体テスト
```python
# Entra ID 認証のモック
@pytest.fixture
def mock_credential():
    credential = MagicMock()
    credential.get_token.return_value = MagicMock(token="mock_token")
    return credential

@pytest.mark.asyncio
async def test_chat_ai_with_entra_id(mock_credential):
    """Entra ID 認証での Chat AI 動作確認"""
    # テスト実装...
```

### 統合テスト
```python
@pytest.mark.asyncio
async def test_deep_research_with_entra_id():
    """Deep Research での Entra ID + API Key フォールバック確認"""
    # Azure 環境での実テスト...
```

---

## 9. リスク評価と対策

### リスク 1: API Key 露出（高）
**対策**: Entra ID 移行により API Key の必要性を排除

### リスク 2: 既存システムの互換性喪失（中）
**対策**: API Key フォールバック機構を実装

### リスク 3: Entra ID テナントの管理コスト（低）
**対策**: 社内 IT 部門との連携

### リスク 4: デプロイ後の API Key 削除忘れ（中）
**対策**: チェックリストと自動削除スクリプト

---

## 10. 実装フローチャート

```
┌─────────────────────────────────┐
│ アプリケーション起動            │
└────────────┬────────────────────┘
             │
      ┌──────▼──────────┐
      │ 認証情報を取得   │
      └──────┬──────────┘
             │
    ┌────────┴───────────┐
    │                    │
┌───▼────────┐    ┌──────▼──────┐
│Service      │    │Default      │
│Principal    │    │Azure        │
│Config?      │    │Credential?  │
└───┬────────┘    └──────┬──────┘
    │                    │
    YES                 YES
    │                    │
┌───▼──────────────┐  ┌──▼──────────────┐
│ClientSecret      │  │DefaultAzure     │
│Credential        │  │Credential       │
└───┬──────────────┘  └──┬──────────────┘
    │                    │
    └──────┬─────────────┘
           │
        ┌──▼──────────┐
        │ API Key     │
        │ Available?  │
        └──┬──────────┘
           │
      NO   YES
      │    │
      │ ┌──▼─────────────┐
      │ │API Key Only    │
      │ │(Fallback)      │
      │ └──┬─────────────┘
      │    │
    ┌─┴────▼──────┐
    │              │
┌───▼────────┐    │
│Initialize  │    │
│SDK with    │    │
│Credential  │    │
└────┬───────┘    │
     │            │
     │ ┌──────────▼──────┐
     │ │Initialize SDK   │
     │ │with API Key     │
     │ └────┬───────────┘
     │      │
     └──────┬──────┐
            │      │
        ┌───▼──────▼────┐
        │ Ready to use   │
        └────────────────┘
```

---

## 11. 実装チェックリスト

### ファイル: `services/chat_ai.py`
- [ ] Entra ID 認証関数を追加
- [ ] API Key フォールバック機構を実装
- [ ] 環境変数の処理を更新
- [ ] ログ出力を追加
- [ ] ユニットテストを作成

### ファイル: `ai_agents/basic_agent.py`
- [ ] Entra ID 認証関数を追加
- [ ] API Key フォールバック機構を実装
- [ ] 環境変数の処理を更新
- [ ] ユニットテストを作成

### ファイル: `services/patent_search.py`
- [ ] Entra ID 認証関数を追加
- [ ] API Key フォールバック機構を実装
- [ ] ユニットテストを作成

### ファイル: `services/patent_word_search_service.py`
- [ ] Entra ID 認証関数を追加
- [ ] API Key フォールバック機構を実装
- [ ] ユニットテストを作成

### ファイル: `ai_agents/deep_research/azure/chat_completion.py`
- [ ] Entra ID 認証関数を追加
- [ ] API Key フォールバック機構を実装
- [ ] ユニットテストを作成

### ファイル: `mcp-server/app/api/infra/adapters/azure_openai_adapter.py`
- [ ] Entra ID 認証機構を実装
- [ ] API Key フォールバック機構を実装
- [ ] Token Provider を実装
- [ ] ユニットテストを作成

### ファイル: `core/config.py` (AI Agent Server)
- [ ] Entra ID 関連の環境変数を追加
- [ ] `use_default_credential` フラグを追加
- [ ] バリデーションロジックを更新

### ファイル: `app/core/config.py` (MCP Server)
- [ ] Entra ID 関連の環境変数を追加
- [ ] `use_default_credential` フラグを追加
- [ ] バリデーションロジックを更新

---

## 12. 参考資料

### Azure SDK リファレンス
- Azure Identity SDK: https://learn.microsoft.com/python/api/azure-identity
- Semantic Kernel: https://github.com/microsoft/semantic-kernel
- OpenAI Python SDK: https://platform.openai.com/docs/libraries/python-library

### 既存実装例（プロジェクト内）
- `scripts/azure_db_connect.py` - Service Principal 認証パターン
- `scripts/azure_db_import_data.py` - DefaultAzureCredential パターン
- `ai_agents/deep_research/azure/ai_agent_service.py` - 完全な Entra ID 実装

---

## まとめ

本調査により、Azure OpenAI の認証方式が以下のように分類されていることが判明しました:

1. **API Key 直接指定**: 6 ファイル（高リスク）
2. **Entra ID 認証**: 2 ファイル（既に対応済み）
3. **混在型**: 1 ファイル

推奨される対策は、段階的に Entra ID 認証への移行を進め、API Key フォールバック機構を維持することで、セキュリティと互換性のバランスを取ることです。

実装パターンとして、`_get_credential()` メソッドを共通化し、全サービスで統一することで、保守性を向上させることができます。

