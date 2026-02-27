# AI Agents Directory

## 概要

このディレクトリには、Semantic Kernel を使用した AI Agent の実装が配置されています。各 AI Agent は特定のタスクを実行し、Azure OpenAI や Azure AI Agent Service と連携します。

## ディレクトリ構造

```bash
ai_agents/
├── README.md           # このファイル
├── basic_agent.py      # 基本チャット Agent
└── deep_research/      # Deep Research Agent
    ├── hearing_agent.py       # ヒアリング Agent
    ├── research_agent.py      # Research Agent（Azure AI Agent Service 対応）
    ├── quality_agent.py       # 品質評価 Agent
    └── instruction_agent.py   # Instruction Agent（最終レポート生成）
```

## 主要 AI Agent

### 1. basic_agent.py - 基本チャット Agent
通常のチャット AI を実装します。

**役割**:
- ユーザーとの自然な会話
- ChatCompletion API を使用

**実装パターン**:
```python
from semantic_kernel import Kernel
from semantic_kernel.connectors.ai.open_ai import AzureChatCompletion

async def execute_chat_ai(kernel: Kernel, user_message: str) -> str:
    chat_service = kernel.get_service(AzureChatCompletion)
    response = await chat_service.complete_chat(
        messages=[
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": user_message},
        ]
    )
    return response.content
```

---

### 2. Deep Research Agent
化学市場の Deep Research 調査を行う AI Agent 群です。

#### 2-1. hearing_agent.py - ヒアリング Agent
ユーザーの要件をヒアリングします。

**役割**:
- ユーザーの調査要件を収集
- 不足している情報を質問
- ChatCompletion API を使用

**実装パターン**:
```python
async def execute_hearing(kernel: Kernel, user_message: str) -> dict:
    # System Prompt を読み込み
    prompt = load_prompt("deep_research/hearing")

    # ヒアリング実行
    response = await kernel.invoke(prompt, user_message=user_message)

    return {
        "phase": "hearing",
        "message": response.content,
        "is_complete": check_hearing_complete(response.content),
    }
```

---

#### 2-2. research_agent.py - Research Agent
Azure AI Agent Service を使用して Web 検索・分析を行います。

**役割**:
- Web 検索（Azure AI Agent Service）
- 3 ラウンドの検索・分析
- 自動フォールバック（Azure AI Agent Service 利用不可時は ChatCompletion を使用）

**実装パターン**:
```python
from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import AgentThread, ThreadMessage

async def execute_research(
    kernel: Kernel,
    research_requirements: str,
    round_number: int,
) -> dict:
    try:
        # Azure AI Agent Service を使用
        project_client = create_ai_project_client()
        agent = project_client.agents.get_agent(WEB_SEARCH_AGENT_ID)

        # Thread を作成
        thread = project_client.agents.create_thread()

        # メッセージを送信
        message = project_client.agents.create_message(
            thread_id=thread.id,
            role="user",
            content=research_requirements,
        )

        # Run を実行
        run = project_client.agents.create_and_process_run(
            thread_id=thread.id,
            assistant_id=agent.id,
        )

        # 結果を取得
        messages = project_client.agents.list_messages(thread.id)
        return {
            "phase": "research",
            "round": round_number,
            "result": messages[0].content,
        }
    except Exception as e:
        # フォールバック: ChatCompletion を使用
        return await execute_research_with_chatcompletion(kernel, research_requirements, round_number)
```

---

#### 2-3. quality_agent.py - 品質評価 Agent
調査結果の品質を評価します。

**役割**:
- 調査結果の品質スコア算出（0-100）
- 改善提案
- ChatCompletion API を使用

**実装パターン**:
```python
async def evaluate_quality(kernel: Kernel, research_result: str) -> dict:
    prompt = load_prompt("deep_research/quality")

    response = await kernel.invoke(
        prompt,
        research_result=research_result,
    )

    return {
        "phase": "quality",
        "score": extract_score(response.content),
        "feedback": response.content,
    }
```

---

#### 2-4. instruction_agent.py - Instruction Agent
最終レポートを生成します。

**役割**:
- 調査結果を統合
- Markdown 形式のレポート生成
- ChatCompletion API を使用

**実装パターン**:
```python
async def generate_final_report(
    kernel: Kernel,
    research_results: list[str],
) -> str:
    prompt = load_prompt("deep_research/instruction")

    response = await kernel.invoke(
        prompt,
        research_results=research_results,
    )

    return response.content  # Markdown 形式のレポート
```

## Semantic Kernel の基本

### Kernel の初期化
```python
from semantic_kernel import Kernel
from semantic_kernel.connectors.ai.open_ai import AzureChatCompletion

kernel = Kernel()

# Azure OpenAI サービスを追加
service = AzureChatCompletion(
    deployment_name=DEPLOYMENT_NAME,
    endpoint=ENDPOINT,
    api_key=API_KEY,
)
kernel.add_service(service)
```

### Prompt の実行
```python
# Prompt テンプレートを定義
prompt = """
System: You are a helpful assistant.
User: {{$user_message}}
"""

# Prompt を実行
response = await kernel.invoke(prompt, user_message="Hello!")
```

## ベストプラクティス

### 1. System Prompt の外部化
System Prompt は `prompts/` ディレクトリに配置:

```python
def load_prompt(name: str) -> str:
    with open(f"prompts/{name}.txt", "r") as f:
        return f.read()
```

### 2. エラーハンドリング
Azure AI Agent Service のエラーは適切にハンドリング:

```python
try:
    result = await execute_research_with_agent_service(...)
except Exception as e:
    logger.error(f"Agent Service failed: {e}")
    result = await execute_research_with_chatcompletion(...)
```

### 3. ログ出力
AI Agent の実行ログを出力:

```python
logger.info(f"[Hearing Agent] Started hearing for thread {thread_id}")
logger.info(f"[Research Agent] Round {round_number} completed")
```

## 関連ドキュメント

- [Semantic Kernel 公式ドキュメント](https://learn.microsoft.com/en-us/semantic-kernel/)
- [Azure AI Agent Service](https://learn.microsoft.com/en-us/azure/ai-services/)
- [プロンプト](../prompts/README.md)
- [サービス層](../services/README.md)
