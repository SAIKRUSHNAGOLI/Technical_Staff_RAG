# Azure AI Search データソース分離 要件（PDF優先・画像解析対応）

## 概要

特許クリアランス機能とホワイトスペース探索機能では、異なる目的と要件を持つため、Azure AI Search のデータソースを分離します。また、**PDF を主要データソースとして採用し、画像解析機能を追加**することで、より豊富な情報をインデックスに投入します。

### 背景

現在、特許クリアランス（patent_clearance）とホワイトスペース探索（whitespace_search）は、同じ Azure AI Search インデックスを使用しています。しかし、以下の理由から、データソースを分離する必要があります：

1. **データセットの違い**:
   - 特許クリアランス: 高品質・詳細なメタデータが必要（構成要件、画像解析結果など）
   - ホワイトスペース探索: 大量のデータ・ベクトル検索に特化

2. **更新頻度の違い**:
   - 特許クリアランス: 定期的なデータ更新
   - ホワイトスペース探索: より頻繁なデータ追加

3. **検索要件の違い**:
   - 特許クリアランス: 特許番号での直接検索（精度重視）
   - ホワイトスペース探索: ベクトル検索（類似度重視）

4. **データソースの優先順位**:
   - **PDF 優先**: 特許公報の完全な情報（画像・図面含む）を保持
   - XML はフォールバック: PDF が入手困難な場合のみ使用

### アプローチ

- Azure AI Search のインデックスを 2 つに分離（クリアランス用、ホワイトスペース用）
- Azure Blob Storage のコンテナも 2 つに分離
- **PDF を主要データソースとして採用**（XML はフォールバック）
- **PDF 内画像解析機能を追加**（化学式、図面、表の抽出・構造化）
- MCP Server の環境変数を用途別に設定
- DI 層でアダプターを用途別に注入

---

## 機能要件

1. **特許クリアランス用 Azure AI Search**:
   - インデックス名: `patents-clearance-index`
   - 用途: 特許番号での直接検索、詳細メタデータ取得
   - 対象: 高品質な特許データ（構成要件、**画像解析結果**含む）
   - 検索方式: 特許番号フィルタリング検索

2. **ホワイトスペース探索用 Azure AI Search**:
   - インデックス名: `patents-whitespace-index`
   - 用途: ベクトル検索、類似特許探索
   - 対象: 大量の特許データ（最大 1000 件検索）
   - 検索方式: ベクトル検索（HNSW、Cosine 類似度）

3. **Azure Blob Storage の分離**:
   - クリアランス用コンテナ: `clearance-patents`
   - ホワイトスペース用コンテナ: `whitespace-patents`
   - **各コンテナに PDF ファイル（主要）と XML ファイル（フォールバック）を保管**

4. **データソース優先順位**:
   - **優先順位: PDF > XML**
   - PDF を主要データソースとして使用
   - PDF が利用不可能な場合のみ XML を使用
   - 理由: PDF は特許公報の完全な情報（画像・図面含む）を保持

5. **PDF 処理方式**:
   - **テキスト抽出**: PyMuPDF → Tesseract OCR → Vision API（3 段階フォールバック）
     - PyMuPDF: 埋め込みテキスト抽出（高速・無料）
     - Tesseract OCR: スキャン PDF 対応（600dpi、中速・無料）
     - Vision API: Azure OpenAI GPT-4o（低速・高コスト、オプション）
   - **画像解析**: Vision API（Azure OpenAI GPT-4o with Vision）
     - 化学式の抽出・構造化
     - 図面の解析・説明文生成
     - 表・テーブルの構造化

6. **PDF 内画像解析機能**（新規）:
   - **化学式抽出**: 化学構造式を文字列化・構造化
   - **図面解析**: 図面の説明文を生成（特許図面の理解を支援）
   - **表構造化**: 表データを JSON 形式に変換
   - **構成要件への紐付け**: 画像情報を請求項の構成要件に関連付け

