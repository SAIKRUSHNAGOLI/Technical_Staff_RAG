# App Types Directory

## 概要

このディレクトリには、アプリケーション内部で使用する型定義が配置されています。

**注意**: API リクエスト/レスポンスのスキーマ定義は `/scheme` ディレクトリに配置してください。

## 型定義の役割

- アプリケーション内部の型定義
- サービス層、AI Agent 層で使用する型
- Pydantic スキーマ以外の型定義

## 型定義例

```python
# app_types/deep_research_types.py
from typing import TypedDict, Literal

class DeepResearchProgress(TypedDict):
    phase: Literal["hearing", "research", "quality", "instruction"]
    status: Literal["in_progress", "completed", "error"]
    message: str
    timestamp: str

class ResearchResult(TypedDict):
    round: int
    content: str
    sources: list[str]
```

## 関連ドキュメント

- [スキーマ定義](../scheme/README.md) - API リクエスト/レスポンススキーマはこちら
- [サービス層](../services/README.md)
