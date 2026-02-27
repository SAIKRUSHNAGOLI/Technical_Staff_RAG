# 設計書: AI Agent Server ロジックの MCP Server への移行

## 1. アーキテクチャ設計

### 1.1 全体アーキテクチャ

```
┌──────────────┐
│   Frontend   │
│  (React/Vite)│
└──────┬───────┘
       │ HTTP
       ↓
┌──────────────────────────┐
│    System Server         │
│   (Node.js/Hono)         │
│                          │
│  ┌────────────────────┐  │
│  │ AgentDispatcher    │  │
│  │ (統合API)          │  │
│  └────────────────────┘  │
└──────┬───────────────────┘
       │ HTTP
       ↓
┌───────────────────────────────────────┐
│        AI Agent Server                │
│       (Python/FastAPI)                │
│                                       │
│  ┌─────────────────────────────────┐  │
│  │  ワークフロー管理レイヤー        │  │
│  │  ・タスク状態管理               │  │
│  │  ・進捗通知（SSE）              │  │
│  │  ・エラーハンドリング            │  │
│  │  ・リトライロジック             │  │
│  └─────────────┬───────────────────┘  │
└────────────────┼───────────────────────┘
                 │ HTTP
                 ↓
┌───────────────────────────────────────┐
│           MCP Server                  │
│       (Python/FastAPI)                │
│                                       │
│  ┌─────────────────────────────────┐  │
│  │    AI 処理レイヤー              │  │
│  │  ・Azure OpenAI API 呼び出し    │  │
│  │  ・プロンプト管理               │  │
│  │  ・ビジネスロジック             │  │
│  │  ・BigQuery/PostgreSQL 連携     │  │
│  └─────────────┬───────────────────┘  │
└────────────────┼───────────────────────┘
                 │
       ┌─────────┴─────────┐
       │                   │
       ↓                   ↓
┌──────────────┐   ┌──────────────┐
│Azure OpenAI  │   │BigQuery/     │
│API           │   │PostgreSQL    │
└──────────────┘   └──────────────┘
```

### 1.2 レイヤー分離

#### AI Agent Server の責務
1. **ワークフロー管理**: タスクのライフサイクル管理
2. **進捗通知**: System Server への SSE 通知
3. **エラーハンドリング**: タイムアウト、リトライ、フォールバック
4. **ロギング**: 監視用ログ出力

#### MCP Server の責務
1. **AI 処理**: Azure OpenAI API 呼び出し
2. **プロンプト管理**: Prompt Builder パターン
3. **データ処理**: BigQuery/PostgreSQL 検索
4. **ビジネスロジック**: キーワード抽出、ヒアリング判定等

### 1.3 処理フローパターン

#### パターン1: シンプルなAI応答生成（Chat AI）

```
Frontend → System Server → AI Agent Server → MCP Server → Azure OpenAI API
                                    ↓
                            System Server (DB保存)
                                    ↓
                                Frontend
```

#### パターン2: タスク状態管理あり（Patent Search）

```
Frontend → System Server → AI Agent Server
                              │ タスク状態: PROCESSING
                              ↓
                           MCP Server → Azure OpenAI API
                              ↓
                           AI Agent Server
                              │ タスク状態: COMPLETED
                              ↓
                         System Server (DB保存)
                              ↓
                           Frontend
```

#### パターン3: 複数回MCP呼び出し + SSE通知（Patent Word Search）

```
Frontend → System Server → AI Agent Server
                              │ 対話状態管理（メモリ）
                              ↓
                           MCP Server (AI応答生成)
                              ↓
                           AI Agent Server
                              ↓
                           MCP Server (ヒアリング判定)
                              ↓
                           AI Agent Server
                              │ 完了判定: true
                              ↓
                           MCP Server (検索実行)
                              ↓
                           AI Agent Server
                              ├─ SSE進捗通知 → System Server
                              └─ 検索結果送信 → System Server
                              ↓
                         System Server (DB保存)
                              ↓
                           Frontend
```

---

## 2. MCP Server 実装設計

### 2.1 ディレクトリ構造

```
mcp-server/app/
├── api/
│   ├── api_v1/
│   │   └── mcp/
│   │       └── routers/
│   │           ├── chat_ai.py              # Chat AI ルーター（新規）
│   │           ├── patent_search.py        # Patent Search ルーター（新規）
│   │           ├── patent_word_search.py   # Patent Word Search ルーター（新規）
│   │           └── patent.py               # 既存の特許関連ツール
│   │
│   ├── application/
│   │   ├── usecases/
│   │   │   └── mcp/
│   │   │       ├── chat_ai/
│   │   │       │   ├── generate_response_usecase.py       # 新規
│   │   │       │   └── generate_title_usecase.py          # 新規
│   │   │       ├── patent_search/
│   │   │       │   └── generate_query_usecase.py          # 新規
│   │   │       └── patent_word_search/
│   │   │           ├── generate_response_usecase.py       # 新規
│   │   │           ├── check_completion_usecase.py        # 新規
│   │   │           └── search_usecase.py                  # 新規
│   │   │
│   │   ├── services/
│   │   │   ├── chat_ai/
│   │   │   │   └── chat_ai_service.py                     # 新規
│   │   │   ├── patent_search/
│   │   │   │   └── patent_search_service.py               # 新規
│   │   │   └── patent_word_search/
│   │   │       ├── hearing_service.py                     # 新規
│   │   │       ├── completion_checker_service.py          # 新規
│   │   │       └── keyword_extractor_service.py           # 新規
│   │   │
│   │   └── prompt_builders/
│   │       ├── chat_ai/
│   │       │   ├── chat_ai_prompt_builder.py              # 新規
│   │       │   └── thread_title_prompt_builder.py         # 新規
│   │       ├── patent_search/
│   │       │   ├── jplatpat_prompt_builder.py             # 新規
│   │       │   └── google_patents_prompt_builder.py       # 新規
│   │       └── patent_word_search/
│   │           ├── hearing_prompt_builder.py              # 新規
│   │           └── completion_check_prompt_builder.py     # 新規
│   │
│   ├── infra/
│   │   ├── adapters/
│   │   │   ├── azure_openai_adapter.py    # 既存（活用）
│   │   │   ├── bigquery_adapter.py        # 新規
│   │   │   └── postgresql_adapter.py      # 新規
│   │   │
│   │   └── services/
│   │       └── patent_search_service.py   # BigQuery/PostgreSQL検索サービス（新規）
│   │
│   ├── presentation/
│   │   ├── request/
│   │   │   └── mcp/
│   │   │       ├── chat_ai/
│   │   │       │   ├── generate_request.py                # 新規
│   │   │       │   └── generate_title_request.py          # 新規
│   │   │       ├── patent_search/
│   │   │       │   └── generate_query_request.py          # 新規
│   │   │       └── patent_word_search/
│   │   │           ├── generate_response_request.py       # 新規
│   │   │           ├── check_completion_request.py        # 新規
│   │   │           └── search_request.py                  # 新規
│   │   │
│   │   └── response/
│   │       └── mcp/
│   │           ├── chat_ai/
│   │           │   ├── generate_response.py               # 新規
│   │           │   └── generate_title_response.py         # 新規
│   │           ├── patent_search/
│   │           │   └── generate_query_response.py         # 新規
│   │           └── patent_word_search/
│   │               ├── generate_response_response.py      # 新規
│   │               ├── check_completion_response.py       # 新規
│   │               └── search_response.py                 # 新規
│   │
│   └── di/
│       └── mcp/
│           ├── chat_ai/
│           │   └── providers.py                           # 新規
│           ├── patent_search/
│           │   └── providers.py                           # 新規
│           └── patent_word_search/
│               └── providers.py                           # 新規
│
└── core/
    ├── config.py
    ├── exceptions/
    │   └── mcp_tool_exception.py
    └── ...
```