7. **環境変数の分離**:
   - クリアランス用インデックス名: `AZURE_SEARCH_CLEARANCE_INDEX_NAME`
   - ホワイトスペース用インデックス名: `AZURE_SEARCH_WHITESPACE_INDEX_NAME`
   - クリアランス用コンテナ名: `AZURE_STORAGE_CLEARANCE_CONTAINER_NAME`
   - ホワイトスペース用コンテナ名: `AZURE_STORAGE_WHITESPACE_CONTAINER_NAME`

8. **DI 層の分離**:
   - `provide_azure_ai_search_adapter_for_clearance()`: クリアランス専用アダプター
   - `provide_azure_ai_search_adapter_for_whitespace()`: ホワイトスペース専用アダプター

9. **データ投入の分離**:
   - クリアランス用データ投入: 高品質データ（**画像解析結果含む**）を投入
   - ホワイトスペース用データ投入: 大量データを投入
   - 各インデックスに独立して投入可能

---

## ワークフロー

### クリアランス用データ投入フロー（PDF 優先）

#### PDF データ投入フロー（主要）

1. **データ準備**: 特許公報 PDF ファイルを用意
2. **Blob Storage アップロード**: PDF ファイルを `clearance-patents` コンテナの `v2/pdfs/` にアップロード
3. **PDF 解析**:
   - **テキスト抽出**: PyMuPDF → Tesseract OCR → Vision API（3 段階フォールバック）
     - 基本情報（patent_number, title, summary, claims）
     - 請求項詳細（claims_detail, claim_items）
   - **画像解析**（Vision API）:
     - PDF から画像を抽出（化学式、図面、表）
     - 化学式を文字列化・構造化
     - 図面の説明文を生成
     - 表データを JSON 化
4. **インデックス投入**: Azure AI Search `patents-clearance-index` に投入
   - 基本情報（patent_number, title, summary, claims）
   - 請求項詳細（claims_detail, claim_items）
   - **画像解析結果**（image_analysis_results）
   - データソース情報（data_source: "pdf"、extraction_method）
   - ベクトル（content_vector, 1536 次元）
5. **検証**: インデックスに正しくデータが投入されたことを確認

#### XML データ投入フロー（フォールバック）

1. **データ準備**: J-PlatPat ST96 形式の特許 XML ファイルを用意（PDF が利用不可能な場合のみ）
2. **Blob Storage アップロード**: XML ファイルを `clearance-patents` コンテナの `v2/xmls/` にアップロード
3. **インデックス投入**: XML をパースして Azure AI Search `patents-clearance-index` に投入
   - 基本情報（patent_number, title, summary, claims）
   - メタデータ（applicant, inventor, dates）
   - 請求項詳細（claims_detail, claim_items）
   - 画像参照（claim_images, blob_path）
   - データソース情報（data_source: "xml"）
   - ベクトル（content_vector, 1536 次元）
4. **検証**: インデックスに正しくデータが投入されたことを確認

### ホワイトスペース用データ投入フロー（PDF 優先）

#### PDF データ投入フロー（主要）

1. **データ準備**: 特許公報 PDF ファイルを用意
2. **Blob Storage アップロード**: PDF ファイルを `whitespace-patents` コンテナの `v2/pdfs/` にアップロード
3. **PDF 解析**:
   - **テキスト抽出**: PyMuPDF → Tesseract OCR → Vision API（3 段階フォールバック）
     - 基本情報（patent_number, title, summary, claims）
4. **インデックス投入**: Azure AI Search `patents-whitespace-index` に投入
   - 基本情報（patent_number, title, summary, claims）
   - データソース情報（data_source: "pdf"、extraction_method）
   - ベクトル（content_vector, 1536 次元、ベクトル検索特化）
5. **検証**: インデックスに正しくデータが投入されたことを確認

#### XML データ投入フロー（フォールバック）

1. **データ準備**: J-PlatPat ST96 形式の特許 XML ファイルを用意（PDF が利用不可能な場合のみ）
2. **Blob Storage アップロード**: XML ファイルを `whitespace-patents` コンテナの `v2/xmls/` にアップロード
3. **インデックス投入**: XML をパースして Azure AI Search `patents-whitespace-index` に投入
   - 基本情報（patent_number, title, summary, claims）
   - データソース情報（data_source: "xml"）
   - ベクトル（content_vector, 1536 次元、ベクトル検索特化）
