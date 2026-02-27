# Azure AI Search データソース分離 設計書（PDF優先・画像解析対応）

## 1. 概要

### 1.1 目的

特許クリアランス機能とホワイトスペース探索機能で、異なる Azure AI Search インデックスと Azure Blob Storage コンテナを使用できるようにすることで、各機能の要件に最適化されたデータソースを提供します。また、**PDF を主要データソースとして採用し、Vision API による画像解析機能を実装**することで、より豊富な情報をインデックスに投入します。

### 1.2 背景

現在、特許クリアランス（`patent_clearance`）とホワイトスペース探索（`whitespace_search`）は、同じ Azure AI Search インデックス（`AZURE_SEARCH_INDEX_NAME`）と Azure Blob Storage コンテナを使用しています。しかし、以下の課題があります：

1. **データセットの違い**:
   - クリアランス: 高品質・詳細なメタデータが必要（構成要件、**画像解析結果**など）
   - ホワイトスペース: 大量のデータ・ベクトル検索に特化

2. **更新頻度の違い**:
   - クリアランス: 定期的なデータ更新
   - ホワイトスペース: より頻繁なデータ追加

3. **検索要件の違い**:
   - クリアランス: 特許番号での直接検索（精度重視）
   - ホワイトスペース: ベクトル検索（類似度重視、最大 1000 件）

4. **データソースの制約**:
   - 従来: XML のみ対応（メタデータ中心、画像情報は参照のみ）
   - 新規: **PDF 優先**（画像・図面を含む完全な情報、Vision API で解析可能）

### 1.3 主な機能

- 環境変数の用途別設定（クリアランス用、ホワイトスペース用）
- DI 層でのアダプター分離
- Azure AI Search インデックスの分離（`patents-clearance-index`, `patents-whitespace-index`）
- Azure Blob Storage コンテナの分離（`clearance-patents`, `whitespace-patents`）
- **PDF を主要データソースとして採用**（XML はフォールバック）
- **PDF 内画像解析機能**（化学式、図面、表の抽出・構造化）
- **Vision API 統合**（Azure OpenAI GPT-4o with Vision）

### 1.4 処理フロー概要

```
[MCP Server 起動]
    ↓
[Settings 読み込み]
    ├─ AZURE_SEARCH_CLEARANCE_INDEX_NAME
    ├─ AZURE_SEARCH_WHITESPACE_INDEX_NAME
    ├─ AZURE_STORAGE_CLEARANCE_CONTAINER_NAME
    └─ AZURE_STORAGE_WHITESPACE_CONTAINER_NAME
    ↓
[DI 層初期化]
    ├─ provide_azure_ai_search_adapter_for_clearance()
    │   └─ AzureAISearchAdapter(index_name=clearance_index)
    └─ provide_azure_ai_search_adapter_for_whitespace()
        └─ AzureAISearchAdapter(index_name=whitespace_index)
    ↓
[Repository 層]
    ├─ ClearanceRepository → clearance用アダプター
    ├─ WhitespaceClearanceRepository → whitespace用アダプター
    └─ WhitespaceSearchRepository → whitespace用アダプター
```

### 1.5 PDF データ投入フロー概要（新規）

```
[PDF ファイル]
    ↓
[Blob Storage: v2/pdfs/]
    ↓
[PDFパーサー]
    ├─ テキスト抽出層（PyMuPDF → OCR → Vision API）
    │   └─ patent_number, title, summary, claims, claims_detail
    └─ 画像解析層（Vision API）
        ├─ 化学式抽出・構造化
        ├─ 図面解析・説明文生成
        └─ 表構造化・JSON化
    ↓
[統合データ]
    ├─ テキストデータ
    └─ 画像解析結果（image_analysis_results）
    ↓
[Embedding 生成（Azure OpenAI）]
    └─ content_vector (1536次元)
    ↓
[Azure AI Search インデックス]
    └─ 基本情報 + 画像解析結果 + ベクトル
```

---

## 2. アーキテクチャ設計

### 2.1 システム構成

```
┌─────────────────────────────────────────────────────────┐
│                  MCP Server (Port 8030)                  │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  [Settings Layer]                                        │
│    - AZURE_SEARCH_CLEARANCE_INDEX_NAME                  │
│    - AZURE_SEARCH_WHITESPACE_INDEX_NAME                 │
│    - AZURE_STORAGE_CLEARANCE_CONTAINER_NAME             │
│    - AZURE_STORAGE_WHITESPACE_CONTAINER_NAME            │
│                                                          │
│  [DI Layer]                                              │
│    - provide_azure_ai_search_adapter_for_clearance()   │
│    - provide_azure_ai_search_adapter_for_whitespace()  │
│                                                          │
│  [Repository Layer]                                      │
│    - ClearanceRepository (clearance用アダプター)        │
│    - WhitespaceClearanceRepository (whitespace用)       │
│    - WhitespaceSearchRepository (whitespace用)          │
│                                                          │
│  [Adapter Layer]                                         │
│    - AzureAISearchAdapter (clearance用)                 │
│    - AzureAISearchAdapter (whitespace用)                │
│                                                          │
└─────────────────────────────────────────────────────────┘
           │                           │
           ↓                           ↓
┌──────────────────────┐    ┌──────────────────────┐
│ Azure AI Search      │    │ Azure AI Search      │
│ clearance-index      │    │ whitespace-index     │
└──────────────────────┘    └──────────────────────┘
           │                           │
           ↓                           ↓
┌──────────────────────┐    ┌──────────────────────┐
│ Azure Blob Storage   │    │ Azure Blob Storage   │
│ clearance-patents    │    │ whitespace-patents   │
└──────────────────────┘    └──────────────────────┘
```

### 2.2 設計原則

1. **DI パターン**: 依存性注入で用途別アダプターを提供
2. **環境変数による設定分離**: インデックス名・コンテナ名を環境変数で管理
3. **後方互換性**: 既存の共通環境変数も維持（段階的移行可能）
4. **関数型プログラミング**: サービス層は関数型で実装
5. **疎結合**: Repository 層はアダプターの具体実装に依存しない

---

## 3. システムフロー

### 3.1 全体フロー

```
[MCP Server 起動]
    ↓
[config.py: Settings 読み込み]
    ├─ AZURE_SEARCH_CLEARANCE_INDEX_NAME
    ├─ AZURE_SEARCH_WHITESPACE_INDEX_NAME
    ├─ AZURE_STORAGE_CLEARANCE_CONTAINER_NAME
    └─ AZURE_STORAGE_WHITESPACE_CONTAINER_NAME
    ↓
[infra_di.py: DI 層初期化]
    ├─ provide_azure_ai_search_adapter_for_clearance()
    │   └─ AzureAISearchAdapter(
    │         endpoint=AZURE_SEARCH_ENDPOINT,
    │         api_key=AZURE_SEARCH_API_KEY,
    │         index_name=AZURE_SEARCH_CLEARANCE_INDEX_NAME
    │      )
    │
    └─ provide_azure_ai_search_adapter_for_whitespace()
        └─ AzureAISearchAdapter(
              endpoint=AZURE_SEARCH_ENDPOINT,
              api_key=AZURE_SEARCH_API_KEY,
              index_name=AZURE_SEARCH_WHITESPACE_INDEX_NAME
           )
    ↓
[clearance_di.py / whitespace_*_di.py: Repository 層初期化]
    ├─ ClearanceRepository(search_adapter=clearance_adapter)
    ├─ WhitespaceClearanceRepository(search_adapter=whitespace_adapter)
    └─ WhitespaceSearchRepository(search_adapter=whitespace_adapter)
```

### 3.2 詳細シーケンス

#### クリアランス検索フロー

```
[User] → [Frontend] → [System Server] → [AI Agent Server] → [MCP Server]
                                                                   ↓
                                                    [ClearanceRepository]
                                                                   ↓
                                        [AzureAISearchAdapter (clearance用)]
                                                                   ↓
                                        [Azure AI Search: patents-clearance-index]
                                                                   ↓
                                                      特許データ取得
                                                      (patent_number, claims_detail, claim_images)
```

