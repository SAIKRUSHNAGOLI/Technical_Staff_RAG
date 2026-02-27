# Req / Res スキーマ定義 (Pydantic Models)

## 概要

このディレクトリは、AI Agent Server の API リクエスト/レスポンスのスキーマ定義を管理します。

## ディレクトリ構成

```bash
scheme/
├── req/           # リクエストスキーマ
│   ├── __init__.py
│   ├── chat_request.py
│   ├── research_request.py
│   ├── deep_research_request.py
│   ├── hearing_dialogue_request.py
│   └── patent_search_request.py
└── res/           # レスポンススキーマ
    ├── __init__.py
    ├── health_response.py
    ├── chat_response.py
    ├── research_response.py
    ├── deep_research_response.py
    ├── hearing_dialogue_response.py
    └── patent_search_response.py
```

## 使用方法

### リクエストスキーマのインポート

```python
from scheme.req import (
    ChatRequest,
    ResearchRequest,
    DeepResearchRequest,
    HearingDialogueRequest,
    PatentSearchRequest,
)
```

### レスポンススキーマのインポート

```python
from scheme.res import (
    HealthResponse,
    ChatResponse,
    ChatHistoryResponse,
    ResearchResponse,
    DeepResearchResponse,
    HearingDialogueResponse,
    PatentSearchResponse,
)
```

### エンドポイントでの使用例

```python
from fastapi import APIRouter
from scheme.req import ChatRequest
from scheme.res import ChatResponse

router = APIRouter()

@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    # 処理...
    return ChatResponse(response="...", status="success")
```

## スキーマ一覧

### リクエストスキーマ (req/)

| ファイル名                    | クラス名                 | 説明                         |
| ----------------------------- | ------------------------ | ---------------------------- |
| `chat_request.py`             | `ChatRequest`            | チャット対話リクエスト       |
| `research_request.py`         | `ResearchRequest`        | 研究/調査リクエスト          |
| `deep_research_request.py`    | `DeepResearchRequest`    | Deep Research 実行リクエスト |
| `hearing_dialogue_request.py` | `HearingDialogueRequest` | ヒアリング対話リクエスト     |
| `patent_search_request.py`    | `PatentSearchRequest`    | 特許検索式生成リクエスト     |

### レスポンススキーマ (res/)

| ファイル名                     | クラス名                              | 説明                                   |
| ------------------------------ | ------------------------------------- | -------------------------------------- |
| `health_response.py`           | `HealthResponse`                      | ヘルスチェックレスポンス               |
| `chat_response.py`             | `ChatResponse`, `ChatHistoryResponse` | チャット対話レスポンス、履歴レスポンス |
| `research_response.py`         | `ResearchResponse`                    | 研究/調査レスポンス                    |
| `deep_research_response.py`    | `DeepResearchResponse`                | Deep Research 実行レスポンス           |
| `hearing_dialogue_response.py` | `HearingDialogueResponse`             | ヒアリング対話レスポンス               |
| `patent_search_response.py`    | `PatentSearchResponse`                | 特許検索式生成レスポンス               |

## 設計原則

1. **単一責任**: 各スキーマファイルは 1 つの機能に関連するスキーマのみを定義
2. **明確な命名**: ファイル名とクラス名は対応関係が明確
3. **型安全性**: Pydantic Model を使用して型チェックとバリデーションを実現
4. **再利用性**: スキーマを集約することで、複数のエンドポイントから再利用可能
5. **保守性**: スキーマ定義が一箇所に集約されているため、変更管理が容易

## 追加方法

新しいスキーマを追加する場合:

1. `req/` または `res/` ディレクトリに新しいファイルを作成
2. Pydantic Model を定義
3. 対応する `__init__.py` にインポートとエクスポートを追加

例:

```python
# scheme/req/new_request.py
from pydantic import BaseModel

class NewRequest(BaseModel):
    """新しいリクエストスキーマ"""
    field1: str
    field2: int
```

```python
# scheme/req/__init__.py
from .new_request import NewRequest

__all__ = [
    # ... existing exports
    "NewRequest",
]
```