4. **検証**: インデックスに正しくデータが投入されたことを確認

### 検索フロー（クリアランス）

1. User: 特許クリアランス AI Agent を選択
2. User: 発明製品の説明と特許番号 CSV をアップロード
3. System Server: AI Agent Server にクリアランス分析リクエスト送信
4. AI Agent Server: MCP Server に特許データ取得リクエスト送信
5. MCP Server: Redis キャッシュを確認
   - キャッシュヒット: キャッシュから返却
   - キャッシュミス: Azure AI Search `patents-clearance-index` から検索
6. MCP Server: 特許データを取得し、キャッシュに保存（TTL: 7 日間）
7. AI Agent Server: Azure OpenAI GPT-4o で一致可能性分析
8. System Server: 結果を UI に返却
9. User: 対比表を確認

### 検索フロー（ホワイトスペース）

1. User: ホワイトスペース探索 AI Agent を選択
2. User: 仮請求項を入力
3. System Server: AI Agent Server にホワイトスペース探索リクエスト送信
4. AI Agent Server: MCP Server に類似特許検索リクエスト送信
5. MCP Server: Azure OpenAI Embedding API で仮請求項をベクトル化
6. MCP Server: Azure AI Search `patents-whitespace-index` でベクトル検索（最大 1000 件）
7. MCP Server: 類似特許リストを返却
8. AI Agent Server: Phase 1 結果を UI に返却
9. User: Phase 2 実行を承認
10. AI Agent Server: Azure OpenAI GPT-4o で新規性評価
11. System Server: 結果を UI に返却
12. User: 新規性スコアと対比表を確認

---

## データフロー

### クリアランス用データフロー（PDF 優先）

#### PDF データフロー（主要）

```
[ローカル/S3/GCS/Google Drive]
    ↓ upload_patents_to_blob.py
[Azure Blob Storage: clearance-patents/v2/pdfs/]
    └─ {patent_number}.pdf
         ↓ batch_ingest_job_pdf.py (クリアランス用・PDF)
    ┌───────────────────────────────────────┐
    │【PDFパーサー】                          │
    │  ├─ テキスト抽出（PyMuPDF/OCR/Vision） │
    │  └─ 画像解析（Vision API）            │
    └───────────────────────────────────────┘
         ↓
    ┌────────────────────────────────────────┐
    │【テキスト抽出結果】                     │
    │  - patent_number, title, summary       │
    │  - claims, claims_detail, claim_items  │
    └────────────────────────────────────────┘
         ↓
    ┌────────────────────────────────────────┐
    │【画像解析結果】（Vision API）           │
    │  - 化学式: 構造式を文字列化・構造化     │
    │  - 図面: 説明文を生成                  │
    │  - 表: JSON形式に構造化                │
    └────────────────────────────────────────┘
         ↓
    [Azure OpenAI Embedding API]
         └─ create_embedding(title + summary + claims) → content_vector
         ↓
    [Azure AI Search: patents-clearance-index]
         └─ インデックスに投入
              - 基本情報（patent_number, title, summary, claims）
              - 請求項詳細（claims_detail, claim_items）
              - 画像解析結果（image_analysis_results）
              - データソース情報（data_source: "pdf", extraction_method）
              - ベクトル（content_vector, 1536次元）
```

#### XML データフロー（フォールバック）

```
[ローカル/S3/GCS/Google Drive]
    ↓ upload_patents_to_blob.py
[Azure Blob Storage: clearance-patents/v2/xmls/]
    └─ {patent_number}.xml
         ↓ batch_ingest_job_xml.py (クリアランス用・XML)
    [XMLパース] J-PlatPat ST96形式
         ↓
    [Azure OpenAI Embedding API]
         └─ create_embedding(title + summary + claims) → content_vector
         ↓
    [Azure AI Search: patents-clearance-index]
         └─ インデックスに投入
              - 基本情報（patent_number, title, summary, claims）
              - メタデータ（applicant, inventor, dates）
              - 請求項詳細（claims_detail, claim_items）
              - 画像参照（claim_images, blob_path）
              - データソース情報（data_source: "xml"）
              - ベクトル（content_vector, 1536次元）
```