#### ホワイトスペース検索フロー

```
[User] → [Frontend] → [System Server] → [AI Agent Server] → [MCP Server]
                                                                   ↓
                                                  [WhitespaceSearchRepository]
                                                                   ↓
                                       [AzureAISearchAdapter (whitespace用)]
                                                                   ↓
                                       [Azure AI Search: patents-whitespace-index]
                                                                   ↓
                                                      ベクトル検索実行
                                                      (content_vector, 最大1000件)
```

---

## 4. シーケンス図

### 4.1 MCP Server 起動時の初期化シーケンス

```mermaid
sequenceDiagram
    participant Main as main.py
    participant Config as config.py (Settings)
    participant DIInfra as infra_di.py
    participant DIClearance as clearance_di.py
    participant DIWhitespace as whitespace_search_di.py
    participant Adapter as AzureAISearchAdapter

    Main->>Config: Settings読み込み
    Config-->>Main: AZURE_SEARCH_CLEARANCE_INDEX_NAME<br/>AZURE_SEARCH_WHITESPACE_INDEX_NAME

    Main->>DIInfra: provide_azure_ai_search_adapter_for_clearance()
    DIInfra->>Config: settings.AZURE_SEARCH_CLEARANCE_INDEX_NAME
    Config-->>DIInfra: "patents-clearance-index"
    DIInfra->>Adapter: AzureAISearchAdapter(index_name="patents-clearance-index")
    Adapter-->>DIInfra: clearance_adapter
    DIInfra-->>Main: clearance_adapter

    Main->>DIInfra: provide_azure_ai_search_adapter_for_whitespace()
    DIInfra->>Config: settings.AZURE_SEARCH_WHITESPACE_INDEX_NAME
    Config-->>DIInfra: "patents-whitespace-index"
    DIInfra->>Adapter: AzureAISearchAdapter(index_name="patents-whitespace-index")
    Adapter-->>DIInfra: whitespace_adapter
    DIInfra-->>Main: whitespace_adapter

    Main->>DIClearance: provide_repository(search_adapter=clearance_adapter)
    DIClearance-->>Main: ClearanceRepository

    Main->>DIWhitespace: provide_repository(search_adapter=whitespace_adapter)
    DIWhitespace-->>Main: WhitespaceSearchRepository
```

### 4.2 クリアランス検索シーケンス

```mermaid
sequenceDiagram
    participant AIAgent as AI Agent Server
    participant MCP as MCP Server
    participant Repo as ClearanceRepository
    participant Adapter as AzureAISearchAdapter<br/>(clearance用)
    participant Search as Azure AI Search<br/>(clearance-index)

    AIAgent->>MCP: POST /mcp/patent/clearance
    MCP->>Repo: analyze_clearance(...)
    Repo->>Repo: _fetch_target_patents()
    loop 各特許番号
        Repo->>Adapter: search_by_patent_number(patent_number)
        Adapter->>Search: filter: patent_number eq 'JP2024-123456'
        Search-->>Adapter: document (claims_detail, claim_images含む)
        Adapter-->>Repo: PatentClearanceData
    end
    Repo-->>MCP: ClearanceResult
    MCP-->>AIAgent: JSON response
```

### 4.3 ホワイトスペース検索シーケンス

```mermaid
sequenceDiagram
    participant AIAgent as AI Agent Server
    participant MCP as MCP Server
    participant Repo as WhitespaceSearchRepository
    participant OpenAI as AzureOpenAIAdapter
    participant Adapter as AzureAISearchAdapter<br/>(whitespace用)
    participant Search as Azure AI Search<br/>(whitespace-index)

    AIAgent->>MCP: POST /mcp/patent/whitespace-search
    MCP->>Repo: search_similar_patents(combined_claims)
    Repo->>OpenAI: create_embedding(combined_claims)
    OpenAI-->>Repo: query_vector (1536次元)
    Repo->>Adapter: vector_search(query_vector, top=1000)
    Adapter->>Search: ベクトル検索 (content_vector)
    Search-->>Adapter: 類似特許リスト (最大1000件)
    Adapter-->>Repo: search_results
    Repo-->>MCP: WhitespaceSearchEntity
    MCP-->>AIAgent: JSON response
```

---

## 5. 環境変数設計

### 5.1 新規環境変数

**MCP Server `.env` ファイル**:

```bash
# Azure AI Search config - 共通（既存）
AZURE_SEARCH_ENDPOINT=https://your-search-service.search.windows.net
AZURE_SEARCH_API_KEY=your-search-api-key

# Azure AI Search config - インデックス名（用途別）【新規】
AZURE_SEARCH_CLEARANCE_INDEX_NAME=patents-clearance-index
AZURE_SEARCH_WHITESPACE_INDEX_NAME=patents-whitespace-index

# Azure Blob Storage config - コンテナ名（用途別）【新規】
AZURE_STORAGE_CLEARANCE_CONTAINER_NAME=clearance-patents
AZURE_STORAGE_WHITESPACE_CONTAINER_NAME=whitespace-patents

# Azure Blob Storage config - 共通（既存）
AZURE_STORAGE_CONNECTION_STRING=DefaultEndpointsProtocol=https;AccountName=...
```

### 5.2 Settings 実装

**ファイル**: `mcp-server/app/core/config.py`

```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Azure AI Search config - 共通
    AZURE_SEARCH_ENDPOINT: str | None = None
    AZURE_SEARCH_API_KEY: str | None = None

    # Azure AI Search config - インデックス名（用途別）【新規】
    AZURE_SEARCH_CLEARANCE_INDEX_NAME: str = "patents-clearance-index"
    AZURE_SEARCH_WHITESPACE_INDEX_NAME: str = "patents-whitespace-index"

    # Azure AI Search config - デフォルトインデックス（後方互換性のため残す）
    AZURE_SEARCH_INDEX_NAME: str | None = None

    # Azure Blob Storage config - コンテナ名（用途別）【新規】
    AZURE_STORAGE_CLEARANCE_CONTAINER_NAME: str = "clearance-patents"
    AZURE_STORAGE_WHITESPACE_CONTAINER_NAME: str = "whitespace-patents"

    # Azure Blob Storage config - 共通
    AZURE_STORAGE_CONNECTION_STRING: str | None = None
    AZURE_STORAGE_CONTAINER_NAME: str = "patent-xml"  # デフォルト（後方互換性）

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

settings = Settings()
```

---

## 6. DI 層設計

### 6.1 infra_di.py の実装

**ファイル**: `mcp-server/app/api/di/infra_di.py`

```python
from app.api.infra.adapters.azure_ai_search_adapter import AzureAISearchAdapter
from app.core.config import settings

def provide_azure_ai_search_adapter() -> AzureAISearchAdapter:
    """
    Azure AI Searchアダプターを提供する（デフォルト）

    ※後方互換性のため残す

    Returns:
        Azure AI Searchアダプター
    """
    return AzureAISearchAdapter()


def provide_azure_ai_search_adapter_for_clearance() -> AzureAISearchAdapter:
    """
    クリアランス用 Azure AI Searchアダプターを提供する

    Returns:
        クリアランス用 Azure AI Searchアダプター
    """
    return AzureAISearchAdapter(
        endpoint=settings.AZURE_SEARCH_ENDPOINT,
        api_key=settings.AZURE_SEARCH_API_KEY,
        index_name=settings.AZURE_SEARCH_CLEARANCE_INDEX_NAME,
    )


def provide_azure_ai_search_adapter_for_whitespace() -> AzureAISearchAdapter:
    """
    ホワイトスペース探索用 Azure AI Searchアダプターを提供する

    Returns:
        ホワイトスペース探索用 Azure AI Searchアダプター
    """
    return AzureAISearchAdapter(
        endpoint=settings.AZURE_SEARCH_ENDPOINT,
        api_key=settings.AZURE_SEARCH_API_KEY,
        index_name=settings.AZURE_SEARCH_WHITESPACE_INDEX_NAME,
    )
```

