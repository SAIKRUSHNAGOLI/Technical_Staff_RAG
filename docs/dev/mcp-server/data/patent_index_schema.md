# Azure AI Search - 特許インデックススキーマ

## 概要

特許検索用のAzure AI Searchインデックススキーマです。

## インデックス名

環境変数 `AZURE_SEARCH_INDEX_NAME` で指定（例: `patents-index`）

## フィールド定義

### 基本情報フィールド

| フィールド名 | 型 | 説明 | 検索可能 | フィルタ可能 | ソート可能 |
|------------|------|------|---------|------------|----------|
| `id` | `Edm.String` | ドキュメント一意ID（主キー） | ❌ | ✅ | ✅ |
| `patent_number` | `Edm.String` | 特許番号（例: 特許7748603号） | ✅ | ✅ | ✅ |
| `patent_code` | `Edm.String` | 特許コード（例: 0007748603） | ✅ | ✅ | ✅ |
| `title` | `Edm.String` | 発明の名称 | ✅ | ❌ | ❌ |
| `summary` | `Edm.String` | 特許の要約 | ✅ | ❌ | ❌ |
| `claims` | `Edm.String` | 請求項（全文） | ✅ | ❌ | ❌ |
| `content_vector` | `Collection(Edm.Single)` | ベクトル（Embedding） | ✅ | ❌ | ❌ |

### メタデータフィールド

| フィールド名 | 型 | 説明 | 検索可能 | フィルタ可能 | ソート可能 |
|------------|------|------|---------|------------|----------|
| `applicant` | `Edm.String` | 出願人 | ✅ | ✅ | ❌ |
| `inventor` | `Edm.String` | 発明者 | ✅ | ❌ | ❌ |
| `application_date` | `Edm.DateTimeOffset` | 出願日 | ❌ | ✅ | ✅ |
| `publication_date` | `Edm.DateTimeOffset` | 公開日 | ❌ | ✅ | ✅ |
| `registration_date` | `Edm.DateTimeOffset` | 登録日 | ❌ | ✅ | ✅ |
| `kind_code` | `Edm.String` | 種別コード（A, B等） | ❌ | ✅ | ❌ |

### 請求項詳細情報（Complex型配列）

`claims_detail`フィールドには、各請求項の詳細情報を格納します。

| サブフィールド名 | 型 | 説明 |
|----------------|------|------|
| `claim_number` | `Edm.Int32` | 請求項番号 |
| `claim_text` | `Edm.String` | 請求項テキスト（検索可能） |
| `claim_type` | `Edm.String` | 請求項種別（独立/従属） |
| `dependent_claim_numbers` | `Collection(Edm.Int32)` | 引用する請求項番号のリスト |
| `claim_items` | `Collection(Edm.ComplexType)` | 構成要件 |

#### 構成要件情報（Complex型配列）

`claim_items`は、各請求項を構成要件に分解したデータを格納します。
Azure OpenAIを使用して自動抽出されます。

| サブフィールド名 | 型 | 説明 | 検索可能 |
|----------------|------|------|---------|
| `item_number` | `Edm.String` | 構成要素番号（例: 1, 2, 3） | ❌ |
| `description` | `Edm.String` | 構成要素の説明 | ✅ |
| `reference_numbers` | `Collection(Edm.String)` | 参照符号（図面の符号） | ❌ |

**用途**
構成要件ごとのクリアランス分析に使用します。
各構成要件の記載内容を検索可能にすることで、より詳細な特許侵害分析が可能になります。

### 画像参照情報（Complex型配列）

`claim_images`フィールドには、請求項に関連する画像情報を格納します。

| サブフィールド名 | 型 | 説明 |
|----------------|------|------|
| `claim_number` | `Edm.Int32` | 関連する請求項番号 |
| `filename` | `Edm.String` | 画像ファイル名 |
| `category` | `Edm.String` | 画像カテゴリ（図面、化学式等） |
| `blob_path` | `Edm.String` | Azure Blob Storage上のパス |
| `reference_tag` | `Edm.String` | 参照タグ |

## ベクトルフィールド設定

### `content_vector`

- **次元数**: 1536（Azure OpenAI `text-embedding-ada-002`の場合）
- **アルゴリズム**: `hnsw`（Hierarchical Navigable Small World）
- **距離メトリック**: `cosine`（コサイン類似度）
- **HNSW パラメータ**:
  - `m`: 4
  - `efConstruction`: 400
  - `efSearch`: 500（検索時のビーム幅）

## インデックス作成例（JSON）

