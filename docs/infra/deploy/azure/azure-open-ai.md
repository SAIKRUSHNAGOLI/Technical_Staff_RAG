# Azure OpenAI の認証設定

## 目次

- [概要](#概要)
- [認証方式の比較](#認証方式の比較)
- [Entra ID 認証への移行手順](#entra-id-認証への移行手順)
  - [1. Azure Portal での RBAC 設定](#1-azure-portal-での-rbac-設定)
  - [2. Service Principal の設定](#2-service-principal-の設定)
  - [3. 環境変数の設定](#3-環境変数の設定)
- [実装ガイド（MCP Server）](#実装ガイドmcp-server) ← **推奨**
- [実装ガイド（AI Agent Server）](#実装ガイドai-agent-server) ← **非推奨（参考情報として残存）**
  - [必要なパッケージのインストール](#必要なパッケージのインストール)
  - [コード変更が必要なファイル](#コード変更が必要なファイル)
  - [コード変更例](#コード変更例)
- [認証フロー](#認証フロー)
- [デプロイ環境別の設定](#デプロイ環境別の設定)
  - [ローカル開発環境](#ローカル開発環境)
  - [Cloud Run 本番環境](#cloud-run-本番環境)
- [トラブルシューティング](#トラブルシューティング)
- [参考情報](#参考情報)

---

## 概要

Azure OpenAI は、**MCP Server**で AI-powered ツールに使用されます。以下の 2 つの認証方式をサポートしています：

1. **API Key 認証**（従来の方式）
2. **Entra ID（旧 Azure AD）トークン認証**（推奨）

このドキュメントでは、API Key 認証から Entra ID トークン認証への移行手順を説明します。

**注意**: AI Agent Server は Azure AI Agent Service（Deep Research専用）を使用し、Azure OpenAI への直接アクセスは MCP Server に移行されました。

### 認証方式の選択

- **本番環境**: Entra ID 認証を強く推奨
- **開発環境**: 用途に応じて選択可能（両方併用も可能）

---

## 認証方式の比較

| 項目 | API Key 認証 | Entra ID 認証 |
|---|---|---|
| **セキュリティ** | ⚠️ キーの漏洩リスクあり | ✅ トークンベース、自動更新 |
| **権限管理** | ❌ 不可（全権限） | ✅ RBAC で細かく制御可能 |
| **監査ログ** | ❌ 限定的 | ✅ 詳細な監査ログあり |
| **キーローテーション** | ⚠️ 手動対応が必要 | ✅ 自動更新 |
| **マネージド ID 対応** | ❌ 非対応 | ✅ 対応 |
| **セットアップの簡易性** | ✅ 簡単 | ⚠️ やや複雑 |
| **本番環境での推奨度** | ❌ 非推奨 | ✅ 推奨 |

### Entra ID 認証のメリット

1. **セキュリティ向上**
   - API Key の漏洩リスクを排除
   - トークンは短時間で自動更新
   - RBAC による細かい権限管理

2. **監査とコンプライアンス**
   - 誰がいつアクセスしたかを追跡可能
   - Azure Monitor との統合

3. **マネージド ID 対応**
   - Cloud Run などのマネージド環境で認証情報の管理不要
   - シークレットをコードや環境変数に含める必要がない

---

## Entra ID 認証への移行手順

### 1. Azure Portal での RBAC 設定

Azure OpenAI リソースに対して、適切な RBAC ロールを割り当てます。

#### 手順

1. **Azure Portal にログイン**
   - https://portal.azure.com にアクセス

2. **Azure OpenAI リソースを開く**
   - リソースグループから該当の Azure OpenAI リソースを検索

3. **アクセス制御（IAM）を開く**
   - 左メニューから「アクセス制御 (IAM)」を選択

4. **ロールの割り当てを追加**
   - 「+ 追加」→「ロールの割り当ての追加」をクリック

5. **ロールを選択**

   以下のいずれかのロールを選択します：

   | ロール | 用途 | 推奨 |
   |---|---|---|
   | **Cognitive Services OpenAI User** | モデル利用（推論 API 呼び出し）のみ | ✅ 推奨（本番環境） |
   | **Cognitive Services OpenAI Contributor** | デプロイ作成・変更を含むフルアクセス | 開発環境 |

6. **メンバーを選択**

   - **ローカル開発**: 自分のユーザーアカウント
   - **本番環境（Cloud Run）**: Cloud Run の Service Account または マネージド ID

7. **設定を保存**

#### Azure CLI での設定（オプション）

```bash
# 変数の設定
RESOURCE_GROUP="your-resource-group"
OPENAI_RESOURCE_NAME="your-openai-resource"
SERVICE_PRINCIPAL_ID="xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"

# ロールの割り当て
az role assignment create \
  --role "Cognitive Services OpenAI User" \
  --assignee "$SERVICE_PRINCIPAL_ID" \
  --scope "/subscriptions/$(az account show --query id -o tsv)/resourceGroups/$RESOURCE_GROUP/providers/Microsoft.CognitiveServices/accounts/$OPENAI_RESOURCE_NAME"
```

---

### 2. Service Principal の設定

#### Service Principal の作成

Azure CLI を使用して Service Principal を作成します：

```bash
# Service Principal の作成
az ad sp create-for-rbac --name "company-ai-agent-sp" --role "Cognitive Services OpenAI User" --scopes /subscriptions/{subscription-id}/resourceGroups/{resource-group}/providers/Microsoft.CognitiveServices/accounts/{openai-resource-name}
```

出力例：

```json
{
  "appId": "xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx",
  "displayName": "company-ai-agent-sp",
  "password": "xxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
  "tenant": "xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
}
```

以下の値を記録します：

- `tenant` → `AZURE_TENANT_ID`
- `appId` → `AZURE_CLIENT_ID`
- `password` → `AZURE_CLIENT_SECRET`

#### Service Principal の確認

```bash
# Service Principal のリスト表示
az ad sp list --display-name "company-ai-agent-sp"

# ロールの割り当て確認
az role assignment list --assignee {appId} --all
```

---

### 3. 環境変数の設定

#### AI Agent Server

`.env` ファイルに以下の環境変数を追加します：

```bash
###############################################
# Azure OpenAI設定
###############################################
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_MODEL_DEPLOYMENT_NAME=gpt-4o

# API Key 認証（オプション - 併用可能）
# AZURE_OPENAI_API_KEY=your_azure_openai_api_key_here

###############################################
# Azure 認証設定（Service Principal - Entra ID）
###############################################
AZURE_TENANT_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
AZURE_CLIENT_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
AZURE_CLIENT_SECRET=xxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

#### MCP Server

`.env` ファイルに以下の環境変数を追加します：

```bash
# --------------------------------------
# Azure OpenAI
# --------------------------------------
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_MODEL_DEPLOYMENT_NAME=gpt-4o
AZURE_OPENAI_API_VERSION=2024-10-21

# API Key 認証（オプション - 併用可能）
# AZURE_OPENAI_API_KEY=your-api-key

# --------------------------------------
# Azure 認証設定（Service Principal - Entra ID）
# --------------------------------------
AZURE_TENANT_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
AZURE_CLIENT_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
AZURE_CLIENT_SECRET=xxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

---

## 実装ガイド（AI Agent Server）

**⚠️ 非推奨（参考情報として残存）**: AI Agent Server は Azure OpenAI への直接アクセスを行わなくなりました（MCP Server に移行済み）。このセクションは、過去の実装の参考情報として残しています。新規実装では「実装ガイド（MCP Server）」を参照してください。

### 必要なパッケージのインストール

Entra ID 認証を使用するには、`azure-identity` パッケージが必要です：

```bash
cd ai-agent-server
uv add azure-identity
```

### コード変更が必要なファイル

以下のファイルで Azure OpenAI クライアントを Entra ID 認証に変更する必要があります：

1. **`services/chat_ai.py`** - Chat AI サービス
2. **`ai_agents/deep_research/azure/chat_completion.py`** - Deep Research Chat Completion
3. **`ai_agents/basic_agent.py`** - Basic Agent
4. **`services/patent_search.py`** - Patent Search サービス

### コード変更例

#### 変更前（API Key 認証）

```python
from semantic_kernel.connectors.ai.open_ai import AzureChatCompletion

chat_completion = AzureChatCompletion(
    deployment_name=AZURE_OPENAI_MODEL_DEPLOYMENT_NAME,
    api_key=AZURE_OPENAI_API_KEY,  # ← API Key を直接指定
    endpoint=AZURE_OPENAI_ENDPOINT,
)
```

#### 変更後（Entra ID 認証）

```python
from semantic_kernel.connectors.ai.open_ai import AzureChatCompletion
from azure.identity import DefaultAzureCredential, get_bearer_token_provider

# Entra ID トークンプロバイダの作成
credential = DefaultAzureCredential()
token_provider = get_bearer_token_provider(
    credential,
    "https://cognitiveservices.azure.com/.default"
)

chat_completion = AzureChatCompletion(
    deployment_name=AZURE_OPENAI_MODEL_DEPLOYMENT_NAME,
    api_key=token_provider,  # ← token_provider を渡す
    endpoint=AZURE_OPENAI_ENDPOINT,
)
```

#### 併用可能な実装（推奨）

API Key と Entra ID 認証を両方サポートする実装：

```python
from semantic_kernel.connectors.ai.open_ai import AzureChatCompletion
from azure.identity import DefaultAzureCredential, get_bearer_token_provider
import os

# API Key が設定されている場合は API Key を使用、そうでなければ Entra ID を使用
api_key_or_token = None
if os.getenv("AZURE_OPENAI_API_KEY"):
    api_key_or_token = os.getenv("AZURE_OPENAI_API_KEY")
else:
    # Entra ID トークンプロバイダの作成
    credential = DefaultAzureCredential()
    api_key_or_token = get_bearer_token_provider(
        credential,
        "https://cognitiveservices.azure.com/.default"
    )

chat_completion = AzureChatCompletion(
    deployment_name=AZURE_OPENAI_MODEL_DEPLOYMENT_NAME,
    api_key=api_key_or_token,
    endpoint=AZURE_OPENAI_ENDPOINT,
)
```

### 既存の実装参考例

プロジェクト内には、既に Entra ID 認証を使用している実装があります：

**`ai_agents/deep_research/azure/ai_agent_service.py`** - Azure AI Agent Service の認証

```python
from azure.identity import ClientSecretCredential, DefaultAzureCredential

def _get_credential(self):
    """認証情報を取得"""
    # Service Principal 認証（優先）
    if all([
        self.config.azure_tenant_id,
        self.config.azure_client_id,
        self.config.azure_client_secret
    ]):
        return ClientSecretCredential(
            tenant_id=self.config.azure_tenant_id,
            client_id=self.config.azure_client_id,
            client_secret=self.config.azure_client_secret,
        )

    # DefaultAzureCredential（フォールバック）
    return DefaultAzureCredential()
```

この実装パターンを Azure OpenAI の認証にも適用できます。

---

## 実装ガイド（MCP Server）

MCP Server でも同様に、Azure OpenAI を使用している箇所で Entra ID 認証に変更します。

### Python での実装例

AI Agent Server と同じパターンで実装できます：

```python
from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from openai import AzureOpenAI
import os

# Entra ID 認証
credential = DefaultAzureCredential()
token_provider = get_bearer_token_provider(
    credential,
    "https://cognitiveservices.azure.com/.default"
)

client = AzureOpenAI(
    azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
    api_version=os.getenv("AZURE_OPENAI_API_VERSION"),
    api_key=token_provider,  # ← token_provider を渡す
)
```

### TypeScript / Node.js での実装例（参考）

もし MCP Server で TypeScript を使用している場合：

```typescript
import { AzureOpenAI } from "openai";
import { DefaultAzureCredential, getBearerTokenProvider } from "@azure/identity";

const endpoint = process.env.AZURE_OPENAI_ENDPOINT!;
const apiVersion = process.env.AZURE_OPENAI_API_VERSION!;
const deployment = process.env.AZURE_OPENAI_MODEL_DEPLOYMENT_NAME!;

// Entra ID 認証
const credential = new DefaultAzureCredential();
const scope = "https://cognitiveservices.azure.com/.default";
const azureADTokenProvider = getBearerTokenProvider(credential, scope);

const client = new AzureOpenAI({
  endpoint,
  apiVersion,
  deployment,
  azureADTokenProvider,  // ← token provider を渡す
});
```

---

## 認証フロー

### DefaultAzureCredential の動作フロー

`DefaultAzureCredential` は、以下の順序で認証情報を自動的に検索します：

1. **Environment Credential**
   - `AZURE_TENANT_ID`, `AZURE_CLIENT_ID`, `AZURE_CLIENT_SECRET` から Service Principal 認証

2. **Managed Identity Credential**
   - Cloud Run、Azure VM などのマネージド環境で自動的に利用

3. **Azure CLI Credential**
   - ローカル開発で `az login` でログインしている場合

4. **その他の認証方法**
   - Visual Studio Code、Azure PowerShell など

### Service Principal 認証の仕組み

```
[アプリケーション]
    ↓ (1) Service Principal 情報を提供
[Azure AD / Entra ID]
    ↓ (2) アクセストークンを発行（有効期限: 約1時間）
[Azure OpenAI API]
    ↓ (3) トークンを検証
    ↓ (4) RBAC でロール確認
[API レスポンス]
```

### マネージド ID 認証（Cloud Run）

Cloud Run では、Service Account に RBAC ロールを割り当てることで、環境変数なしで認証できます：

```
[Cloud Run Service]
    ↓ (1) Service Account の ID を自動取得
[Azure AD / Entra ID]
    ↓ (2) アクセストークンを発行
[Azure OpenAI API]
    ↓ (3) トークンを検証、RBAC でロール確認
[API レスポンス]
```

---

## デプロイ環境別の設定

### ローカル開発環境

#### オプション 1: Azure CLI ログイン

```bash
# Azure CLI でログイン
az login

# サブスクリプションの選択
az account set --subscription "{subscription-id}"

# トークン取得のテスト
az account get-access-token --resource https://cognitiveservices.azure.com/
```

この方法では、環境変数 `AZURE_TENANT_ID`, `AZURE_CLIENT_ID`, `AZURE_CLIENT_SECRET` は不要です。

#### オプション 2: Service Principal の環境変数

`.env` ファイルに Service Principal の認証情報を設定：

```bash
AZURE_TENANT_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
AZURE_CLIENT_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
AZURE_CLIENT_SECRET=xxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

#### 動作確認

ローカル環境で認証が正しく動作するかテストします：

```bash
cd ai-agent-server

# Python で認証テスト
python -c "
from azure.identity import DefaultAzureCredential
credential = DefaultAzureCredential()
token = credential.get_token('https://cognitiveservices.azure.com/.default')
print('✅ 認証成功: トークン取得完了')
print(f'トークン有効期限: {token.expires_on}')
"
```

---

### Cloud Run 本番環境

#### Service Account の設定

1. **Cloud Run の Service Account を確認**

   ```bash
   gcloud run services describe {service-name} --region {region} --format="value(spec.template.spec.serviceAccountName)"
   ```

2. **Service Account に RBAC ロールを割り当て**

   Azure Portal または Azure CLI で、Cloud Run の Service Account に対して
   「Cognitive Services OpenAI User」ロールを割り当てます。

3. **環境変数の削除**

   本番環境では、以下の環境変数を**削除**します（マネージド ID を使用）：

   ```bash
   # これらは不要（削除推奨）
   # AZURE_TENANT_ID
   # AZURE_CLIENT_ID
   # AZURE_CLIENT_SECRET
   ```

#### デプロイ

```bash
# Cloud Run へデプロイ
gcloud run deploy {service-name} \
  --source . \
  --region {region} \
  --platform managed \
  --allow-unauthenticated
```

#### 動作確認

Cloud Run のログで認証状況を確認：

```bash
gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name={service-name}" --limit 50 --format json
```

---

## トラブルシューティング

### 認証エラー: `DefaultAzureCredential failed`

**エラーメッセージ例**:

```
DefaultAzureCredential failed to retrieve a token from the included credentials.
```

**原因**:
- Service Principal の環境変数が正しく設定されていない
- Azure CLI でログインしていない
- マネージド ID が設定されていない

**対処法**:

1. **環境変数を確認**

   ```bash
   echo $AZURE_TENANT_ID
   echo $AZURE_CLIENT_ID
   echo $AZURE_CLIENT_SECRET
   ```

2. **Azure CLI でログイン**

   ```bash
   az login
   az account set --subscription "{subscription-id}"
   ```

3. **Service Principal の認証情報を確認**

   ```bash
   az ad sp show --id {AZURE_CLIENT_ID}
   ```

---

### RBAC 権限不足エラー

**エラーメッセージ例**:

```
AuthorizationFailed: The client does not have authorization to perform action 'Microsoft.CognitiveServices/accounts/deployments/completions/action'
```

**原因**:
- Azure OpenAI リソースに対して適切な RBAC ロールが割り当てられていない

**対処法**:

1. **ロールの割り当てを確認**

   ```bash
   az role assignment list --assignee {AZURE_CLIENT_ID} --all
   ```

2. **ロールを再割り当て**

   ```bash
   az role assignment create \
     --role "Cognitive Services OpenAI User" \
     --assignee {AZURE_CLIENT_ID} \
     --scope "/subscriptions/{subscription-id}/resourceGroups/{resource-group}/providers/Microsoft.CognitiveServices/accounts/{openai-resource-name}"
   ```

3. **ロールの伝播を待つ**

   RBAC ロールの変更は、反映まで数分かかる場合があります。

---

### トークン有効期限切れエラー

**エラーメッセージ例**:

```
Token expired or invalid
```

**原因**:
- アクセストークンの有効期限が切れている（通常は約1時間）

**対処法**:

1. **自動更新を確認**

   `DefaultAzureCredential` は自動的にトークンを更新します。
   手動でトークンを取得・保存している場合は、実装を見直してください。

2. **トークンの再取得**

   ```bash
   az account get-access-token --resource https://cognitiveservices.azure.com/
   ```

---

### デバッグ方法

#### Azure CLI でトークン取得テスト

```bash
# トークンを取得
ACCESS_TOKEN=$(az account get-access-token \
  --resource https://cognitiveservices.azure.com/ \
  --query accessToken -o tsv)

# トークンの内容を確認（JWT デコード）
echo $ACCESS_TOKEN | cut -d '.' -f 2 | base64 --decode 2>/dev/null | jq .

# API 呼び出しテスト
curl -X POST \
  "https://{resource-name}.openai.azure.com/openai/deployments/{deployment}/chat/completions?api-version=2024-04-01-preview" \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [{"role": "user", "content": "こんにちは"}],
    "max_tokens": 100
  }'
```

#### Python でのデバッグログ有効化

```python
import logging
from azure.identity import DefaultAzureCredential

# Azure Identity のデバッグログを有効化
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger("azure.identity")
logger.setLevel(logging.DEBUG)

# 認証テスト
credential = DefaultAzureCredential()
token = credential.get_token("https://cognitiveservices.azure.com/.default")
print(f"✅ トークン取得成功: {token.token[:20]}...")
```

---

## 参考情報

### Microsoft 公式ドキュメント

- [Azure RBAC Built-in Roles](https://learn.microsoft.com/en-us/azure/role-based-access-control/built-in-roles)
- [Microsoft Entra ID 認証を使用した Azure OpenAI](https://learn.microsoft.com/ja-jp/azure/ai-foundry/openai/how-to/managed-identity)
- [Python で OpenAI エンドポイントと Azure OpenAI エンドポイントを切り替える](https://learn.microsoft.com/ja-jp/azure/ai-foundry/openai/how-to/switching-endpoints)
- [Use keyless connections with Azure OpenAI](https://learn.microsoft.com/en-us/azure/developer/ai/keyless-connections)
- [Azure OpenAI JavaScript API ライブラリへの移行](https://learn.microsoft.com/ja-jp/azure/ai-foundry/openai/how-to/migration-javascript)
- [Microsoft Entra ID でキーレス認証を構成する](https://learn.microsoft.com/ja-jp/azure/ai-foundry/foundry-models/how-to/configure-entra-id)

### プロジェクト内の参考実装

- **Azure AI Agent Service の Entra ID 認証**
  - `ai-agent-server/ai_agents/deep_research/azure/ai_agent_service.py`
  - `_get_credential()` メソッドで Service Principal / DefaultAzureCredential を使用

- **Azure Database for PostgreSQL の Entra ID 認証**
  - `ai-agent-server/scripts/azure_db_connect.py`
  - `get_azure_ad_token_and_credential()` 関数で認証トークンを取得

- **既存のドキュメント**
  - `docs/infra/deploy/azure/azure-db-postgresql.md`
  - PostgreSQL の Entra ID 認証設定手順（参考になる構成）

### 追加リソース

- [Azure Identity SDK for Python](https://github.com/Azure/azure-sdk-for-python/tree/main/sdk/identity/azure-identity)
- [Azure Identity SDK for JavaScript](https://github.com/Azure/azure-sdk-for-js/tree/main/sdk/identity/identity)
- [Semantic Kernel - Azure OpenAI Connector](https://learn.microsoft.com/en-us/semantic-kernel/concepts/ai-services/chat-completion/)

---

## まとめ

API Key 認証から Entra ID 認証への移行により、以下のメリットが得られます：

- ✅ **セキュリティ向上**: API Key の漏洩リスクを排除
- ✅ **権限管理**: RBAC による細かい権限制御
- ✅ **監査とコンプライアンス**: 詳細なアクセスログ
- ✅ **マネージド ID 対応**: Cloud Run などでシークレット管理が不要

**推奨設定**:

- **本番環境**: Entra ID 認証（マネージド ID）
- **開発環境**: Entra ID 認証（Service Principal または Azure CLI）
- **API Key**: バックアップとして残すことも可能（併用可能）

今後は、Entra ID 認証を標準として使用し、セキュアなアプリケーション運用を実現しましょう。