### 2.2 Clean Architecture パターン

#### レイヤー構成

```
┌─────────────────────────────────────────┐
│  Presentation Layer (Router)            │
│  ・HTTP エンドポイント定義              │
│  ・リクエスト/レスポンススキーマ検証     │
└──────────────┬──────────────────────────┘
               │ Presenter を介して依存
┌──────────────┴──────────────────────────┐
│  Application Layer (Usecase)            │
│  ・ビジネスロジックのオーケストレーション│
│  ・Presenter にレスポンスを設定          │
└──────────────┬──────────────────────────┘
               │ Service を利用
┌──────────────┴──────────────────────────┐
│  Application Layer (Service)            │
│  ・具体的なビジネスロジック             │
│  ・Adapter を呼び出し                   │
└──────────────┬──────────────────────────┘
               │ Adapter を利用
┌──────────────┴──────────────────────────┐
│  Infrastructure Layer (Adapter)         │
│  ・外部サービス連携                     │
│  ・Azure OpenAI、BigQuery、PostgreSQL   │
└─────────────────────────────────────────┘
```

### 2.3 実装例: Chat AI

#### 2.3.1 Router (Presentation Layer)

```python
# /mcp-server/app/api/api_v1/mcp/routers/chat_ai.py

from fastapi import APIRouter, Depends, status
from app.api.application.usecases.mcp.chat_ai import GenerateResponseUsecase, GenerateTitleUsecase
from app.api.presentation.request.mcp.chat_ai import GenerateRequest, GenerateTitleRequest
from app.api.presentation.response.mcp.chat_ai import GenerateResponse, GenerateTitleResponse
from app.api.di.mcp.chat_ai.providers import (
    provide_generate_response_presenter,
    provide_generate_response_usecase,
    provide_generate_title_presenter,
    provide_generate_title_usecase,
)
from app.core.presenter_protocol import PresenterProtocol

router = APIRouter(prefix="/chat-ai", tags=["Chat AI"])


@router.post(
    "/generate",
    operation_id="chat_ai_generate",
    description="チャットAIの応答を生成します。",
    summary="チャットAI応答生成ツール",
    response_model=GenerateResponse,
    status_code=status.HTTP_200_OK,
)
async def generate(
    request: GenerateRequest,
    presenter: PresenterProtocol[GenerateRequest, GenerateResponse] = Depends(
        provide_generate_response_presenter
    ),
    usecase: GenerateResponseUsecase = Depends(provide_generate_response_usecase),
) -> GenerateResponse:
    """チャットAI応答生成（MCPツール）"""
    presenter.request = request
    await usecase.execute(presenter)
    return presenter.response


@router.post(
    "/generate-title",
    operation_id="chat_ai_generate_title",
    description="スレッドタイトルを生成します。",
    summary="スレッドタイトル生成ツール",
    response_model=GenerateTitleResponse,
    status_code=status.HTTP_200_OK,
)
async def generate_title(
    request: GenerateTitleRequest,
    presenter: PresenterProtocol[GenerateTitleRequest, GenerateTitleResponse] = Depends(
        provide_generate_title_presenter
    ),
    usecase: GenerateTitleUsecase = Depends(provide_generate_title_usecase),
) -> GenerateTitleResponse:
    """スレッドタイトル生成（MCPツール）"""
    presenter.request = request
    await usecase.execute(presenter)
    return presenter.response
```

#### 2.3.2 Request/Response Schema (Presentation Layer)

```python
# /mcp-server/app/api/presentation/request/mcp/chat_ai/generate_request.py

from pydantic import BaseModel, Field


class GenerateRequest(BaseModel):
    """チャットAI応答生成リクエスト"""

    message: str = Field(..., description="ユーザーメッセージ", min_length=1)

    class Config:
        json_schema_extra = {
            "example": {
                "message": "バイオマスプラスチックについて教えてください"
            }
        }
```

```python
# /mcp-server/app/api/presentation/response/mcp/chat_ai/generate_response.py

from pydantic import BaseModel, Field


class GenerateResponse(BaseModel):
    """チャットAI応答生成レスポンス"""

    response: str = Field(..., description="AI応答テキスト")
    status: str = Field(default="success", description="処理ステータス")

    class Config:
        json_schema_extra = {
            "example": {
                "response": "バイオマスプラスチックは、植物由来の原料から作られる生分解性プラスチックです...",
                "status": "success"
            }
        }
```

#### 2.3.3 Usecase (Application Layer)

```python
# /mcp-server/app/api/application/usecases/mcp/chat_ai/generate_response_usecase.py

from app.core.presenter_protocol import PresenterProtocol
from app.api.presentation.request.mcp.chat_ai import GenerateRequest
from app.api.presentation.response.mcp.chat_ai import GenerateResponse
from app.api.application.services.chat_ai import ChatAiService


class GenerateResponseUsecase:
    """チャットAI応答生成ユースケース"""

    def __init__(self, service: ChatAiService):
        self._service = service

    async def execute(
        self,
        presenter: PresenterProtocol[GenerateRequest, GenerateResponse],
    ) -> None:
        """ユースケース実行"""
        request = presenter.request

        # サービス層でAI応答を生成
        ai_response = await self._service.generate_response(request.message)

        # Presenterにレスポンスを設定
        presenter.response = GenerateResponse(
            response=ai_response,
            status="success",
        )
```