### ホワイトスペース用データフロー（PDF 優先）

#### PDF データフロー（主要）

```
[ローカル/S3/GCS/Google Drive]
    ↓ upload_patents_to_blob.py
[Azure Blob Storage: whitespace-patents/v2/pdfs/]
    └─ {patent_number}.pdf
         ↓ batch_ingest_job_pdf.py (ホワイトスペース用・PDF)
    [PDFパーサー] テキスト抽出（PyMuPDF/OCR/Vision）
         ↓
    [Azure OpenAI Embedding API]
         └─ create_embedding(title + summary + claims) → content_vector
         ↓
    [Azure AI Search: patents-whitespace-index]
         └─ インデックスに投入
              - 基本情報（patent_number, title, summary, claims）
              - データソース情報（data_source: "pdf", extraction_method）
              - ベクトル（content_vector, 1536次元）
              - ベクトル検索特化設定
```

#### XML データフロー（フォールバック）

```
[ローカル/S3/GCS/Google Drive]
    ↓ upload_patents_to_blob.py
[Azure Blob Storage: whitespace-patents/v2/xmls/]
    └─ {patent_number}.xml
         ↓ batch_ingest_job_xml.py (ホワイトスペース用・XML)
    [XMLパース] J-PlatPat ST96形式
         ↓
    [Azure OpenAI Embedding API]
         └─ create_embedding(title + summary + claims) → content_vector
         ↓
    [Azure AI Search: patents-whitespace-index]
         └─ インデックスに投入
              - 基本情報（patent_number, title, summary, claims）
              - データソース情報（data_source: "xml"）
              - ベクトル（content_vector, 1536次元）
              - ベクトル検索特化設定
```

---

## インフラ要件

### Azure AI Search

1. **クリアランス用インデックス** (`patents-clearance-index`):
   - フィールド数: 25+ フィールド（詳細メタデータ、**画像解析結果**含む）
   - ベクトルフィールド: `content_vector` (1536 次元)
   - ベクトル検索プロファイル: `vector-profile`（HNSW、Cosine 類似度）
   - 特許番号フィルタリング: `patent_number` フィールド（filterable）
   - 構成要件: `claims_detail` (Complex 型配列)
   - 画像参照: `claim_images` (Complex 型配列、XML 用)
   - **画像解析結果**: `image_analysis_results` (Complex 型配列、**PDF 用・新規**)
     - `image_type`: 画像タイプ（"chemical_formula" / "diagram" / "table"）
     - `extracted_text`: 抽出テキスト（検索可能）
     - `structured_data`: 構造化データ（JSON 文字列）
     - `page_number`: ページ番号
   - **データソース情報**（新規）:
     - `data_source`: データソース（"pdf" / "xml"）
     - `extraction_method`: 抽出方法（"text_embedded" / "ocr" / "vision_api"）
     - `has_image_analysis`: 画像解析実施フラグ（true / false）

2. **ホワイトスペース用インデックス** (`patents-whitespace-index`):
   - フィールド数: 12+ フィールド（基本情報、**データソース情報**含む）
   - ベクトルフィールド: `content_vector` (1536 次元)
   - ベクトル検索プロファイル: `vector-profile`（HNSW、Cosine 類似度）
   - ベクトル検索に特化した設定（ef_construction=400, ef_search=500）
   - **データソース情報**（新規）:
     - `data_source`: データソース（"pdf" / "xml"）
     - `extraction_method`: 抽出方法（"text_embedded" / "ocr" / "vision_api"）

### Azure Blob Storage

1. **クリアランス用コンテナ** (`clearance-patents`):
   - パス構造（**PDF 優先**）:
     - **PDF**: `v2/pdfs/{patent_number}.pdf` （**主要**）
     - XML: `v2/xmls/{patent_number}.xml` （フォールバック）
   - アクセス制御: Private
   - データ: 高品質な特許 PDF/XML ファイル