```json
{
  "name": "patents-index",
  "fields": [
    {
      "name": "id",
      "type": "Edm.String",
      "key": true,
      "searchable": false,
      "filterable": true,
      "sortable": true
    },
    {
      "name": "patent_number",
      "type": "Edm.String",
      "searchable": true,
      "filterable": true,
      "sortable": true
    },
    {
      "name": "patent_code",
      "type": "Edm.String",
      "searchable": true,
      "filterable": true,
      "sortable": true
    },
    {
      "name": "title",
      "type": "Edm.String",
      "searchable": true
    },
    {
      "name": "summary",
      "type": "Edm.String",
      "searchable": true
    },
    {
      "name": "claims",
      "type": "Edm.String",
      "searchable": true
    },
    {
      "name": "applicant",
      "type": "Edm.String",
      "searchable": true,
      "filterable": true
    },
    {
      "name": "inventor",
      "type": "Edm.String",
      "searchable": true
    },
    {
      "name": "application_date",
      "type": "Edm.DateTimeOffset",
      "filterable": true,
      "sortable": true
    },
    {
      "name": "publication_date",
      "type": "Edm.DateTimeOffset",
      "filterable": true,
      "sortable": true
    },
    {
      "name": "registration_date",
      "type": "Edm.DateTimeOffset",
      "filterable": true,
      "sortable": true
    },
    {
      "name": "kind_code",
      "type": "Edm.String",
      "filterable": true
    },
    {
      "name": "claims_detail",
      "type": "Collection(Edm.ComplexType)",
      "fields": [
        {
          "name": "claim_number",
          "type": "Edm.Int32"
        },
        {
          "name": "claim_text",
          "type": "Edm.String",
          "searchable": true
        },
        {
          "name": "claim_type",
          "type": "Edm.String"
        },
        {
          "name": "dependent_claim_numbers",
          "type": "Collection(Edm.Int32)"
        },
        {
          "name": "claim_items",
          "type": "Collection(Edm.ComplexType)",
          "fields": [
            {
              "name": "item_number",
              "type": "Edm.String"
            },
            {
              "name": "description",
              "type": "Edm.String",
              "searchable": true
            },
            {
              "name": "reference_numbers",
              "type": "Collection(Edm.String)"
            }
          ]
        }
      ]
    },
    {
      "name": "claim_images",
      "type": "Collection(Edm.ComplexType)",
      "fields": [
        {
          "name": "claim_number",
          "type": "Edm.Int32"
        },
        {
          "name": "filename",
          "type": "Edm.String"
        },
        {
          "name": "category",
          "type": "Edm.String"
        },
        {
          "name": "blob_path",
          "type": "Edm.String"
        },
        {
          "name": "reference_tag",
          "type": "Edm.String"
        }
      ]
    },
    {
      "name": "content_vector",
      "type": "Collection(Edm.Single)",
      "searchable": true,
      "dimensions": 1536,
      "vectorSearchProfile": "vector-profile"
    }
  ],
  "vectorSearch": {
    "algorithms": [
      {
        "name": "hnsw-algorithm",
        "kind": "hnsw",
        "hnswParameters": {
          "metric": "cosine",
          "m": 4,
          "efConstruction": 400,
          "efSearch": 500
        }
      }
    ],
    "profiles": [
      {
        "name": "vector-profile",
        "algorithm": "hnsw-algorithm"
      }
    ]
  }
}
```

## Python SDK でのインデックス作成

実際の実装例は `scripts/data/index/manage_patent_search_index.py` を参照してください。