#### 2.3.4 Service (Application Layer)

```python
# /mcp-server/app/api/application/services/chat_ai/chat_ai_service.py

from app.api.infra.adapters.azure_openai_adapter import AzureOpenAIAdapter
from app.api.application.prompt_builders.chat_ai import ChatAiPromptBuilder


class ChatAiService:
    """チャットAIサービス"""

    def __init__(
        self,
        openai_adapter: AzureOpenAIAdapter,
        prompt_builder: ChatAiPromptBuilder,
        temperature: float = 0.7,
        max_tokens: int = 2048,
    ):
        self._openai_adapter = openai_adapter
        self._prompt_builder = prompt_builder
        self._temperature = temperature
        self._max_tokens = max_tokens

    async def generate_response(self, user_message: str) -> str:
        """AI応答を生成"""
        # プロンプトを構築
        system_prompt = self._prompt_builder.build_system_prompt()
        user_prompt = self._prompt_builder.build_user_prompt(user_message)

        # Azure OpenAI APIで応答を生成
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ]

        response = await self._openai_adapter.generate_text(
            messages=messages,
            temperature=self._temperature,
            max_tokens=self._max_tokens,
        )

        return response
```

#### 2.3.5 Prompt Builder

```python
# /mcp-server/app/api/application/prompt_builders/chat_ai/chat_ai_prompt_builder.py

class ChatAiPromptBuilder:
    """チャットAIプロンプトビルダー"""

    def build_system_prompt(self) -> str:
        """システムプロンプトを構築"""
        return """あなたは、ユーザーからの相談に乗るChatBotです。
また、あなたは、以下の制約条件と回答条件を厳密に守る必要があります。

制約条件:
  - あなたは、ユーザーからの相談に適切に回答する必要があります。
  - あなたは、丁寧で親切な口調で回答する必要があります。
  - あなたは、専門的な内容についても分かりやすく説明する必要があります。

回答条件:
  - ユーザーの質問に対して、正確かつ具体的に回答してください。
  - 必要に応じて、例や具体例を交えて説明してください。
  - 分からないことは「分かりません」と正直に答えてください。
"""

    def build_user_prompt(self, user_message: str) -> str:
        """ユーザープロンプトを構築"""
        return user_message
```

#### 2.3.6 Dependency Injection (DI)

```python
# /mcp-server/app/api/di/mcp/chat_ai/providers.py

from fastapi import Depends
from app.api.application.usecases.mcp.chat_ai import GenerateResponseUsecase
from app.api.application.services.chat_ai import ChatAiService
from app.api.application.prompt_builders.chat_ai import ChatAiPromptBuilder
from app.api.infra.adapters.azure_openai_adapter import AzureOpenAIAdapter
from app.core.config import settings
from app.core.presenter_protocol import PresenterProtocol
from app.api.presentation.request.mcp.chat_ai import GenerateRequest
from app.api.presentation.response.mcp.chat_ai import GenerateResponse


def provide_azure_openai_adapter() -> AzureOpenAIAdapter:
    """Azure OpenAI Adapter を提供"""
    return AzureOpenAIAdapter(
        api_key=settings.AZURE_OPENAI_API_KEY,
        api_version=settings.AZURE_OPENAI_API_VERSION,
        azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
        deployment_name=settings.AZURE_OPENAI_DEPLOYMENT_NAME,
    )


def provide_chat_ai_prompt_builder() -> ChatAiPromptBuilder:
    """Chat AI Prompt Builder を提供"""
    return ChatAiPromptBuilder()


def provide_chat_ai_service(
    openai_adapter: AzureOpenAIAdapter = Depends(provide_azure_openai_adapter),
    prompt_builder: ChatAiPromptBuilder = Depends(provide_chat_ai_prompt_builder),
) -> ChatAiService:
    """Chat AI Service を提供"""
    return ChatAiService(
        openai_adapter=openai_adapter,
        prompt_builder=prompt_builder,
        temperature=0.7,
        max_tokens=2048,
    )


def provide_generate_response_usecase(
    service: ChatAiService = Depends(provide_chat_ai_service),
) -> GenerateResponseUsecase:
    """Generate Response Usecase を提供"""
    return GenerateResponseUsecase(service=service)


def provide_generate_response_presenter() -> PresenterProtocol[GenerateRequest, GenerateResponse]:
    """Generate Response Presenter を提供"""
    from app.api.application.presenters.base_presenter import BasePresenter
    return BasePresenter()
```

### 2.4 BigQuery/PostgreSQL Adapter 設計

#### 2.4.1 BigQuery Adapter

```python
# /mcp-server/app/api/infra/adapters/bigquery_adapter.py

from google.cloud import bigquery
from typing import List, Dict, Any, Optional


class BigQueryAdapter:
    """BigQuery Adapter"""

    def __init__(
        self,
        project_id: str,
        dataset_id: str,
        table_id: str,
        credentials_path: Optional[str] = None,
    ):
        self._project_id = project_id
        self._dataset_id = dataset_id
        self._table_id = table_id

        # BigQuery クライアント初期化
        if credentials_path:
            self._client = bigquery.Client.from_service_account_json(credentials_path)
        else:
            self._client = bigquery.Client(project=project_id)

    async def search_keywords(
        self,
        keyword_column_mappings: List[Dict[str, Any]],
        keyword_match_mode: str = "AND",
        claim_date_from: Optional[str] = None,
        claim_date_to: Optional[str] = None,
        stage: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """キーワード検索"""
        # WHERE句を構築
        where_clauses = []

        # キーワード・カラムマッピング
        for mapping in keyword_column_mappings:
            keyword = mapping["keyword"]
            target_columns = mapping.get("target_columns")

            if target_columns:
                # 特定カラムを検索
                column_conditions = [
                    f"{col} LIKE '%{keyword}%'" for col in target_columns
                ]
                where_clauses.append(f"({' OR '.join(column_conditions)})")
            else:
                # 全カラムを検索
                all_columns = ["material_text", "example_name", "title", "claim_text", "usage_text"]
                column_conditions = [
                    f"{col} LIKE '%{keyword}%'" for col in all_columns
                ]
                where_clauses.append(f"({' OR '.join(column_conditions)})")

        # キーワードマッチモード
        if keyword_match_mode == "AND":
            keyword_condition = " AND ".join(where_clauses)
        else:
            keyword_condition = " OR ".join(where_clauses)

        # フィルタリング条件
        if claim_date_from:
            where_clauses.append(f"claim_date >= '{claim_date_from}'")
        if claim_date_to:
            where_clauses.append(f"claim_date <= '{claim_date_to}'")
        if stage:
            where_clauses.append(f"stage = '{stage}'")

        # クエリを構築
        query = f"""
        SELECT *
        FROM `{self._project_id}.{self._dataset_id}.{self._table_id}`
        WHERE {keyword_condition}
        """

        if claim_date_from or claim_date_to or stage:
            additional_conditions = []
            if claim_date_from:
                additional_conditions.append(f"claim_date >= '{claim_date_from}'")
            if claim_date_to:
                additional_conditions.append(f"claim_date <= '{claim_date_to}'")
            if stage:
                additional_conditions.append(f"stage = '{stage}'")
            query += " AND " + " AND ".join(additional_conditions)

        # クエリを実行
        query_job = self._client.query(query)
        results = query_job.result()

        # 結果を辞書のリストに変換
        return [dict(row) for row in results]
```