### 6.2 clearance_di.py の更新

**ファイル**: `mcp-server/app/api/di/mcp/patent/clearance_di.py`

**変更前**:

```python
from app.api.di.infra_di import provide_azure_ai_search_adapter

def provide_repository(
    analysis_service: PatentAnalysisService = Depends(provide_patent_analysis_service),
    search_adapter: AzureAISearchAdapter = Depends(provide_azure_ai_search_adapter),  # ← 共通
    image_service: PatentImageService = Depends(provide_patent_image_service),
    cache_service: PatentCacheService | None = Depends(provide_patent_cache_service),
) -> ClearanceRepositoryProtocol:
    return ClearanceRepository(
        analysis_service=analysis_service,
        search_adapter=search_adapter,
        image_service=image_service,
        cache_service=cache_service,
    )
```

**変更後**:

```python
from app.api.di.infra_di import provide_azure_ai_search_adapter_for_clearance  # ← 変更

def provide_repository(
    analysis_service: PatentAnalysisService = Depends(provide_patent_analysis_service),
    search_adapter: AzureAISearchAdapter = Depends(provide_azure_ai_search_adapter_for_clearance),  # ← 変更
    image_service: PatentImageService = Depends(provide_patent_image_service),
    cache_service: PatentCacheService | None = Depends(provide_patent_cache_service),
) -> ClearanceRepositoryProtocol:
    return ClearanceRepository(
        analysis_service=analysis_service,
        search_adapter=search_adapter,
        image_service=image_service,
        cache_service=cache_service,
    )
```

### 6.3 whitespace_search_di.py の更新

**ファイル**: `mcp-server/app/api/di/mcp/patent/whitespace_search_di.py`

**変更前**:

```python
from app.api.di.infra_di import provide_azure_ai_search_adapter

def provide_repository(
    openai_adapter: AzureOpenAIAdapter = Depends(provide_azure_openai_adapter),
    search_adapter: AzureAISearchAdapter = Depends(provide_azure_ai_search_adapter),  # ← 共通
) -> WhitespaceSearchRepositoryProtocol:
    return WhitespaceSearchRepository(
        openai_adapter=openai_adapter,
        search_adapter=search_adapter,
    )
```

**変更後**:

```python
from app.api.di.infra_di import provide_azure_ai_search_adapter_for_whitespace  # ← 変更

def provide_repository(
    openai_adapter: AzureOpenAIAdapter = Depends(provide_azure_openai_adapter),
    search_adapter: AzureAISearchAdapter = Depends(provide_azure_ai_search_adapter_for_whitespace),  # ← 変更
) -> WhitespaceSearchRepositoryProtocol:
    return WhitespaceSearchRepository(
        openai_adapter=openai_adapter,
        search_adapter=search_adapter,
    )
```

### 6.4 whitespace_clearance_di.py の更新

**ファイル**: `mcp-server/app/api/di/mcp/patent/whitespace_clearance_di.py`

**変更前**:

```python
from app.api.di.infra_di import provide_azure_ai_search_adapter

def provide_repository(
    analysis_service: PatentAnalysisService = Depends(provide_patent_analysis_service),
    search_adapter: AzureAISearchAdapter = Depends(provide_azure_ai_search_adapter),  # ← 共通
    image_service: PatentImageService = Depends(provide_patent_image_service),
    cache_service: PatentCacheService | None = Depends(provide_patent_cache_service),
) -> WhitespaceClearanceRepositoryProtocol:
    return WhitespaceClearanceRepository(
        analysis_service=analysis_service,
        search_adapter=search_adapter,
        image_service=image_service,
        cache_service=cache_service,
    )
```

**変更後**:

```python
from app.api.di.infra_di import provide_azure_ai_search_adapter_for_whitespace  # ← 変更

def provide_repository(
    analysis_service: PatentAnalysisService = Depends(provide_patent_analysis_service),
    search_adapter: AzureAISearchAdapter = Depends(provide_azure_ai_search_adapter_for_whitespace),  # ← 変更
    image_service: PatentImageService = Depends(provide_patent_image_service),
    cache_service: PatentCacheService | None = Depends(provide_patent_cache_service),
) -> WhitespaceClearanceRepositoryProtocol:
    return WhitespaceClearanceRepository(
        analysis_service=analysis_service,
        search_adapter=search_adapter,
        image_service=image_service,
        cache_service=cache_service,
    )
```

---

## 7. Azure インフラ設計

### 7.1 Azure AI Search インデックス設計

#### 7.1.1 クリアランス用インデックス (`patents-clearance-index`)

**インデックス名**: `patents-clearance-index`

**フィールド**:

```python
SearchIndex(
    name="patents-clearance-index",
    fields=[
        # 基本情報
        SearchField(name="id", type=String, key=True),
        SearchField(name="patent_number", type=String, searchable=True, filterable=True),
        SearchField(name="patent_code", type=String, searchable=True, filterable=True),
        SearchField(name="title", type=String, searchable=True),
        SearchField(name="summary", type=String, searchable=True),
        SearchField(name="claims", type=String, searchable=True),

        # メタデータ（詳細）
        SearchField(name="applicant", type=String, searchable=True),
        SearchField(name="inventor", type=String, searchable=True),
        SearchField(name="application_date", type=DateTimeOffset, filterable=True),
        SearchField(name="publication_date", type=DateTimeOffset, filterable=True),
        SearchField(name="registration_date", type=DateTimeOffset, filterable=True),
        SearchField(name="kind_code", type=String, filterable=True),

        # 請求項詳細（Complex型配列）
        ComplexField(name="claims_detail", collection=True, fields=[
            SimpleField(name="claim_number", type=Int32),
            SearchField(name="claim_text", type=String, searchable=True),
            SimpleField(name="claim_type", type=String),
            SimpleField(name="dependent_claim_numbers", type=Collection(Int32)),

            # 構成要件（Complex型配列）
            ComplexField(name="claim_items", collection=True, fields=[
                SimpleField(name="item_number", type=String),
                SearchField(name="description", type=String, searchable=True),
                SimpleField(name="reference_numbers", type=Collection(String)),
            ]),
        ]),

        # 画像参照（Complex型配列、XML用）
        ComplexField(name="claim_images", collection=True, fields=[
            SimpleField(name="claim_number", type=Int32),
            SimpleField(name="filename", type=String),
            SimpleField(name="category", type=String),
            SimpleField(name="blob_path", type=String),
            SimpleField(name="reference_tag", type=String),
        ]),

        # 画像解析結果（Complex型配列、PDF用・新規）
        ComplexField(name="image_analysis_results", collection=True, fields=[
            SimpleField(name="image_type", type=String),  # "chemical_formula" / "diagram" / "table"
            SearchField(name="extracted_text", type=String, searchable=True),  # 抽出テキスト（検索可能）
            SimpleField(name="structured_data", type=String),  # JSON文字列
            SimpleField(name="page_number", type=Int32),  # ページ番号
            SimpleField(name="claim_number", type=Int32),  # 関連請求項番号
        ]),

        # データソース情報（新規）
        SimpleField(name="data_source", type=String, filterable=True),  # "pdf" / "xml"
        SimpleField(name="extraction_method", type=String),  # "text_embedded" / "ocr" / "vision_api"
        SimpleField(name="has_image_analysis", type=Boolean, filterable=True),  # 画像解析実施フラグ

        # ベクトル検索フィールド
        SearchField(
            name="content_vector",
            type=Collection(Single),
            searchable=True,
            vector_search_dimensions=1536,
            vector_search_profile_name="vector-profile",
        ),
    ],
    vector_search=VectorSearch(
        algorithms=[
            HnswAlgorithmConfiguration(
                name="hnsw-algorithm",
                parameters=HnswParameters(
                    metric="cosine",
                    m=4,
                    ef_construction=400,
                    ef_search=500,
                ),
            ),
        ],
        profiles=[
            VectorSearchProfile(
                name="vector-profile",
                algorithm_configuration_name="hnsw-algorithm",
            ),
        ],
    ),
)
```

