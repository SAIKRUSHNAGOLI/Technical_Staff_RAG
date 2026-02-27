# Services Directory

## 概要

このディレクトリには、AI Agent の実行を管理するサービス層が配置されています。ビジネスロジック、AI Agent の呼び出し、System Server へのコールバックなどを担当します。

## ディレクトリ構造

```bash
services/
├── README.md                            # このファイル
├── chat_ai_service.py                   # チャット AI サービス
├── deep_research_service.py             # Deep Research サービス
├── patent_search_service.py             # 特許検索サービス
├── patent_word_search_service.py        # 特許ワード検索サービス
├── patent_structure_table_service.py    # 特許構成表サービス
└── patent_clearance_service.py          # 特許クリアランスサービス
```

## 主要サービス

### 1. deep_research_service.py - Deep Research サービス

Deep Research の実行を管理します。

**主要関数**:

```python
async def execute_deep_research(
    thread_id: str,
    task_id: str,
    content: str,
    research_type: str,
    system_server_url: str,
) -> dict:
    # 1. Hearing Agent を実行
    hearing_result = await execute_hearing(content)
    await send_progress_to_system_server(system_server_url, thread_id, {
        "phase": "hearing",
        "status": "completed",
        "message": hearing_result,
    })

    # 2. Research Agent を実行（3 ラウンド）
    for round in range(1, 4):
        research_result = await execute_research(hearing_result, round)
        await send_progress_to_system_server(system_server_url, thread_id, {
            "phase": "research",
            "round": round,
            "status": "completed",
            "result": research_result,
        })

    # 3. Quality Agent を実行
    quality_result = await evaluate_quality(research_result)
    await send_progress_to_system_server(system_server_url, thread_id, {
        "phase": "quality",
        "status": "completed",
        "score": quality_result["score"],
    })

    # 4. Instruction Agent を実行（最終レポート生成）
    final_report = await generate_final_report(research_result)
    await send_progress_to_system_server(system_server_url, thread_id, {
        "phase": "instruction",
        "status": "completed",
        "report": final_report,
    })

    return {"status": "completed", "report": final_report}
```

---

### 2. patent_word_search_service.py - 特許ワード検索サービス

BigQuery から特許データを検索します。

**主要関数**:

```python
async def execute_direct_search(
    thread_id: str,
    task_id: str,
    keywords: list[str],
    keyword_match_mode: str,
) -> dict:
    # BigQuery で検索
    results = await search_patents_from_bigquery(
        keywords=keywords,
        match_mode=keyword_match_mode,
    )

    return {
        "task_id": task_id,
        "search_results": results,
        "total_count": len(results),
    }
```

---

### 3. patent_structure_table_service.py - 特許構成表サービス

MCP Server を使用して PDF から請求項を抽出します。

**主要関数**:

```python
async def execute_structure_table_extraction(
    thread_id: str,
    task_id: str,
    pdf_content: str,
    filename: str,
) -> dict:
    # MCP Server に請求項抽出をリクエスト
    result = await call_mcp_server_claim_extract(
        pdf_content=pdf_content,
        filename=filename,
    )

    return {
        "task_id": task_id,
        "patent_number": result["patent_number"],
        "title": result["title"],
        "claims": result["claims"],
    }
```

---

### 4. patent_clearance_service.py - 特許クリアランスサービス

MCP Server を使用して一致可能性分析を行います。

**主要関数**:

```python
async def execute_clearance_analysis(
    thread_id: str,
    task_id: str,
    invention_claims: str,
    target_patent_numbers: list[str],
) -> dict:
    # MCP Server に特許クリアランス分析をリクエスト
    result = await call_mcp_server_clearance(
        invention_claims=invention_claims,
        target_patent_numbers=target_patent_numbers,
    )

    return {
        "task_id": task_id,
        "analysis_results": result["items"],
    }
```

## System Server へのコールバック

サービス層は処理の進行状況を System Server に送信します。

```python
import httpx

async def send_progress_to_system_server(
    system_server_url: str,
    thread_id: str,
    progress: dict,
) -> None:
    async with httpx.AsyncClient() as client:
        await client.post(
            f"{system_server_url}/deep-research/{thread_id}/progress",
            json=progress,
        )
```

## MCP Server 連携

Patent Structure Table と Patent Clearance では MCP Server を呼び出します。

```python
import httpx

async def call_mcp_server_claim_extract(
    pdf_content: str,
    filename: str,
) -> dict:
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{MCP_SERVER_URL}/api/api_v1/mcp/patent/claim_extract",
            json={
                "pdf_content": pdf_content,
                "filename": filename,
            },
        )
        return response.json()
```

## ベストプラクティス

### 1. 非同期処理

すべてのサービス関数は `async` で実装:

```python
async def execute_deep_research(...) -> dict:
    # ...
```

### 2. エラーハンドリング

エラーは適切にハンドリングし、System Server に通知:

```python
try:
    result = await execute_research(...)
except Exception as e:
    await send_progress_to_system_server(system_server_url, thread_id, {
        "phase": "research",
        "status": "error",
        "error": str(e),
    })
    raise
```

### 3. ログ出力

処理の進行状況をログ出力:

```python
logger.info(f"[Deep Research] Started for thread {thread_id}")
logger.info(f"[Deep Research] Hearing completed")
logger.info(f"[Deep Research] Research round {round} completed")
```

## 関連ドキュメント

- [AI Agents](../ai_agents/README.md)
- [プロンプト](../prompts/README.md)
- [スキーマ定義](../scheme/README.md)