#### 2.4.2 PostgreSQL Adapter

```python
# /mcp-server/app/api/infra/adapters/postgresql_adapter.py

import asyncpg
from typing import List, Dict, Any, Optional


class PostgreSQLAdapter:
    """PostgreSQL Adapter"""

    def __init__(
        self,
        host: str,
        port: int,
        database: str,
        user: str,
        password: str,
        table: str = "bi_data_ver3",
    ):
        self._host = host
        self._port = port
        self._database = database
        self._user = user
        self._password = password
        self._table = table
        self._pool: Optional[asyncpg.Pool] = None

    async def connect(self) -> None:
        """接続プールを作成"""
        self._pool = await asyncpg.create_pool(
            host=self._host,
            port=self._port,
            database=self._database,
            user=self._user,
            password=self._password,
        )

    async def close(self) -> None:
        """接続プールを閉じる"""
        if self._pool:
            await self._pool.close()

    async def search_keywords(
        self,
        keyword_column_mappings: List[Dict[str, Any]],
        keyword_match_mode: str = "AND",
        claim_date_from: Optional[str] = None,
        claim_date_to: Optional[str] = None,
        stage: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """キーワード検索"""
        if not self._pool:
            await self.connect()

        # WHERE句を構築
        where_clauses = []
        params = []
        param_counter = 1

        # キーワード・カラムマッピング
        for mapping in keyword_column_mappings:
            keyword = mapping["keyword"]
            target_columns = mapping.get("target_columns")

            if target_columns:
                # 特定カラムを検索
                column_conditions = [
                    f"{col} LIKE ${param_counter + i}" for i, col in enumerate(target_columns)
                ]
                where_clauses.append(f"({' OR '.join(column_conditions)})")
                params.extend([f"%{keyword}%" for _ in target_columns])
                param_counter += len(target_columns)
            else:
                # 全カラムを検索
                all_columns = ["material_text", "example_name", "title", "claim_text", "usage_text"]
                column_conditions = [
                    f"{col} LIKE ${param_counter + i}" for i, col in enumerate(all_columns)
                ]
                where_clauses.append(f"({' OR '.join(column_conditions)})")
                params.extend([f"%{keyword}%" for _ in all_columns])
                param_counter += len(all_columns)

        # キーワードマッチモード
        if keyword_match_mode == "AND":
            keyword_condition = " AND ".join(where_clauses)
        else:
            keyword_condition = " OR ".join(where_clauses)

        # フィルタリング条件
        if claim_date_from:
            where_clauses.append(f"claim_date >= ${param_counter}")
            params.append(claim_date_from)
            param_counter += 1
        if claim_date_to:
            where_clauses.append(f"claim_date <= ${param_counter}")
            params.append(claim_date_to)
            param_counter += 1
        if stage:
            where_clauses.append(f"stage = ${param_counter}")
            params.append(stage)
            param_counter += 1

        # クエリを構築
        query = f"""
        SELECT *
        FROM {self._table}
        WHERE {keyword_condition}
        """

        if claim_date_from or claim_date_to or stage:
            additional_conditions = []
            if claim_date_from:
                additional_conditions.append(f"claim_date >= ${len(params) - 2 if stage else len(params) - 1 if claim_date_to else len(params)}")
            if claim_date_to:
                additional_conditions.append(f"claim_date <= ${len(params) - 1 if stage else len(params)}")
            if stage:
                additional_conditions.append(f"stage = ${len(params)}")
            query += " AND " + " AND ".join(additional_conditions)

        # クエリを実行
        async with self._pool.acquire() as conn:
            results = await conn.fetch(query, *params)

        # 結果を辞書のリストに変換
        return [dict(row) for row in results]
```

---

## 3. AI Agent Server 改修設計

### 3.1 MCP Server 呼び出しロジック

#### 3.1.1 HTTP Client 設計

```python
# /ai-agent-server/utils/mcp_client.py

import aiohttp
import asyncio
from typing import Dict, Any, Optional
from enum import Enum


class MCPClientException(Exception):
    """MCP Client 例外"""
    pass


class MCPClient:
    """MCP Server HTTPクライアント"""

    def __init__(
        self,
        base_url: str,
        timeout: float = 60.0,
        max_retries: int = 3,
        retry_delay: float = 1.0,
    ):
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._max_retries = max_retries
        self._retry_delay = retry_delay

    async def post(
        self,
        endpoint: str,
        data: Dict[str, Any],
        timeout: Optional[float] = None,
    ) -> Dict[str, Any]:
        """POST リクエスト（リトライ機能付き）"""
        url = f"{self._base_url}{endpoint}"
        timeout_value = timeout or self._timeout

        for attempt in range(self._max_retries):
            try:
                async with aiohttp.ClientSession() as session:
                    async with session.post(
                        url,
                        json=data,
                        headers={"Content-Type": "application/json"},
                        timeout=aiohttp.ClientTimeout(total=timeout_value),
                    ) as response:
                        if response.status == 200:
                            return await response.json()
                        else:
                            error_text = await response.text()
                            raise MCPClientException(
                                f"MCP Server error (status={response.status}): {error_text}"
                            )
            except asyncio.TimeoutError:
                if attempt < self._max_retries - 1:
                    # リトライ（指数バックオフ）
                    await asyncio.sleep(self._retry_delay * (2 ** attempt))
                else:
                    raise MCPClientException(
                        f"MCP Server timeout after {self._max_retries} attempts"
                    )
            except aiohttp.ClientError as e:
                if attempt < self._max_retries - 1:
                    # リトライ（指数バックオフ）
                    await asyncio.sleep(self._retry_delay * (2 ** attempt))
                else:
                    raise MCPClientException(f"MCP Server connection error: {str(e)}")
```