**特徴**:
- 詳細メタデータ（applicant, inventor, dates）
- 請求項詳細（claims_detail）
- 構成要件（claim_items）
- 画像参照（claim_images）
- ベクトル検索対応（content_vector, 1536次元）

#### 7.1.2 ホワイトスペース用インデックス (`patents-whitespace-index`)

**インデックス名**: `patents-whitespace-index`

**フィールド**:

```python
SearchIndex(
    name="patents-whitespace-index",
    fields=[
        # 基本情報
        SearchField(name="id", type=String, key=True),
        SearchField(name="patent_number", type=String, searchable=True, filterable=True),
        SearchField(name="patent_code", type=String, searchable=True, filterable=True),
        SearchField(name="title", type=String, searchable=True),
        SearchField(name="summary", type=String, searchable=True),
        SearchField(name="claims", type=String, searchable=True),

        # ベクトル検索フィールド（ホワイトスペース特化）
        SearchField(
            name="content_vector",
            type=Collection(Single),
            searchable=True,
            vector_search_dimensions=1536,
            vector_search_profile_name="vector-profile-optimized",
        ),
    ],
    vector_search=VectorSearch(
        algorithms=[
            HnswAlgorithmConfiguration(
                name="hnsw-algorithm-optimized",
                parameters=HnswParameters(
                    metric="cosine",
                    m=4,
                    ef_construction=400,  # ベクトル検索特化
                    ef_search=500,        # 検索精度向上
                ),
            ),
        ],
        profiles=[
            VectorSearchProfile(
                name="vector-profile-optimized",
                algorithm_configuration_name="hnsw-algorithm-optimized",
            ),
        ],
    ),
)
```

**特徴**:
- 基本情報のみ（軽量）
- ベクトル検索に特化
- 大量データ対応（最大100万件）

### 7.2 Azure Blob Storage コンテナ設計

#### 7.2.1 クリアランス用コンテナ (`clearance-patents`)

**コンテナ名**: `clearance-patents`

**パス構造**（**PDF 優先**）:
```
clearance-patents/
├── v2/
│   ├── pdfs/                    【主要データソース】
│   │   ├── JP2024123456A.pdf
│   │   ├── JP2023987654B1.pdf
│   │   └── ...
│   └── xmls/                    【フォールバック】
│       ├── JP2024123456A.xml
│       ├── JP2023987654B1.xml
│       └── ...
```

**アクセス制御**: Private

**データ**:
- **PDF**: 特許公報PDFファイル（画像・図面含む完全な情報）
- **XML**: J-PlatPat ST96形式XMLファイル（PDF利用不可時のフォールバック）

#### 7.2.2 ホワイトスペース用コンテナ (`whitespace-patents`)

**コンテナ名**: `whitespace-patents`

**パス構造**（**PDF 優先**）:
```
whitespace-patents/
├── v2/
│   ├── pdfs/                    【主要データソース】
│   │   ├── JP2024123456A.pdf
│   │   ├── JP2023987654B1.pdf
│   │   └── ...
│   └── xmls/                    【フォールバック】
│       ├── JP2024123456A.xml
│       ├── JP2023987654B1.xml
│       └── ...
```

**アクセス制御**: Private

**データ**:
- **PDF**: 特許公報PDFファイル（ベクトル検索用）
- **XML**: J-PlatPat ST96形式XMLファイル（PDF利用不可時のフォールバック）

---

## 8. PDFパーサー・画像解析設計

### 8.1 PDFテキスト抽出アーキテクチャ

#### 8.1.1 3層フォールバックシステム

PDF からテキストを抽出する際、以下の3層フォールバックシステムを採用します:

```
[PDFファイル]
    ↓
[Layer 1: PyMuPDF (fitz)]
    ├─ 成功 → テキスト抽出完了 (extraction_method: "text_embedded")
    └─ 失敗（埋め込みテキストなし）
        ↓
[Layer 2: Tesseract OCR (600dpi)]
    ├─ 成功 → OCRテキスト抽出完了 (extraction_method: "ocr")
    └─ 失敗（OCR精度低）
        ↓
[Layer 3: Vision API (Azure OpenAI GPT-4o)]
    └─ 成功 → Vision APIテキスト抽出完了 (extraction_method: "vision_api")
```

#### 8.1.2 実装クラス: PatentPdfTextParser

```python
from typing import Literal

class PatentPdfTextParser:
    """
    PDF テキスト抽出統合パーサー

    3層フォールバック方式:
    1. PyMuPDF (fitz) - 埋め込みテキスト抽出
    2. Tesseract OCR - 画像からOCR
    3. Vision API - AIによる高精度テキスト抽出
    """

    def __init__(
        self,
        tesseract_path: str | None = None,
        vision_api_client: AzureOpenAIAdapter | None = None,
    ):
        self.tesseract_path = tesseract_path
        self.vision_api_client = vision_api_client

    async def extract_text_from_pdf(
        self,
        pdf_content: bytes,
        patent_number: str,
    ) -> tuple[str, Literal["text_embedded", "ocr", "vision_api"]]:
        """
        PDFからテキストを抽出（3層フォールバック）

        Args:
            pdf_content: PDFファイルのバイナリデータ
            patent_number: 特許番号（ログ用）

        Returns:
            (抽出テキスト, 抽出方法)
        """
        # Layer 1: PyMuPDF
        text = self._extract_with_pymupdf(pdf_content)
        if text and self._is_text_valid(text):
            logger.info(f"{patent_number}: Extracted with PyMuPDF")
            return text, "text_embedded"

        # Layer 2: Tesseract OCR
        text = await self._extract_with_ocr(pdf_content)
        if text and self._is_text_valid(text):
            logger.info(f"{patent_number}: Extracted with Tesseract OCR")
            return text, "ocr"

        # Layer 3: Vision API
        text = await self._extract_with_vision_api(pdf_content)
        logger.info(f"{patent_number}: Extracted with Vision API")
        return text, "vision_api"

    def _extract_with_pymupdf(self, pdf_content: bytes) -> str:
        """PyMuPDF (fitz) でテキスト抽出"""
        import fitz  # PyMuPDF

        doc = fitz.open(stream=pdf_content, filetype="pdf")
        text = ""
        for page in doc:
            text += page.get_text()
        doc.close()
        return text.strip()

    async def _extract_with_ocr(self, pdf_content: bytes) -> str:
        """Tesseract OCR でテキスト抽出（600dpi）"""
        import pytesseract
        from pdf2image import convert_from_bytes

        # PDFを画像に変換（600dpi）
        images = convert_from_bytes(pdf_content, dpi=600)

        # OCR実行
        text = ""
        for image in images:
            text += pytesseract.image_to_string(image, lang="jpn")

        return text.strip()

    async def _extract_with_vision_api(self, pdf_content: bytes) -> str:
        """Vision API でテキスト抽出"""
        from pdf2image import convert_from_bytes
        import base64

        # PDFを画像に変換
        images = convert_from_bytes(pdf_content, dpi=300)

        # Vision API でテキスト抽出
        text = ""
        for idx, image in enumerate(images):
            # 画像をBase64エンコード
            buffered = BytesIO()
            image.save(buffered, format="PNG")
            image_base64 = base64.b64encode(buffered.getvalue()).decode()

            # Vision API 呼び出し
            prompt = """
            この特許PDF画像からテキストを抽出してください。
            - タイトル、要約、請求項を正確に抽出
            - 化学式や参照符号も保持
            """

            response = await self.vision_api_client.analyze_image(
                image_base64=image_base64,
                prompt=prompt,
            )

            text += response + "\n\n"

        return text.strip()

    def _is_text_valid(self, text: str) -> bool:
        """抽出テキストの妥当性チェック"""
        # 最低文字数チェック
        if len(text) < 100:
            return False

        # 日本語文字の割合チェック
        japanese_chars = sum(1 for c in text if '\u3040' <= c <= '\u30ff' or '\u4e00' <= c <= '\u9faf')
        if japanese_chars / len(text) < 0.3:
            return False

        return True
```