2. **ホワイトスペース用コンテナ** (`whitespace-patents`):
   - パス構造（**PDF 優先**）:
     - **PDF**: `v2/pdfs/{patent_number}.pdf` （**主要**）
     - XML: `v2/xmls/{patent_number}.xml` （フォールバック）
   - アクセス制御: Private
   - データ: 大量の特許 PDF/XML ファイル

### Azure OpenAI（画像解析用）

- **Vision API**: Azure OpenAI GPT-4o with Vision
  - 用途: PDF 内画像解析（化学式、図面、表）
  - デプロイメント名: `gpt-4o` または `gpt-4o-mini`
  - コスト管理: バッチ処理によるレート制限対策

### 環境変数

```bash
# Azure AI Search config - 共通
AZURE_SEARCH_ENDPOINT=https://your-search-service.search.windows.net
AZURE_SEARCH_API_KEY=your-search-api-key

# インデックス名 - 用途別
AZURE_SEARCH_CLEARANCE_INDEX_NAME=patents-clearance-index
AZURE_SEARCH_WHITESPACE_INDEX_NAME=patents-whitespace-index

# Azure Blob Storage - 用途別
AZURE_STORAGE_CLEARANCE_CONTAINER_NAME=clearance-patents
AZURE_STORAGE_WHITESPACE_CONTAINER_NAME=whitespace-patents
```

---

## 非機能要件

1. **パフォーマンス**:
   - クリアランス検索: 1 件あたり 500ms 以内
   - ホワイトスペース検索: 1000 件あたり 3 秒以内

2. **可用性**:
   - Azure AI Search SLA: 99.9%
   - Redis キャッシュでクリアランス検索の高速化（TTL: 7 日間）

3. **拡張性**:
   - クリアランス用インデックス: 最大 10 万件
   - ホワイトスペース用インデックス: 最大 100 万件

4. **データ整合性**:
   - 各インデックスに独立してデータ投入
   - 同じ特許番号のデータが重複しないよう管理

---

## セキュリティ要件

1. **認証**:
   - Azure AI Search API キー認証
   - Azure Blob Storage 接続文字列認証

2. **アクセス制御**:
   - MCP Server のみが Azure AI Search にアクセス可能
   - Blob Storage は Private アクセスのみ

3. **データ保護**:
   - HTTPS 通信
   - API キーは環境変数で管理

---

## 移行要件

1. **既存データの移行**:
   - 現在のインデックスから全データを再投入
   - クリアランス用とホワイトスペース用に分けて投入

2. **ダウンタイム**:
   - データ投入中もサービスは継続稼働
   - 段階的移行でダウンタイムを最小化

3. **検証**:
   - 新インデックスでの検索結果が正しいことを確認
   - 既存機能が正常に動作することを確認

4. **旧インデックスの削除**:
   - 新インデックスが安定稼働後、旧インデックスを削除
   - データのバックアップを取得してから削除

---

## PDF データソースの特徴

### PDF の利点

1. **完全な情報保持**:
   - 特許公報の実際のレイアウトを保持
   - 画像・図面・化学式を含む完全なデータ
   - 視覚的な情報を AI で解析可能

2. **画像解析の可能性**:
   - 化学式を文字列化・構造化
   - 図面から説明文を生成
   - 表データを JSON 化
   - 構成要件への画像情報の紐付け

3. **データ品質**:
   - OCR/Vision API により高精度なテキスト抽出
   - 3 段階フォールバック（PyMuPDF → OCR → Vision API）
   - 画像解析により XML より豊富な情報を抽出可能

### XML 利用シーン

1. **PDF が利用不可能な場合**:
   - PDF ファイルが入手困難
   - J-PlatPat ST96 形式 XML のみ利用可能

2. **テキストデータのみで十分な場合**:
   - 画像解析が不要
   - 構造化済みメタデータが優先

3. **処理速度重視**:
   - XML パースは高速
   - PDF 処理（特に Vision API）より高速

---

## 画像解析要件

### 化学式抽出

1. **抽出対象**:
   - 化学構造式（ベンゼン環、官能基など）
   - 化学反応式
   - 分子式

2. **構造化データ**:
   - SMILES 表記への変換（可能な場合）
   - テキスト説明文の生成
   - 構成要素の抽出