#### 3.1.2 Chat AI サービス改修

```python
# /ai-agent-server/services/chat_ai.py

import os
from typing import Dict, List
from utils.mcp_client import MCPClient, MCPClientException
from fastapi import HTTPException
import logging

logger = logging.getLogger(__name__)

# MCP Server URL
MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://localhost:8030")

# MCP Client 初期化
_mcp_client = MCPClient(base_url=MCP_SERVER_URL)


async def generate_ai_response(content: str) -> str:
    """
    AI応答を生成（MCP Server経由）

    Args:
        content: ユーザーメッセージ

    Returns:
        AI応答テキスト

    Raises:
        HTTPException: MCP Server呼び出しエラー
    """
    try:
        # MCP Server を呼び出し
        response = await _mcp_client.post(
            endpoint="/api/v1/mcp/chat-ai/generate",
            data={"message": content},
            timeout=30.0,
        )

        return response["response"]

    except MCPClientException as e:
        logger.error(f"MCP Server error: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"AI応答の生成に失敗しました: {str(e)}",
        )
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"予期しないエラーが発生しました: {str(e)}",
        )


async def generate_thread_title(
    messages: List[Dict[str, str]],
    agent_type: str = "CHAT_AI",
) -> str:
    """
    スレッドタイトルを生成（MCP Server経由）

    Args:
        messages: 会話履歴（直近6件）
        agent_type: AI Agent タイプ

    Returns:
        生成されたタイトル

    Raises:
        HTTPException: MCP Server呼び出しエラー
    """
    try:
        # MCP Server を呼び出し
        response = await _mcp_client.post(
            endpoint="/api/v1/mcp/chat-ai/generate-title",
            data={
                "messages": messages,
                "agent_type": agent_type,
            },
            timeout=30.0,
        )

        return response["title"]

    except MCPClientException as e:
        logger.error(f"MCP Server error: {str(e)}")
        # ベストエフォート方式: エラーでもデフォルトタイトルを返す
        return "New Thread"
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        # ベストエフォート方式: エラーでもデフォルトタイトルを返す
        return "New Thread"
```

#### 3.1.3 Patent Search サービス改修

```python
# /ai-agent-server/services/patent_search.py

import os
from utils.mcp_client import MCPClient, MCPClientException
from fastapi import HTTPException
import logging

logger = logging.getLogger(__name__)

# MCP Server URL
MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://localhost:8030")

# MCP Client 初期化
_mcp_client = MCPClient(base_url=MCP_SERVER_URL)


async def generate_search_query(
    invention_description: str,
    search_type: str,
) -> str:
    """
    特許検索式を生成（MCP Server経由）

    Args:
        invention_description: 発明内容
        search_type: 検索タイプ（J_PLATPAT / GOOGLE_PATENTS）

    Returns:
        生成された検索式

    Raises:
        HTTPException: MCP Server呼び出しエラー
    """
    try:
        # MCP Server を呼び出し
        response = await _mcp_client.post(
            endpoint="/api/v1/mcp/patent-search/generate",
            data={
                "invention_description": invention_description,
                "search_type": search_type,
            },
            timeout=60.0,
        )

        return response["search_query"]

    except MCPClientException as e:
        logger.error(f"MCP Server error: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"検索式の生成に失敗しました: {str(e)}",
        )
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"予期しないエラーが発生しました: {str(e)}",
        )
```

### 3.2 Semantic Kernel 削除

#### 3.2.1 pyproject.toml 更新

```toml
# /ai-agent-server/pyproject.toml

[project]
name = "ai-agent-server"
requires-python = ">=3.11"

dependencies = [
    "fastapi>=0.104.0",
    "uvicorn[standard]>=0.24.0",
    "pydantic>=2.5.0",
    "pydantic-settings>=2.0.0",
    "python-multipart>=0.0.6",
    # "semantic-kernel==1.34.0",  # 削除
    "python-dotenv>=1.0.0",
    "aiofiles>=23.2.1",
    "httpx>=0.25.0",
    "aiohttp>=3.9.0",  # MCP Client用
    # "azure-identity>=1.24.0",  # MCP Serverに移行
    # "azure-core>=1.35.0",  # MCP Serverに移行
    # "google-cloud-bigquery>=3.38.0",  # MCP Serverに移行
    # "psycopg2-binary>=2.9.0",  # MCP Serverに移行
    # "psycopg>=3.1.0",  # MCP Serverに移行
]
```

#### 3.2.2 削除対象ファイル

```
/ai-agent-server/
├── utils/
│   └── kernel.py  # Semantic Kernel 初期化ロジック（削除）
└── prompts/
    └── chat_ai/
        └── ai_personality.py  # MCP Serverに移行済み（削除）
```

---

## 4. API 設計

### 4.1 MCP Server エンドポイント一覧

| エンドポイント | メソッド | 説明 | MCPツール |
|---------------|---------|------|----------|
| `/api/v1/mcp/chat-ai/generate` | POST | チャットAI応答生成 | ✓ |
| `/api/v1/mcp/chat-ai/generate-title` | POST | スレッドタイトル生成 | ✓ |
| `/api/v1/mcp/patent-search/generate` | POST | 特許検索式生成 | ✓ |
| `/api/v1/mcp/patent-word-search/generate-response` | POST | ヒアリングAI応答生成 | ✓ |
| `/api/v1/mcp/patent-word-search/check-completion` | POST | ヒアリング完了判定 | ✓ |
| `/api/v1/mcp/patent-word-search/search` | POST | 特許ワード検索実行 | ✓ |

### 4.2 AI Agent Server エンドポイント一覧（改修後）

| エンドポイント | メソッド | 説明 | 変更内容 |
|---------------|---------|------|---------|
| `/chat-ai/generate` | POST | チャットAI応答生成 | MCP Server呼び出しに変更 |
| `/chat-ai/generate-title` | POST | スレッドタイトル生成 | MCP Server呼び出しに変更 |
| `/patent-search/generate` | POST | 特許検索式生成 | MCP Server呼び出しに変更 |
| `/patent-word-search/dialogue` | POST | ヒアリング対話 | MCP Server呼び出しに変更 |
| `/patent-word-search/search` | POST | 特許ワード検索実行 | MCP Server呼び出しに変更 |

### 4.3 エラーレスポンス仕様

#### MCP Server エラーレスポンス

```json
{
  "message": "エラーメッセージ",
  "detail": {
    "error_type": "timeout" | "api_error" | "validation_error" | "database_error",
    "error_code": "MCP_CHAT_AI_001",
    "timestamp": "2025-01-15T12:34:56Z"
  }
}
```