### 8.2 画像解析アーキテクチャ

#### 8.2.1 画像解析対象

PDFから抽出した画像を以下の3カテゴリに分類して解析します:

1. **化学式 (Chemical Formula)**:
   - SMILES表記への変換
   - テキスト説明文の生成
   - 構造化データ（JSON）

2. **図面 (Diagram)**:
   - 参照符号の抽出
   - 技術的特徴の説明文生成
   - 構造化データ（JSON）

3. **表 (Table)**:
   - 表構造の認識
   - JSON形式への変換
   - 行・列の構造を保持

#### 8.2.2 実装クラス: PatentPdfImageAnalyzer

```python
from typing import Literal
from pydantic import BaseModel

class ChemicalFormula(BaseModel):
    """化学式データ"""
    smiles: str | None  # SMILES表記
    description: str    # テキスト説明
    page_number: int
    claim_number: int | None

class DiagramDescription(BaseModel):
    """図面解析データ"""
    reference_numbers: list[str]  # 参照符号リスト
    description: str              # 技術的特徴の説明
    page_number: int
    claim_number: int | None

class StructuredTable(BaseModel):
    """表データ"""
    headers: list[str]           # ヘッダー行
    rows: list[list[str]]        # データ行
    description: str             # 表の説明
    page_number: int
    claim_number: int | None

class PatentPdfImageAnalyzer:
    """
    PDF画像解析統合クラス

    Vision API (Azure OpenAI GPT-4o with Vision) を使用して、
    PDF内の画像（化学式、図面、表）を解析・構造化する
    """

    def __init__(self, vision_api_client: AzureOpenAIAdapter):
        self.vision_api_client = vision_api_client

    async def extract_images_from_pdf(
        self,
        pdf_content: bytes,
    ) -> list[tuple[bytes, int]]:
        """
        PDFから画像を抽出

        Args:
            pdf_content: PDFファイルのバイナリデータ

        Returns:
            [(画像バイナリ, ページ番号), ...]
        """
        import fitz  # PyMuPDF

        doc = fitz.open(stream=pdf_content, filetype="pdf")
        images = []

        for page_number, page in enumerate(doc, start=1):
            # ページ内の画像を抽出
            image_list = page.get_images(full=True)

            for img_index, img in enumerate(image_list):
                xref = img[0]
                base_image = doc.extract_image(xref)
                image_bytes = base_image["image"]
                images.append((image_bytes, page_number))

        doc.close()
        return images

    async def analyze_chemical_formula(
        self,
        image: bytes,
        page_number: int,
        claim_number: int | None = None,
    ) -> ChemicalFormula:
        """
        化学式を解析

        Args:
            image: 画像バイナリ
            page_number: ページ番号
            claim_number: 関連請求項番号

        Returns:
            化学式データ
        """
        import base64

        # 画像をBase64エンコード
        image_base64 = base64.b64encode(image).decode()

        # Vision API プロンプト
        prompt = """
        この画像に含まれる化学式を解析してください。

        以下のJSON形式で出力してください:
        {
            "smiles": "SMILES表記（可能な場合）",
            "description": "化学式のテキスト説明（例: ポリエチレンテレフタレート、炭素数6のアルコールなど）"
        }
        """

        # Vision API 呼び出し
        response = await self.vision_api_client.analyze_image(
            image_base64=image_base64,
            prompt=prompt,
        )

        # JSONパース
        result = json.loads(response)

        return ChemicalFormula(
            smiles=result.get("smiles"),
            description=result["description"],
            page_number=page_number,
            claim_number=claim_number,
        )

    async def analyze_diagram(
        self,
        image: bytes,
        page_number: int,
        claim_number: int | None = None,
    ) -> DiagramDescription:
        """
        図面を解析

        Args:
            image: 画像バイナリ
            page_number: ページ番号
            claim_number: 関連請求項番号

        Returns:
            図面解析データ
        """
        import base64

        # 画像をBase64エンコード
        image_base64 = base64.b64encode(image).decode()

        # Vision API プロンプト
        prompt = """
        この特許図面を解析してください。

        以下のJSON形式で出力してください:
        {
            "reference_numbers": ["10", "20", "30"],  // 参照符号リスト
            "description": "図面の技術的特徴の説明（例: 装置10は、ベース20とカバー30から構成される）"
        }
        """

        # Vision API 呼び出し
        response = await self.vision_api_client.analyze_image(
            image_base64=image_base64,
            prompt=prompt,
        )

        # JSONパース
        result = json.loads(response)

        return DiagramDescription(
            reference_numbers=result["reference_numbers"],
            description=result["description"],
            page_number=page_number,
            claim_number=claim_number,
        )

    async def analyze_table(
        self,
        image: bytes,
        page_number: int,
        claim_number: int | None = None,
    ) -> StructuredTable:
        """
        表を解析

        Args:
            image: 画像バイナリ
            page_number: ページ番号
            claim_number: 関連請求項番号

        Returns:
            表データ
        """
        import base64

        # 画像をBase64エンコード
        image_base64 = base64.b64encode(image).decode()

        # Vision API プロンプト
        prompt = """
        この表を解析してください。

        以下のJSON形式で出力してください:
        {
            "headers": ["カラム1", "カラム2", "カラム3"],
            "rows": [
                ["値1-1", "値1-2", "値1-3"],
                ["値2-1", "値2-2", "値2-3"]
            ],
            "description": "表の説明（例: 実施例1〜3の物性値）"
        }
        """

        # Vision API 呼び出し
        response = await self.vision_api_client.analyze_image(
            image_base64=image_base64,
            prompt=prompt,
        )

        # JSONパース
        result = json.loads(response)

        return StructuredTable(
            headers=result["headers"],
            rows=result["rows"],
            description=result["description"],
            page_number=page_number,
            claim_number=claim_number,
        )

class ImageClassifier:
    """
    画像分類器（化学式/図面/表を判定）
    """

    def __init__(self, vision_api_client: AzureOpenAIAdapter):
        self.vision_api_client = vision_api_client

    async def classify_image(
        self,
        image: bytes,
    ) -> Literal["chemical_formula", "diagram", "table", "other"]:
        """
        画像を分類

        Args:
            image: 画像バイナリ

        Returns:
            画像タイプ
        """
        import base64

        # 画像をBase64エンコード
        image_base64 = base64.b64encode(image).decode()

        # Vision API プロンプト
        prompt = """
        この画像のタイプを判定してください。

        以下のいずれかで回答してください:
        - "chemical_formula": 化学式が含まれる
        - "diagram": 図面・イラスト
        - "table": 表・テーブル
        - "other": その他
        """

        # Vision API 呼び出し
        response = await self.vision_api_client.analyze_image(
            image_base64=image_base64,
            prompt=prompt,
        )

        # レスポンスから画像タイプを抽出
        response = response.strip().strip('"')
        if response in ["chemical_formula", "diagram", "table", "other"]:
            return response

        return "other"
```

### 8.3 統合PDFパーサー

#### 8.3.1 PatentPdfParser クラス