```python
from azure.search.documents.indexes import SearchIndexClient
from azure.search.documents.indexes.models import (
    ComplexField,
    HnswAlgorithmConfiguration,
    HnswParameters,
    SearchField,
    SearchFieldDataType,
    SearchIndex,
    SimpleField,
    VectorSearch,
    VectorSearchProfile,
)
from azure.core.credentials import AzureKeyCredential

# クライアント作成
index_client = SearchIndexClient(
    endpoint="https://your-search-service.search.windows.net",
    credential=AzureKeyCredential("your-api-key")
)

# フィールド定義
fields = [
    # 基本情報
    SearchField(
        name="id",
        type=SearchFieldDataType.String,
        key=True,
        filterable=True,
        sortable=True,
    ),
    SearchField(
        name="patent_number",
        type=SearchFieldDataType.String,
        searchable=True,
        filterable=True,
        sortable=True,
    ),
    SearchField(
        name="patent_code",
        type=SearchFieldDataType.String,
        searchable=True,
        filterable=True,
        sortable=True,
    ),
    SearchField(
        name="title",
        type=SearchFieldDataType.String,
        searchable=True,
    ),
    SearchField(
        name="summary",
        type=SearchFieldDataType.String,
        searchable=True,
    ),
    SearchField(
        name="claims",
        type=SearchFieldDataType.String,
        searchable=True,
    ),
    # メタデータ
    SearchField(
        name="applicant",
        type=SearchFieldDataType.String,
        searchable=True,
        filterable=True,
    ),
    SearchField(
        name="inventor",
        type=SearchFieldDataType.String,
        searchable=True,
    ),
    SearchField(
        name="application_date",
        type=SearchFieldDataType.DateTimeOffset,
        filterable=True,
        sortable=True,
    ),
    SearchField(
        name="publication_date",
        type=SearchFieldDataType.DateTimeOffset,
        filterable=True,
        sortable=True,
    ),
    SearchField(
        name="registration_date",
        type=SearchFieldDataType.DateTimeOffset,
        filterable=True,
        sortable=True,
    ),
    SearchField(
        name="kind_code",
        type=SearchFieldDataType.String,
        filterable=True,
    ),
    # 請求項詳細情報（Complex型配列）
    ComplexField(
        name="claims_detail",
        collection=True,
        fields=[
            SimpleField(
                name="claim_number",
                type=SearchFieldDataType.Int32,
            ),
            SearchField(
                name="claim_text",
                type=SearchFieldDataType.String,
                searchable=True,
            ),
            SimpleField(
                name="claim_type",
                type=SearchFieldDataType.String,
            ),
            SimpleField(
                name="dependent_claim_numbers",
                type=SearchFieldDataType.Collection(SearchFieldDataType.Int32),
            ),
        ],
    ),
    # 画像参照情報（Complex型配列）
    ComplexField(
        name="claim_images",
        collection=True,
        fields=[
            SimpleField(
                name="claim_number",
                type=SearchFieldDataType.Int32,
            ),
            SimpleField(
                name="filename",
                type=SearchFieldDataType.String,
            ),
            SimpleField(
                name="category",
                type=SearchFieldDataType.String,
            ),
            SimpleField(
                name="blob_path",
                type=SearchFieldDataType.String,
            ),
            SimpleField(
                name="reference_tag",
                type=SearchFieldDataType.String,
            ),
        ],
    ),
    # ベクトル検索
    SearchField(
        name="content_vector",
        type=SearchFieldDataType.Collection(SearchFieldDataType.Single),
        searchable=True,
        vector_search_dimensions=1536,  # text-embedding-ada-002
        vector_search_profile_name="vector-profile",
    ),
]

# ベクトル検索設定
vector_search = VectorSearch(
    algorithms=[
        HnswAlgorithmConfiguration(
            name="hnsw-algorithm",
            parameters=HnswParameters(
                metric="cosine",
                m=4,
                ef_construction=400,
                ef_search=500,
            ),
        )
    ],
    profiles=[
        VectorSearchProfile(
            name="vector-profile",
            algorithm_configuration_name="hnsw-algorithm",
        )
    ],
)

# インデックス作成
index = SearchIndex(
    name="patents-index",
    fields=fields,
    vector_search=vector_search,
)

index_client.create_index(index)
print("インデックスを作成しました")
```

## インデックス作成コマンド

実装済みのスクリプトを使ってインデックスを作成できます：

```bash
cd mcp-server/scripts/data

# インデックス作成
make index-create

# または直接実行
cd mcp-server
PYTHONPATH=. uv run python scripts/data/index/manage_patent_search_index.py create
```

詳細は [特許インデックス作成スクリプト](../scripts/patent_index_creation.md) を参照してください。

## ベクトル化対象

`content_vector`フィールドには、以下の情報を結合してEmbedding化したベクトルを格納します：

```python
# 例
combined_text = f"{title}\n\n{summary}\n\n{claims}"
vector = azure_openai.embeddings.create(
    model="text-embedding-ada-002",
    input=combined_text
).data[0].embedding
```

## データ投入例

```python
from azure.search.documents import SearchClient

search_client = SearchClient(
    endpoint="https://your-search-service.search.windows.net",
    index_name="patents-index",
    credential=AzureKeyCredential("your-api-key")
)

# ドキュメント
documents = [
    {
        "id": "1",
        "patent_number": "特許7748603号",
        "patent_code": "0007748603",
        "title": "AI搭載の自動運転システム",
        "summary": "人工知能を活用した高精度な自動運転制御システム...",
        "claims": "【請求項1】画像認識モジュールと...",
        "applicant": "株式会社○○",
        "inventor": "山田太郎",
        "application_date": "2023-01-15T00:00:00Z",
        "publication_date": "2024-06-20T00:00:00Z",
        "registration_date": "2024-12-01T00:00:00Z",
        "kind_code": "B",
        "claims_detail": [
            {
                "claim_number": 1,
                "claim_text": "画像認識モジュールと...",
                "claim_type": "独立",
                "dependent_claim_numbers": []
            },
            {
                "claim_number": 2,
                "claim_text": "請求項1に記載の...",
                "claim_type": "従属",
                "dependent_claim_numbers": [1]
            }
        ],
        "claim_images": [
            {
                "claim_number": 1,
                "filename": "fig001.png",
                "category": "図面",
                "blob_path": "patents/0007748603/images/fig001.png",
                "reference_tag": "図1"
            }
        ],
        "content_vector": [0.123, -0.456, 0.789, ...]  # 1536次元ベクトル
    },
    # ...
]

# アップロード
result = search_client.upload_documents(documents)
print(f"{len(result)}件のドキュメントをアップロードしました")
```