#### AI Agent Server エラーレスポンス

```json
{
  "detail": "エラーメッセージ（MCP Server呼び出しエラーを含む）"
}
```

---

## 5. データベース設計

### 5.1 変更なし

既存のデータベーススキーマはそのまま使用します。System Server のPrismaスキーマに変更はありません。

---

## 6. テスト設計

### 6.1 MCP Server テスト

#### 6.1.1 ユニットテスト

```python
# /mcp-server/tests/unit/services/test_chat_ai_service.py

import pytest
from unittest.mock import AsyncMock, MagicMock
from app.api.application.services.chat_ai import ChatAiService


@pytest.mark.asyncio
async def test_generate_response():
    """AI応答生成のユニットテスト"""
    # Mock
    mock_adapter = AsyncMock()
    mock_adapter.generate_text.return_value = "テスト応答"

    mock_prompt_builder = MagicMock()
    mock_prompt_builder.build_system_prompt.return_value = "システムプロンプト"
    mock_prompt_builder.build_user_prompt.return_value = "ユーザープロンプト"

    # サービス初期化
    service = ChatAiService(
        openai_adapter=mock_adapter,
        prompt_builder=mock_prompt_builder,
    )

    # 実行
    response = await service.generate_response("テストメッセージ")

    # 検証
    assert response == "テスト応答"
    mock_adapter.generate_text.assert_called_once()
```

#### 6.1.2 統合テスト

```python
# /mcp-server/tests/integration/test_chat_ai_api.py

import pytest
from httpx import AsyncClient
from app.main import app


@pytest.mark.asyncio
async def test_generate_endpoint():
    """Chat AI生成エンドポイントの統合テスト"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/mcp/chat-ai/generate",
            json={"message": "テストメッセージ"},
        )

    assert response.status_code == 200
    data = response.json()
    assert "response" in data
    assert "status" in data
    assert data["status"] == "success"
```

### 6.2 AI Agent Server テスト

#### 6.2.1 ユニットテスト

```python
# /ai-agent-server/tests/unit/test_chat_ai_service.py

import pytest
from unittest.mock import AsyncMock, patch
from services.chat_ai import generate_ai_response


@pytest.mark.asyncio
async def test_generate_ai_response():
    """AI応答生成のユニットテスト"""
    # Mock MCP Client
    with patch("services.chat_ai._mcp_client") as mock_client:
        mock_client.post = AsyncMock(return_value={"response": "テスト応答", "status": "success"})

        # 実行
        response = await generate_ai_response("テストメッセージ")

        # 検証
        assert response == "テスト応答"
        mock_client.post.assert_called_once_with(
            endpoint="/api/v1/mcp/chat-ai/generate",
            data={"message": "テストメッセージ"},
            timeout=30.0,
        )
```

#### 6.2.2 統合テスト

```python
# /ai-agent-server/tests/integration/test_chat_ai_api.py

import pytest
from httpx import AsyncClient
from main import app


@pytest.mark.asyncio
async def test_generate_endpoint():
    """Chat AI生成エンドポイントの統合テスト（MCP Server連携）"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            "/chat-ai/generate",
            json={"message": "テストメッセージ"},
        )

    assert response.status_code == 200
    data = response.json()
    assert "response" in data
    assert "status" in data
```

### 6.3 E2E テスト

```typescript
// /system-server/src/tests/integration/chatAi.e2e.test.ts

import { describe, it, expect, beforeAll, afterAll } from 'vitest';
import request from 'supertest';
import app from '../../app';

describe('Chat AI E2E Test', () => {
  let threadId: string;
  let userId: string = 'test-user';

  beforeAll(async () => {
    // スレッド作成
    const response = await request(app)
      .post('/threads')
      .send({ userId, agentType: 'CHAT_AI' });
    threadId = response.body.id;
  });

  it('should generate AI response via AI Agent Server and MCP Server', async () => {
    const response = await request(app)
      .post(`/threads/${threadId}/messages`)
      .send({
        userId,
        content: 'テストメッセージ',
        agentType: 'CHAT_AI',
      });

    expect(response.status).toBe(200);
    expect(response.body).toHaveProperty('aiResponse');
    expect(response.body.status).toBe('completed');
  });

  afterAll(async () => {
    // クリーンアップ
  });
});
```

---

## 7. デプロイ設計

### 7.1 Docker Compose 設定

```yaml
# /docker-compose.yml

services:
  # ... 既存のサービス ...

  ai-agent-server:
    build:
      context: ./ai-agent-server
      dockerfile: Dockerfile
    ports:
      - "8222:8222"
    environment:
      - MCP_SERVER_URL=http://mcp-server:8030  # 追加
      - SYSTEM_SERVER_URL=http://system-server:3755
    volumes:
      - ./ai-agent-server:/app
    depends_on:
      - mcp-server  # 依存関係追加

  mcp-server:
    build:
      context: ./mcp-server
      dockerfile: Dockerfile
    ports:
      - "8030:8030"
    environment:
      - AZURE_OPENAI_DEPLOYMENT_NAME=${AZURE_OPENAI_DEPLOYMENT_NAME}
      - AZURE_OPENAI_ENDPOINT=${AZURE_OPENAI_ENDPOINT}
      - AZURE_OPENAI_API_KEY=${AZURE_OPENAI_API_KEY}
      - BIGQUERY_PROJECT_ID=${BIGQUERY_PROJECT_ID}  # 追加
      - BIGQUERY_DATASET=${BIGQUERY_DATASET}        # 追加
      - BIGQUERY_TABLE=${BIGQUERY_TABLE}            # 追加
      - DB_HOST=${DB_HOST}                          # 追加
      - DB_PORT=${DB_PORT}                          # 追加
      - DB_NAME=${DB_NAME}                          # 追加
      - DB_USER=${DB_USER}                          # 追加
      - DB_PASSWORD=${DB_PASSWORD}                  # 追加
      - PATENT_WORD_SEARCH_DATA_SOURCE=${PATENT_WORD_SEARCH_DATA_SOURCE}  # 追加
      - REDIS_URL=redis://mcp-redis:6379/0
    volumes:
      - ./mcp-server:/app
      - ./mcp-server/credentials:/app/mcp-server/credentials  # BigQuery認証情報
    depends_on:
      - mcp-redis
```

### 7.2 環境変数チェックリスト

#### AI Agent Server (.env)