```python
class PatentPdfParser:
    """
    特許PDF統合パーサー

    以下の機能を統合:
    1. テキスト抽出（3層フォールバック）
    2. 画像解析（化学式、図面、表）
    3. データ統合（Azure AI Search インデックス形式）
    """

    def __init__(
        self,
        text_parser: PatentPdfTextParser,
        image_analyzer: PatentPdfImageAnalyzer,
        image_classifier: ImageClassifier,
    ):
        self.text_parser = text_parser
        self.image_analyzer = image_analyzer
        self.image_classifier = image_classifier

    async def parse_patent_pdf(
        self,
        pdf_content: bytes,
        patent_number: str,
    ) -> dict:
        """
        特許PDFを解析して Azure AI Search インデックス形式のデータを生成

        Args:
            pdf_content: PDFファイルのバイナリデータ
            patent_number: 特許番号

        Returns:
            インデックス投入用データ
        """
        # 1. テキスト抽出
        full_text, extraction_method = await self.text_parser.extract_text_from_pdf(
            pdf_content=pdf_content,
            patent_number=patent_number,
        )

        # 2. テキストから基本情報を抽出（タイトル、要約、請求項など）
        structured_data = self._extract_structured_data_from_text(full_text)

        # 3. 画像抽出
        images = await self.image_analyzer.extract_images_from_pdf(pdf_content)

        # 4. 画像解析
        image_analysis_results = []
        for image, page_number in images:
            # 画像を分類
            image_type = await self.image_classifier.classify_image(image)

            if image_type == "chemical_formula":
                # 化学式解析
                result = await self.image_analyzer.analyze_chemical_formula(
                    image=image,
                    page_number=page_number,
                )
                image_analysis_results.append({
                    "image_type": "chemical_formula",
                    "extracted_text": result.description,
                    "structured_data": json.dumps({"smiles": result.smiles}),
                    "page_number": result.page_number,
                    "claim_number": result.claim_number,
                })

            elif image_type == "diagram":
                # 図面解析
                result = await self.image_analyzer.analyze_diagram(
                    image=image,
                    page_number=page_number,
                )
                image_analysis_results.append({
                    "image_type": "diagram",
                    "extracted_text": result.description,
                    "structured_data": json.dumps({"reference_numbers": result.reference_numbers}),
                    "page_number": result.page_number,
                    "claim_number": result.claim_number,
                })

            elif image_type == "table":
                # 表解析
                result = await self.image_analyzer.analyze_table(
                    image=image,
                    page_number=page_number,
                )
                image_analysis_results.append({
                    "image_type": "table",
                    "extracted_text": result.description,
                    "structured_data": json.dumps({"headers": result.headers, "rows": result.rows}),
                    "page_number": result.page_number,
                    "claim_number": result.claim_number,
                })

        # 5. データ統合
        return {
            "id": f"{patent_number}",
            "patent_number": patent_number,
            "title": structured_data["title"],
            "summary": structured_data["summary"],
            "claims": structured_data["claims"],
            "claims_detail": structured_data["claims_detail"],

            # データソース情報
            "data_source": "pdf",
            "extraction_method": extraction_method,
            "has_image_analysis": len(image_analysis_results) > 0,

            # 画像解析結果
            "image_analysis_results": image_analysis_results,
        }

    def _extract_structured_data_from_text(self, text: str) -> dict:
        """
        抽出テキストから構造化データを生成

        Args:
            text: 抽出テキスト

        Returns:
            構造化データ（title, summary, claims, claims_detail）
        """
        # 実装省略（正規表現やAI解析でタイトル・要約・請求項を抽出）
        return {
            "title": "...",
            "summary": "...",
            "claims": "...",
            "claims_detail": [...],
        }
```

### 8.4 データフロー

```
[特許PDFファイル]
    ↓
[PatentPdfParser.parse_patent_pdf()]
    ↓
┌─────────────────────────────────────────────┐
│ 並行処理                                      │
│                                             │
│  [テキスト抽出]          [画像抽出]          │
│   PatentPdfTextParser   PatentPdfImageAnalyzer│
│         ↓                      ↓             │
│   PyMuPDF → OCR →       画像分類              │
│   Vision API            ↓                   │
│         ↓          化学式 / 図面 / 表        │
│   extraction_method    ↓                    │
│   ("text_embedded",    Vision API解析       │
│    "ocr",              ↓                    │
│    "vision_api")       structured_data       │
│                        (JSON)                │
└─────────────────────────────────────────────┘
    ↓
[統合データ生成]
    ├─ 基本情報（title, summary, claims, claims_detail）
    ├─ データソース情報（data_source="pdf", extraction_method, has_image_analysis）
    └─ 画像解析結果（image_analysis_results[]）
    ↓
[Embedding 生成（Azure OpenAI）]
    └─ content_vector (1536次元)
    ↓
[Azure AI Search インデックス投入]
```

### 8.5 コスト管理

#### 8.5.1 Vision API コスト見積もり

**Azure OpenAI GPT-4o with Vision 料金**:
- 入力トークン: $0.0025 / 1K tokens
- 出力トークン: $0.010 / 1K tokens
- 画像: 1画像あたり約 1000-2000 tokens

**推定コスト**（1特許あたり）:
- 画像数: 平均 10 枚
- 入力トークン: 10 画像 × 1500 tokens = 15,000 tokens → $0.0375
- 出力トークン: 10 画像 × 200 tokens = 2,000 tokens → $0.020
- **合計: 約 $0.06 / 特許**

**年間コスト見積もり**:
- 投入特許数: 10,000 件
- **年間コスト: $600**

#### 8.5.2 コスト削減策

1. **選択的解析**:
   - クリアランス用: 全画像解析
   - ホワイトスペース用: 画像解析スキップ（ベクトル検索のみ）

2. **バッチ処理**:
   - 複数画像を1リクエストにまとめる

3. **キャッシュ活用**:
   - 同一画像の解析結果をキャッシュ

---

## 9. データ投入設計

### 9.1 データ投入スクリプト（PDF優先版）

以下のスクリプトは、ドキュメント上の記載に基づく想定実装です（実際のスクリプトは未存在）。

#### 9.1.1 Blob Storageアップロードスクリプト

**スクリプト名**: `upload_patents_to_blob.py`

**用途**: ローカル/S3/GCS/Google Drive から Azure Blob Storage にPDF/XMLファイルをアップロード（**PDF優先**）

**実装例**:

```python
import os
from azure.storage.blob import BlobServiceClient
from app.core.config import settings

def upload_patents_to_blob(
    pdf_source_path: str | None,      # PDFファイルディレクトリ（優先）
    xml_source_path: str | None,      # XMLファイルディレクトリ（フォールバック）
    container_name: str,               # "clearance-patents" or "whitespace-patents"
):
    """
    特許PDF/XMLファイルをAzure Blob Storageにアップロード（PDF優先）

    Args:
        pdf_source_path: ローカルのPDFファイルディレクトリ
        xml_source_path: ローカルのXMLファイルディレクトリ
        container_name: アップロード先コンテナ名
    """
    blob_service_client = BlobServiceClient.from_connection_string(
        settings.AZURE_STORAGE_CONNECTION_STRING
    )
    container_client = blob_service_client.get_container_client(container_name)

    # コンテナが存在しない場合は作成
    if not container_client.exists():
        container_client.create_container()

    # PDFファイルをアップロード（優先）
    if pdf_source_path and os.path.exists(pdf_source_path):
        for filename in os.listdir(pdf_source_path):
            if filename.endswith(".pdf"):
                blob_path = f"v2/pdfs/{filename}"
                blob_client = container_client.get_blob_client(blob_path)

                with open(os.path.join(pdf_source_path, filename), "rb") as data:
                    blob_client.upload_blob(data, overwrite=True)

                print(f"[PDF] Uploaded: {blob_path}")

    # XMLファイルをアップロード（フォールバック）
    if xml_source_path and os.path.exists(xml_source_path):
        for filename in os.listdir(xml_source_path):
            if filename.endswith(".xml"):
                blob_path = f"v2/xmls/{filename}"
                blob_client = container_client.get_blob_client(blob_path)

                with open(os.path.join(xml_source_path, filename), "rb") as data:
                    blob_client.upload_blob(data, overwrite=True)

                print(f"[XML] Uploaded: {blob_path}")

# 使用例
# クリアランス用
upload_patents_to_blob(
    pdf_source_path="./data/clearance_patents/pdfs",
    xml_source_path="./data/clearance_patents/xmls",
    container_name=settings.AZURE_STORAGE_CLEARANCE_CONTAINER_NAME,
)

# ホワイトスペース用
upload_patents_to_blob(
    pdf_source_path="./data/whitespace_patents/pdfs",
    xml_source_path="./data/whitespace_patents/xmls",
    container_name=settings.AZURE_STORAGE_WHITESPACE_CONTAINER_NAME,
)
```