3. **検索対応**:
   - 抽出したテキストを `extracted_text` フィールドに保存
   - 検索可能（searchable）に設定

### 図面解析

1. **抽出対象**:
   - 特許図面（断面図、斜視図など）
   - フローチャート
   - ブロック図

2. **説明文生成**:
   - 図面の構成要素を説明
   - 参照符号との対応付け
   - 技術的特徴の抽出

3. **検索対応**:
   - 生成した説明文を `extracted_text` フィールドに保存
   - 図面から得られる技術情報を検索可能に

### 表構造化

1. **抽出対象**:
   - 実施例の表（材料、配合比など）
   - 比較表
   - 測定結果表

2. **JSON 化**:
   - 行・列の構造を保持
   - ヘッダー情報の抽出
   - 数値データの型変換

3. **検索対応**:
   - 表のテキスト内容を `extracted_text` フィールドに保存
   - JSON データを `structured_data` フィールドに保存

### 構成要件への紐付け

1. **請求項との関連付け**:
   - 画像が関連する請求項番号を特定
   - 構成要件との対応付け

2. **参照符号の抽出**:
   - 図面中の参照符号（10、20 など）を抽出
   - 請求項のテキストと照合

---

## コスト管理要件

### Vision API コスト

1. **コスト見積もり**:
   - Vision API: 約 $0.01-0.02 / ページ（150dpi 画像）
   - 1 特許あたり平均 20 ページ: 約 $0.20-0.40
   - 10,000 特許の場合: 約 $2,000-4,000

2. **コスト最適化策**:
   - **選択的解析**: 化学式・図面を含むページのみ解析
   - **バッチ処理**: レート制限を考慮した段階的処理
   - **キャッシュ活用**: 同一 PDF の再解析を回避

3. **実行条件**:
   - **全 PDF 解析**: クリアランス用（高品質データ優先）
   - **部分解析**: ホワイトスペース用（基本情報のみで十分）

### 処理速度管理

1. **テキスト抽出速度**:
   - PyMuPDF: 1-2 秒/ページ（高速）
   - Tesseract OCR: 5-10 秒/ページ（中速）
   - Vision API: 15-30 秒/ページ（低速）

2. **画像解析速度**:
   - Vision API: 10-20 秒/画像（API レート制限依存）

3. **バッチ処理**:
   - 並列処理によるスループット向上
   - レート制限対策（TPM 制限）

---

## 非機能要件

1. **パフォーマンス**:
   - クリアランス検索: 1 件あたり 500ms 以内（検索のみ、PDF 処理は除く）
   - ホワイトスペース検索: 1000 件あたり 3 秒以内
   - **PDF データ投入**: 1 特許あたり 2-5 分（画像解析含む）

2. **可用性**:
   - Azure AI Search SLA: 99.9%
   - Redis キャッシュでクリアランス検索の高速化（TTL: 7 日間）

3. **拡張性**:
   - クリアランス用インデックス: 最大 10 万件
   - ホワイトスペース用インデックス: 最大 100 万件
   - **画像解析結果**: 1 特許あたり最大 100 画像

4. **データ整合性**:
   - 各インデックスに独立してデータ投入
   - 同じ特許番号のデータが重複しないよう管理
   - **PDF と XML の共存**: 同一特許番号で両方存在する場合は PDF 優先

---

## まとめ

この要件定義により、特許クリアランスとホワイトスペース探索で異なる Azure AI Search インデックスを使用できるようになります。また、**PDF を主要データソースとして採用し、Vision API による画像解析機能を追加**することで、より豊富な情報をインデックスに投入し、検索精度と分析品質を向上させます。

### 主な成果

1. **データソース分離**: クリアランス用とホワイトスペース用で最適化されたインデックス
2. **PDF 優先**: 特許公報の完全な情報（画像・図面含む）を活用
3. **画像解析**: 化学式、図面、表を抽出・構造化
4. **高品質データ**: Vision API により従来の XML 以上の情報を提供
5. **柔軟性**: XML フォールバックにより PDF 利用不可時も対応可能