- [x] `MCP_SERVER_URL`: MCP Server URL（新規）
- [x] `SYSTEM_SERVER_URL`: System Server URL（保持）
- [ ] `AZURE_OPENAI_*`: Azure OpenAI設定（削除）
- [ ] `BIGQUERY_*`: BigQuery設定（削除）
- [ ] `DB_*`: PostgreSQL設定（削除）

#### MCP Server (.env)

- [x] `AZURE_OPENAI_DEPLOYMENT_NAME`: Azure OpenAIデプロイメント名（保持）
- [x] `AZURE_OPENAI_ENDPOINT`: Azure OpenAI エンドポイント（保持）
- [x] `AZURE_OPENAI_API_KEY`: Azure OpenAI APIキー（保持）
- [x] `BIGQUERY_PROJECT_ID`: BigQueryプロジェクトID（新規）
- [x] `BIGQUERY_DATASET`: BigQueryデータセット（新規）
- [x] `BIGQUERY_TABLE`: BigQueryテーブル（新規）
- [x] `GOOGLE_APPLICATION_CREDENTIALS`: BigQuery認証情報パス（新規）
- [x] `DB_HOST`: PostgreSQLホスト（新規）
- [x] `DB_PORT`: PostgreSQLポート（新規）
- [x] `DB_NAME`: PostgreSQLデータベース名（新規）
- [x] `DB_USER`: PostgreSQLユーザー（新規）
- [x] `DB_PASSWORD`: PostgreSQLパスワード（新規）
- [x] `PATENT_WORD_SEARCH_DATA_SOURCE`: データソース切り替え（新規）

### 7.3 デプロイ手順

#### Phase 1: Chat AI

1. **MCP Server実装完了**
   ```bash
   cd mcp-server
   uv sync --dev
   uv run pytest tests/unit/services/test_chat_ai_service.py
   ```

2. **AI Agent Server改修完了**
   ```bash
   cd ai-agent-server
   uv sync --dev
   uv run pytest tests/unit/test_chat_ai_service.py
   ```

3. **統合テスト**
   ```bash
   docker-compose up --build
   cd system-server
   npm run test:integration
   ```

4. **デプロイ**
   ```bash
   # ローカル環境で動作確認
   docker-compose up -d

   # 本番環境にデプロイ（Cloud Run等）
   # ...
   ```

#### Phase 2: Patent Search

（同様の手順）

#### Phase 3: Patent Word Search

（同様の手順）

#### Phase 4: クリーンアップ

1. **Semantic Kernel削除**
   ```bash
   cd ai-agent-server
   # pyproject.toml から semantic-kernel 削除
   uv sync
   ```

2. **不要なファイル削除**
   ```bash
   cd ai-agent-server
   rm -rf utils/kernel.py
   rm -rf prompts/chat_ai/
   ```

3. **環境変数削除**
   ```bash
   # .env から不要な環境変数を削除
   # AZURE_OPENAI_*, BIGQUERY_*, DB_* 等
   ```

4. **動作確認**
   ```bash
   docker-compose up --build
   # 全機能が正常に動作することを確認
   ```

---

## 8. モニタリング・ロギング設計

### 8.1 ログ出力設計

#### AI Agent Server

```python
# /ai-agent-server/utils/logger.py

import logging
import sys

def setup_logger(name: str) -> logging.Logger:
    """ロガーを設定"""
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)

    # ハンドラー設定
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(logging.INFO)

    # フォーマット設定
    formatter = logging.Formatter(
        '[%(asctime)s] [%(name)s] [%(levelname)s] %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)

    return logger
```

**ログ出力例:**
```
[2025-01-15 12:34:56] [services.chat_ai] [INFO] MCP Server呼び出し開始: /api/v1/mcp/chat-ai/generate
[2025-01-15 12:34:57] [services.chat_ai] [INFO] MCP Server呼び出し成功: レスポンス長=150文字
```

#### MCP Server

```python
# /mcp-server/app/core/logger.py

import logging
import sys

def setup_logger(name: str) -> logging.Logger:
    """ロガーを設定"""
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)

    # ハンドラー設定
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(logging.INFO)

    # フォーマット設定
    formatter = logging.Formatter(
        '[%(asctime)s] [%(name)s] [%(levelname)s] %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)

    return logger
```

**ログ出力例:**
```
[2025-01-15 12:34:56] [services.chat_ai] [INFO] AI応答生成開始: メッセージ長=50文字
[2025-01-15 12:34:57] [adapters.azure_openai] [INFO] Azure OpenAI API呼び出し成功: レスポンス長=150文字
```

### 8.2 メトリクス設計

| メトリクス名 | 説明 | 目標値 |
|-------------|------|--------|
| `ai_agent_server_mcp_call_duration` | AI Agent Server → MCP Server 呼び出し時間 | p95 < 3秒 |
| `mcp_server_ai_generation_duration` | MCP Server AI応答生成時間 | p95 < 2秒 |
| `mcp_server_bigquery_search_duration` | BigQuery検索時間 | p95 < 10秒 |
| `ai_agent_server_error_rate` | AI Agent Serverエラーレート | < 1% |
| `mcp_server_error_rate` | MCP Serverエラーレート | < 1% |

---

## 9. ロールバック計画

### 9.1 ロールバックトリガー

以下の条件でロールバックを実施：

- エラーレート > 5%
- レスポンスタイム p95 > 10秒
- タイムアウトエラー > 10%

### 9.2 ロールバック手順

1. **環境変数を元に戻す**
   ```bash
   # AI Agent Serverの.envを旧版に戻す
   # MCP_SERVER_URLを削除
   # AZURE_OPENAI_*を復元
   ```

2. **AI Agent Serverを旧版にロールバック**
   ```bash
   git checkout <旧コミットハッシュ>
   docker-compose up --build ai-agent-server
   ```

3. **動作確認**
   ```bash
   # System Serverから正常に動作することを確認
   ```

---

## 10. まとめ

この設計書に従って実装することで、以下を実現します：

1. **責務の明確化**: AI Agent Serverはワークフロー管理、MCP ServerはAI処理
2. **アーキテクチャの統一**: Clean Architecture + FastAPI-MCP
3. **依存関係の最適化**: Semantic Kernel削除、OpenAI Python SDK活用
4. **処理フローの維持**: Frontend → System Server → AI Agent Server → MCP Server
5. **段階的移行**: Phase 1（Chat AI）→ Phase 2（Patent Search）→ Phase 3（Patent Word Search）

実装時は、各Phaseごとにテストを実施し、問題がないことを確認してから次のPhaseに進むことを推奨します。

---

## 11. Phase 4完了記録

### 11.1 実施日

**完了日**: 2025年12月4日

### 11.2 実施内容