## 検索クエリ例

### 特許番号での完全一致検索

```python
# 単一の特許番号で検索
patent_number = "特許7748603号"
results = search_client.search(
    search_text=None,
    filter=f"patent_number eq '{patent_number}'",
    select=["patent_number", "patent_code", "title", "summary", "claims", "applicant"]
)

for result in results:
    print(f"特許番号: {result['patent_number']}")
    print(f"特許コード: {result['patent_code']}")
    print(f"発明の名称: {result['title']}")
    print(f"出願人: {result['applicant']}")
```

```python
# 特許コードで検索（Google Patents形式）
patent_code = "JP7748603B2"
results = search_client.search(
    search_text=None,
    filter=f"patent_code eq '{patent_code}'",
    select=["patent_number", "patent_code", "title", "summary"]
)

for result in results:
    print(f"{result['patent_code']}: {result['title']}")
```

```python
# 複数の特許番号で一括検索
patent_numbers = ["特許7748603号", "特許7700000号", "特開2021-123456号"]
filter_expression = " or ".join([f"patent_number eq '{pn}'" for pn in patent_numbers])

results = search_client.search(
    search_text=None,
    filter=filter_expression,
    select=["patent_number", "title", "applicant"],
    top=len(patent_numbers)
)

for result in results:
    print(f"{result['patent_number']}: {result['title']}")
```

### ベクトル検索（「ホワイトスペース / 探索」で使用）

```python
from azure.search.documents.models import VectorizedQuery

# クエリベクトル生成
query_vector = azure_openai.embeddings.create(
    model="text-embedding-ada-002",
    input="仮請求項テキスト"
).data[0].embedding

# ベクトル検索
vector_query = VectorizedQuery(
    vector=query_vector,
    k_nearest_neighbors=1000,
    fields="content_vector"
)

results = search_client.search(
    search_text=None,
    vector_queries=[vector_query],
    select=["patent_number", "title", "summary", "claims"],
    top=1000
)

for result in results:
    print(f"{result['patent_number']}: {result['@search.score']}")
```

### フィルタ検索例

```python
# 出願人でフィルタ
results = search_client.search(
    search_text="自動運転",
    filter="applicant eq '株式会社○○'",
    select=["patent_number", "title", "applicant"]
)

# 日付範囲でフィルタ
results = search_client.search(
    search_text=None,
    filter="application_date ge 2023-01-01T00:00:00Z and application_date le 2023-12-31T23:59:59Z",
    select=["patent_number", "title", "application_date"]
)
```

## 注意事項

1. **インデックス作成前に**: Azure AI Searchリソースを作成し、適切な価格レベル（Basicまたは S1以上）を選択してください
2. **ベクトル次元数**: 使用するEmbeddingモデルに応じて`dimensions`を調整してください
   - `text-embedding-ada-002`: 1536
   - `text-embedding-3-small`: 1536
   - `text-embedding-3-large`: 3072
3. **Complex型フィールド**: `claims_detail`と`claim_images`はComplex型配列のため、ネストされたデータを格納できます
4. **コスト**: ベクトル検索は通常のテキスト検索よりもコストが高くなります
5. **データ投入**: 大量の特許データを投入する場合は、バッチ処理を推奨します（1000件ずつなど）

## 環境変数設定

`.env`ファイルに以下を設定：

```bash
# Azure AI Search
AZURE_SEARCH_ENDPOINT=https://your-search-service.search.windows.net
AZURE_SEARCH_API_KEY=your-api-key
AZURE_SEARCH_INDEX_NAME=patents-index

# Azure OpenAI (Embedding用)
AZURE_OPENAI_ENDPOINT=https://your-openai-resource.openai.azure.com
AZURE_OPENAI_API_KEY=your-openai-api-key
AZURE_OPENAI_EMBEDDING_DEPLOYMENT_NAME=text-embedding-ada-002
```

## 関連ドキュメント

- [特許インデックス作成スクリプト](../scripts/patent_index_creation.md)
- [特許XMLファイルアップロードスクリプト](../scripts/patent_upload_to_blob.md)
- [特許データ投入スクリプト](../scripts/patent_ingestion.md)
- [特許ホワイトスペース / 探索ツール](../tools/whitespace_search.md)