#### 9.1.2 インデックス投入スクリプト（PDF優先版）

**スクリプト名**: `batch_ingest_job_pdf_first.py`

**用途**: Azure Blob Storage の PDF/XML ファイルをパースして Azure AI Search インデックスに投入（**PDF優先**）

**実装例**:

```python
from azure.storage.blob import BlobServiceClient
from azure.search.documents import SearchClient
from azure.core.credentials import AzureKeyCredential
from app.core.config import settings
from app.api.infra.services.patent_pdf_parser import PatentPdfParser  # Section 8で定義
import xml.etree.ElementTree as ET

def batch_ingest_patents_to_search_pdf_first(
    container_name: str,  # "clearance-patents" or "whitespace-patents"
    index_name: str,      # "patents-clearance-index" or "patents-whitespace-index"
    enable_image_analysis: bool = True,  # 画像解析を実行するか
):
    """
    Azure Blob StorageのPDF/XMLファイルをAzure AI Searchインデックスに投入（PDF優先）

    Args:
        container_name: Blob Storageコンテナ名
        index_name: Azure AI Searchインデックス名
        enable_image_analysis: 画像解析を実行するか（クリアランス: True, ホワイトスペース: False）
    """
    # Blob Storage クライアント
    blob_service_client = BlobServiceClient.from_connection_string(
        settings.AZURE_STORAGE_CONNECTION_STRING
    )
    container_client = blob_service_client.get_container_client(container_name)

    # Search クライアント
    search_client = SearchClient(
        endpoint=settings.AZURE_SEARCH_ENDPOINT,
        index_name=index_name,
        credential=AzureKeyCredential(settings.AZURE_SEARCH_API_KEY),
    )

    # PDFパーサー初期化
    pdf_parser = PatentPdfParser(...)  # Section 8で定義したクラス

    # PDFファイルリストを取得
    pdf_blobs = {
        blob.name.split("/")[-1].replace(".pdf", ""): blob
        for blob in container_client.list_blobs(name_starts_with="v2/pdfs/")
        if blob.name.endswith(".pdf")
    }

    # XMLファイルリストを取得
    xml_blobs = {
        blob.name.split("/")[-1].replace(".xml", ""): blob
        for blob in container_client.list_blobs(name_starts_with="v2/xmls/")
        if blob.name.endswith(".xml")
    }

    # 全特許番号リストを取得
    all_patent_numbers = set(pdf_blobs.keys()) | set(xml_blobs.keys())

    for patent_number in all_patent_numbers:
        try:
            patent_data = None

            # 1. PDFを優先的に処理
            if patent_number in pdf_blobs:
                print(f"[PDF] Processing: {patent_number}")

                # PDFをダウンロード
                pdf_blob = pdf_blobs[patent_number]
                blob_client = container_client.get_blob_client(pdf_blob.name)
                pdf_content = blob_client.download_blob().readall()

                # PDFをパース（テキスト抽出 + 画像解析）
                patent_data = await pdf_parser.parse_patent_pdf(
                    pdf_content=pdf_content,
                    patent_number=patent_number,
                    enable_image_analysis=enable_image_analysis,
                )

            # 2. PDFがない場合はXMLをフォールバック
            elif patent_number in xml_blobs:
                print(f"[XML] Processing: {patent_number}")

                # XMLをダウンロード
                xml_blob = xml_blobs[patent_number]
                blob_client = container_client.get_blob_client(xml_blob.name)
                xml_content = blob_client.download_blob().readall()

                # XMLをパース
                root = ET.fromstring(xml_content)
                patent_data = parse_patent_xml(root)

                # データソース情報を追加
                patent_data["data_source"] = "xml"
                patent_data["extraction_method"] = "xml_parsing"
                patent_data["has_image_analysis"] = False
                patent_data["image_analysis_results"] = []

            else:
                print(f"[WARN] No PDF or XML found for: {patent_number}")
                continue

            # Embeddingを生成（Azure OpenAI API）
            patent_data["content_vector"] = create_embedding(
                f"{patent_data['title']} {patent_data['summary']} {patent_data['claims']}"
            )

            # インデックスに投入
            search_client.upload_documents([patent_data])

            print(f"✅ Ingested: {patent_number} (data_source: {patent_data['data_source']})")

        except Exception as e:
            print(f"❌ Error processing {patent_number}: {e}")
            continue

def parse_patent_xml(root: ET.Element) -> dict:
    """
    J-PlatPat ST96形式のXMLをパース

    Args:
        root: XMLルート要素

    Returns:
        特許データ辞書
    """
    # XMLパース実装（省略）
    # claims_detail, claim_items, claim_images などを抽出
    return {
        "id": "...",
        "patent_number": "...",
        "title": "...",
        "summary": "...",
        "claims": "...",
        "claims_detail": [...],
        "claim_images": [...],  # XMLからの画像参照（Blob Storage パス）
        # ...
    }

# 使用例
# クリアランス用インデックスに投入（画像解析あり）
batch_ingest_patents_to_search_pdf_first(
    container_name=settings.AZURE_STORAGE_CLEARANCE_CONTAINER_NAME,
    index_name=settings.AZURE_SEARCH_CLEARANCE_INDEX_NAME,
    enable_image_analysis=True,  # クリアランス: 画像解析実行
)

# ホワイトスペース用インデックスに投入（画像解析なし）
batch_ingest_patents_to_search_pdf_first(
    container_name=settings.AZURE_STORAGE_WHITESPACE_CONTAINER_NAME,
    index_name=settings.AZURE_SEARCH_WHITESPACE_INDEX_NAME,
    enable_image_analysis=False,  # ホワイトスペース: 画像解析スキップ（コスト削減）
)
```

---

## 10. エラーハンドリング

### 10.1 環境変数エラー

**エラー**: インデックス名が設定されていない

```python
# config.py
if not settings.AZURE_SEARCH_CLEARANCE_INDEX_NAME:
    raise ValueError("AZURE_SEARCH_CLEARANCE_INDEX_NAME is not set")
if not settings.AZURE_SEARCH_WHITESPACE_INDEX_NAME:
    raise ValueError("AZURE_SEARCH_WHITESPACE_INDEX_NAME is not set")
```

### 10.2 Azure AI Search接続エラー

**エラー**: インデックスが存在しない

```python
# AzureAISearchAdapter
try:
    search_client = SearchClient(...)
except Exception as e:
    logger.error(f"Failed to connect to Azure AI Search: {e}")
    raise ConnectionError("Azure AI Search is unavailable")
```

### 10.3 データ投入エラー

**エラー**: PDF/XMLパースエラー

```python
# PDFパースエラー
try:
    patent_data = await pdf_parser.parse_patent_pdf(pdf_content, patent_number)
except Exception as e:
    logger.error(f"Failed to parse PDF: {e}")
    # フォールバック: XMLを試行
    if patent_number in xml_blobs:
        logger.info(f"Falling back to XML for: {patent_number}")
        # XMLパース処理へ
    else:
        continue  # スキップして次のファイルへ

# XMLパースエラー
try:
    root = ET.fromstring(xml_content)
except ET.ParseError as e:
    logger.error(f"Failed to parse XML: {e}")
    continue  # スキップして次のファイルへ
```

### 10.4 Vision API エラー

**エラー**: Vision API 呼び出しエラー（レート制限、タイムアウトなど）

```python
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=10),
)
async def analyze_image_with_retry(image: bytes, prompt: str):
    """
    Vision API 呼び出し（リトライ機能付き）
    """
    try:
        response = await vision_api_client.analyze_image(
            image_base64=base64.b64encode(image).decode(),
            prompt=prompt,
        )
        return response
    except Exception as e:
        logger.error(f"Vision API error: {e}")
        raise
```

---

## 11. 実装タスク

### Phase 1: 環境変数・DI層の実装

**優先度**: 最高