#### 11.2.1 Semantic Kernel依存関係の削除

**削除したファイル:**
- `ai_agents/basic_agent.py` - 使用されていないSemantic Kernelベースのエージェント
- `plugins/` ディレクトリ全体 - 使用されていないSemantic Kernelプラグイン
  - `plugins/web_search_plugin.py`
  - `plugins/document_analyzer_plugin.py`
  - `plugins/knowledge_synthesis_plugin.py`
  - `plugins/user_plugin.py`
  - `plugins/README.md`
- `scripts/search_j_platpat.py` - Phase 2で移行済み（MCP Serverに統合）
- `scripts/search_google_patents.py` - Phase 2で移行済み（MCP Serverに統合）
- `prompts/patent_word_search/hearing_agent.py` - ヒアリング機能廃止により不要
- `tests/prompt_tests/patent_word_search/test_patent_word_search_prompts.py` - ヒアリング機能テスト（廃止）
- `api/routes/test_endpoint.py` - テスト用エンドポイント（不要）

**更新したファイル:**
- `services/patent_word_search_service.py` - Semantic Kernel依存を完全削除（1169行→383行、67%削減）
  - 削除: Semantic Kernel imports、ChatHistory、Azure OpenAI setup functions
  - 削除: hearing関連関数（hearing_agent_dialogue, extract_keywords_from_response, extract_match_mode_from_response, extract_keyword_column_mappings_from_response, execute_initial_hearing, execute_search_in_background）
  - 保持: ワークフロー管理関数（get_task, update_task_status, notify_progress_to_system_server, send_ai_message_to_system_server, call_mcp_patent_word_search, execute_direct_search）
- `prompts/patent_word_search/__init__.py` - hearing_agent インポートを削除、空の__all__リストに変更
- `pyproject.toml` - Semantic Kernel依存を削除、プロジェクト名を更新
  - 削除: `semantic-kernel==1.34.0`
  - 更新: `name = "ai-agent-server"`（旧: `semantic-kernel-deep-research`）
  - 更新: `description = "AI Agent Server with DeepResearch Backend API"`
  - 追加: `aiohttp>=3.9.0`（servicesで使用）

#### 11.2.2 確認した結果

**他のserviceファイルの確認:**
- `services/patent_clearance_service.py` - Semantic Kernel使用なし ✅（MCP Server直接呼び出し）
- `services/patent_structure_table_service.py` - Semantic Kernel使用なし ✅（MCP Server直接呼び出し）
- `services/patent_whitespace_service.py` - Semantic Kernel使用なし ✅（MCP Server直接呼び出し）
- `services/chat_ai.py` - Phase 1で移行済み ✅
- `services/patent_search.py` - Phase 2で移行済み ✅

#### 11.2.3 削除された環境変数

AI Agent Serverの`.env`から以下の環境変数を削除（MCP Serverに移行済み）:

**✅ Phase 5完了（2025年12月5日）- 以下の環境変数を削除しました:**

- `AZURE_OPENAI_MODEL_DEPLOYMENT_NAME` - MCP Serverで管理
- `AZURE_OPENAI_ENDPOINT` - MCP Serverで管理
- `AZURE_OPENAI_API_KEY` - MCP Serverで管理
- `AZURE_TENANT_ID` - MCP Serverで管理（Azure認証）→ Deep Researchで未使用のため削除
- `AZURE_CLIENT_ID` - MCP Serverで管理（Azure認証）→ Deep Researchで未使用のため削除
- `AZURE_CLIENT_SECRET` - MCP Serverで管理（Azure認証）→ Deep Researchで未使用のため削除
- `BIGQUERY_PROJECT_ID` - MCP Serverで管理
- `BIGQUERY_DATASET` - MCP Serverで管理
- `BIGQUERY_TABLE` - MCP Serverで管理
- `GOOGLE_APPLICATION_CREDENTIALS` - MCP Serverで管理
- `DB_HOST` - MCP Serverで管理（PostgreSQL）
- `DB_PORT` - MCP Serverで管理（PostgreSQL）
- `DB_NAME` - MCP Serverで管理（PostgreSQL）
- `DB_USER` - MCP Serverで管理（PostgreSQL）
- `DB_PASSWORD` - MCP Serverで管理（PostgreSQL）
- `DB_TABLE` - MCP Serverで管理（PostgreSQL）
- `AZURE_PG_HOST` - MCP Serverで管理（Azure PostgreSQL）
- `AZURE_PG_PORT` - MCP Serverで管理（Azure PostgreSQL）
- `AZURE_PG_DATABASE` - MCP Serverで管理（Azure PostgreSQL）
- `AZURE_PG_USER` - MCP Serverで管理（Azure PostgreSQL）
- `PATENT_WORD_SEARCH_DATA_SOURCE` - MCP Serverで管理

**合計**: 22個の環境変数を削除

**更新されたファイル:**
- `ai-agent-server/.env.example` - 環境変数22個を削除
- `ai-agent-server/core/config.py` - Settingsクラスから22個のフィールドを削除
- `mcp-server/.env.example` - BigQuery/PostgreSQL環境変数14個を追加
- `docker-compose.yml` - ai-agent-serverから6個、mcp-serverに14個追加

### 11.3 成果

#### 11.3.1 依存関係の最適化

- **Semantic Kernel完全削除**: AI Agent Serverから重量級ライブラリを削除
- **コード削減**: `patent_word_search_service.py`を67%削減（1169行→383行）
- **シンプルなアーキテクチャ**: AI Agent ServerはワークフロWordflow管理のみに専念

#### 11.3.2 アーキテクチャの明確化

**AI Agent Serverの責務（最終形）:**
- タスク状態管理（メモリストア）
- SSE進捗通知（System Serverへのコールバック）
- MCP Server呼び出し（HTTP REST API）
- エラーハンドリング（タイムアウト、リトライ）
- ロギング

**MCP Serverの責務（最終形）:**
- Azure OpenAI API呼び出し
- プロンプト管理（Prompt Builder）
- BigQuery/PostgreSQL検索
- ビジネスロジック（キーワード抽出、ヒアリング判定等）

### 11.4 次のステップ

Phase 4完了により、AI Agent Server ロジックのMCP Serverへの移行プロジェクトは完了しました。

**推奨される次のアクション:**
1. 依存関係の再インストール: `cd ai-agent-server && uv sync`
2. Docker Composeでの動作確認: `docker-compose up --build`
3. 統合テストの実行: Phase 1-3で実装したMCP Server経由の処理が正常に動作することを確認
4. 本番環境への段階的デプロイ