**タスク**:
1. ✅ `mcp-server/app/core/config.py` に新規環境変数を追加
   - `AZURE_SEARCH_CLEARANCE_INDEX_NAME`
   - `AZURE_SEARCH_WHITESPACE_INDEX_NAME`
   - `AZURE_STORAGE_CLEARANCE_CONTAINER_NAME`
   - `AZURE_STORAGE_WHITESPACE_CONTAINER_NAME`

2. ✅ `mcp-server/app/api/di/infra_di.py` に新規DI関数を追加
   - `provide_azure_ai_search_adapter_for_clearance()`
   - `provide_azure_ai_search_adapter_for_whitespace()`

3. ✅ DI層の更新
   - `mcp-server/app/api/di/mcp/patent/clearance_di.py`
   - `mcp-server/app/api/di/mcp/patent/whitespace_search_di.py`
   - `mcp-server/app/api/di/mcp/patent/whitespace_clearance_di.py`

4. ✅ `.env` ファイルの更新

**成功基準**:
- MCP Serverが正常に起動する
- 各Repositoryに正しいアダプターが注入される

---

### Phase 2: Azure インフラ準備

**優先度**: 高

**タスク**:
1. ✅ Azure AI Search インデックス作成
   - `patents-clearance-index` の作成
   - `patents-whitespace-index` の作成

2. ✅ Azure Blob Storage コンテナ作成
   - `clearance-patents` コンテナの作成
   - `whitespace-patents` コンテナの作成

3. ✅ インデックススキーマの設定
   - フィールド定義
   - ベクトル検索プロファイル設定

**成功基準**:
- Azure Portal で両インデックスが確認できる
- Azure Portal で両コンテナが確認できる

---

### Phase 3: データ投入

**優先度**: 高

**タスク**:
1. ✅ XMLファイルの準備
   - クリアランス用データの選定
   - ホワイトスペース用データの選定

2. ✅ Blob Storageアップロード
   - `upload_patents_to_blob.py` 実行（クリアランス用）
   - `upload_patents_to_blob.py` 実行（ホワイトスペース用）

3. ✅ インデックス投入
   - `batch_ingest_job.py` 実行（クリアランス用）
   - `batch_ingest_job.py` 実行（ホワイトスペース用）

4. ✅ データ検証
   - Azure Portal でインデックスのドキュメント数を確認
   - サンプル検索を実行して結果を確認

**成功基準**:
- 各インデックスに正しいデータが投入されている
- サンプル検索で正しい結果が返却される

---

### Phase 4: テスト・検証

**優先度**: 中

**タスク**:
1. ✅ 単体テスト
   - `AzureAISearchAdapter` のテスト
   - DI層のテスト

2. ✅ 統合テスト
   - クリアランス検索のエンドツーエンドテスト
   - ホワイトスペース検索のエンドツーエンドテスト

3. ✅ パフォーマンステスト
   - クリアランス検索のレスポンスタイム測定
   - ホワイトスペース検索のレスポンスタイム測定

**成功基準**:
- 全テストがパスする
- パフォーマンス要件を満たす

---

### Phase 5: ドキュメント更新

**優先度**: 中

**タスク**:
1. ✅ ツールドキュメントの更新
   - `/docs/dev/mcp-server/tools/patent_clearance.md`
   - `/docs/dev/mcp-server/tools/whitespace_search.md`
   - `/docs/dev/mcp-server/tools/whitespace_clearance.md`

2. ✅ 運用ドキュメントの作成
   - データ投入手順
   - トラブルシューティング

**成功基準**:
- ドキュメントが最新の実装を反映している

---

### Phase 6: 旧インデックスの削除

**優先度**: 低（新インデックス安定稼働後）

**タスク**:
1. ✅ データバックアップ
2. ✅ 旧インデックスの削除
3. ✅ 旧環境変数の削除（オプション）

**成功基準**:
- 旧インデックスが削除されている
- サービスが正常稼働している

---

## 12. まとめ

### 12.1 設計ポイント

1. **DI パターンの活用**: 用途別アダプターを依存性注入で提供
2. **環境変数による設定分離**: インデックス名・コンテナ名を環境変数で管理
3. **後方互換性の確保**: 既存の共通環境変数も維持
4. **疎結合設計**: Repository 層はアダプターの具体実装に依存しない
5. **段階的移行**: ダウンタイムなしで新インデックスに移行可能
6. **PDF優先アーキテクチャ**: PDF を主要データソースとし、XMLをフォールバックとして活用
7. **Vision API 統合**: 画像解析機能を実装し、化学式・図面・表を構造化
8. **コスト最適化**: 選択的画像解析（クリアランス: 有効、ホワイトスペース: 無効）

### 12.2 優先順位

1. **Phase 1**: 環境変数・DI層の実装（最高優先度）
2. **Phase 2**: Azure インフラ準備（高優先度）
3. **Phase 3**: データ投入（高優先度）
4. **Phase 4**: テスト・検証（中優先度）
5. **Phase 5**: ドキュメント更新（中優先度）
6. **Phase 6**: 旧インデックスの削除（低優先度）

### 12.3 成功基準

- ✅ クリアランス検索で `patents-clearance-index` を使用できる
- ✅ ホワイトスペース検索で `patents-whitespace-index` を使用できる
- ✅ 各インデックスに適切なデータが投入されている
- ✅ パフォーマンス要件を満たす
- ✅ 既存機能が正常に動作する
- ✅ PDF 解析・画像解析が正常に動作する
- ✅ クリアランス用インデックスに画像解析結果が投入されている

---

## 13. 付録

### 13.1 参考資料

- Azure AI Search ドキュメント: https://learn.microsoft.com/azure/search/
- Azure Blob Storage ドキュメント: https://learn.microsoft.com/azure/storage/blobs/
- FastAPI Dependency Injection: https://fastapi.tiangolo.com/tutorial/dependencies/
- Azure OpenAI Vision API: https://learn.microsoft.com/azure/ai-services/openai/how-to/gpt-with-vision
- PyMuPDF (fitz) ドキュメント: https://pymupdf.readthedocs.io/
- Tesseract OCR ドキュメント: https://github.com/tesseract-ocr/tesseract

### 13.2 用語集

| 用語 | 説明 |
|------|------|
| DI (Dependency Injection) | 依存性注入。オブジェクトの依存関係を外部から注入する設計パターン |
| HNSW | Hierarchical Navigable Small World。ベクトル検索アルゴリズム |
| Cosine類似度 | ベクトル間の類似度を測定する指標 |
| Embedding | テキストをベクトル（数値配列）に変換したもの |
| TTL (Time To Live) | キャッシュの有効期限 |
| PyMuPDF (fitz) | PDFファイルからテキスト・画像を抽出するPythonライブラリ |
| Tesseract OCR | 光学文字認識（OCR）エンジン。画像からテキストを抽出 |
| Vision API | Azure OpenAI GPT-4o with Vision。画像を解析してテキスト・構造化データを生成 |
| SMILES表記 | 化学構造を文字列で表現する記法（Simplified Molecular Input Line Entry System） |
| 参照符号 | 特許図面に付与される番号（例: 10, 20, 30）。明細書と対応 |

### 13.3 改訂履歴

| 日付 | バージョン | 変更内容 | 担当者 |
|------|-----------|---------|--------|
| 2025-12-08 | 1.0 | 初版作成（XML優先版） | Claude Code |
| 2025-12-08 | 2.0 | PDF優先・画像解析対応版に更新<br/>- Section 8: PDFパーサー・画像解析設計を追加<br/>- Section 9: データ投入スクリプトをPDF優先版に更新<br/>- Section 10: Vision APIエラーハンドリングを追加<br/>- Azure AI Search Index: image_analysis_results等のフィールドを追加<br/>- Azure Blob Storage: v2/pdfs/, v2/xmls/ 構造に更新 | Claude Code |

---

**ドキュメント作成日**: 2025-12-08
**最終更新日**: 2025-12-08 (v2.0: PDF優先・画像解析対応版)
