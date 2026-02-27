# Azure AI Search - 特許PDFデータ投入スクリプト

## 概要

`patent_pdf_ingester.py` は Azure Blob Storage から特許PDFファイルを取得し、パース・ベクトル化して Azure AI Search に投入するスクリプトです。

**主な特徴:**
- PDFからの特許番号抽出（3段階フォールバック方式: ファイル名 → PyMuPDF → OCR）
- テキスト抽出（PyMuPDF）
- Embedding生成（Azure OpenAI）
- 並列処理対応（最大5並列）
- バッチ投入（1000件ずつ）
- 処理再開（既存スキップ）

**処理フロー:**
```
[PDF Blob] → [特許番号抽出] → [テキスト抽出] → [Embedding生成] → [AI Search投入]
```

**Script 場所:** `mcp-server/scripts/data/ingestion/patent_pdf_ingester.py`

---

## 事前準備

### 1. 環境変数の設定

`.env` ファイルに以下の環境変数を設定してください:

```bash
# Azure AI Search
AZURE_SEARCH_ENDPOINT=https://your-resource.search.windows.net
AZURE_SEARCH_API_KEY=your-search-api-key
AZURE_SEARCH_INDEX_NAME=patents-dev  # 開発環境用インデックス

# Azure Blob Storage
AZURE_STORAGE_CONNECTION_STRING=DefaultEndpointsProtocol=https;...
AZURE_STORAGE_CONTAINER_NAME=patent-pdfs

# Azure OpenAI (Embedding用)
AZURE_OPENAI_ENDPOINT=https://your-openai.openai.azure.com
AZURE_OPENAI_API_KEY=your-openai-api-key
AZURE_OPENAI_EMBEDDING_DEPLOYMENT_NAME=text-embedding-ada-002
```

### 2. Azure AI Search インデックスの作成

新規インデックスを作成してください（詳細は [patent_index_creation.md](./patent_index_creation.md) 参照）:

```bash
docker-compose exec mcp-server python scripts/data/index/manage_patent_search_index.py create
```

### 3. PDF ファイルのアップロード

Azure Blob Storage に PDFファイルをアップロードしてください（詳細は [patent_upload_to_blob.md](./patent_upload_to_blob.md) 参照）:

```bash
# PDFファイルをアップロード
docker-compose exec mcp-server python scripts/data/upload/upload_patents_to_blob.py \
  --source-type local \
  --source-path ./pdf-files \
  --file-type pdf \
  --prefix v2/pdfs/
```

---

## PDF データ投入処理フロー

```
[Azure Blob Storage: v2/pdfs/]
    ├── JP2024123456A.pdf
    ├── JP2023987654B1.pdf
    └── ...
         ↓
[1. 特許番号抽出（3段階フォールバック）]
    ├─ Layer 1: ファイル名解析
    ├─ Layer 2: PyMuPDF標準テキスト + 正規表現
    └─ Layer 3: Tesseract OCR + 正規表現（800dpi超高解像度、5ページ）
         ↓
    【抽出される特許番号フォーマット】
    ・patent_number: 日本国内向け人間可読形式
      - 公開特許: 特開YYYY-NNNNNN（例: 特開2025-036041）
      - 登録特許: 特許NNNNNNN号（例: 特許7748603号）
    ・patent_code: 国際的に通じるGoogle Patents形式
      - 公開特許: JPYYYYNNNNNNX（例: JP2025036041A）
      - 登録特許: JPNNNNNNNX（例: JP7748603B2）
         ↓
[2. テキスト抽出]
    └─ PyMuPDF でタイトル、要約、請求項を抽出
         ↓
[3. Embedding生成]
    └─ Azure OpenAI text-embedding-ada-002 (1536次元ベクトル)
         ↓
[4. ドキュメント作成]
    └─ Azure AI Search用のJSONドキュメント化
         ↓
[5. バッチ投入]
    └─ 1000件ずつ Azure AI Searchにバッチ投入
         ↓
[Azure AI Search: patents-dev]
```

### 特許番号フォーマットの詳細

特許番号は2つの形式で管理されます：

#### patent_number（日本国内向け人間可読形式）

| 特許種別 | フォーマット | 例 |
|---------|------------|-----|
| 公開特許 | `特開{年}-{番号}` | `特開2025-036041`, `特開2021-123456` |
| 登録特許 | `特許{番号}号` | `特許7748603号` |

- **公開特許**の番号は6桁または7桁（先頭ゼロを保持）
- ハイフン（`-`）で年と番号を区切る
- J-PlatPatでの検索に使用

#### patent_code（国際的に通じるGoogle Patents形式）

| 特許種別 | フォーマット | 例 |
|---------|------------|-----|
| 公開特許 | `JP{年}{番号}{Kind Code}` | `JP2025036041A`, `JP2021123456A` |
| 登録特許 | `JP{番号}{Kind Code}` | `JP7748603B2` |

- **Kind Code**: 公報種別（`A`: 公開、`B1`/`B2`: 登録）
- ハイフンなし、連続した文字列
- Google Patents、海外特許庁での検索に使用

#### 変換例

| patent_number | patent_code | Kind Code |
|--------------|-------------|-----------|
| `特開2025-036041` | `JP2025036041A` | `A` |
| `特開2021-123456` | `JP2021123456A` | `A` |
| `特許7748603号` | `JP7748603B2` | `B2` |

#### 実装詳細

- **抽出処理**: `mcp-server/app/api/infra/services/patent_number_extractor.py:26-133`
- **正規表現パターン**:
  - Google Patents形式: `r"JP([0-9]{7,13})([A-Z][0-9]?)"`
  - 日本語公開形式: `r"特開([0-9]{4})-?([0-9]{6,7})"`
  - 日本語登録形式: `r"特許([0-9]{7})号"`
- **双方向変換**: 日本語形式 ⇄ Google Patents形式の相互変換が可能

---

## 使い方と実行例

### 基本的な使い方

#### 1. 全PDFファイルを投入（環境変数から自動取得 - 推奨）

```bash
# クリアランス用環境にデータ投入
docker-compose exec mcp-server python scripts/data/ingestion/patent_pdf_ingester.py \
  --purpose clearance \
  --prefix v2/pdfs/

# ホワイトスペース用環境にデータ投入
docker-compose exec mcp-server python scripts/data/ingestion/patent_pdf_ingester.py \
  --purpose whitespace \
  --prefix v2/pdfs/
```

#### 1-2. 全PDFファイルを投入（従来の方法）

```bash
cd mcp-server
PYTHONPATH=. uv run python scripts/data/ingestion/patent_pdf_ingester.py \
  --prefix v2/pdfs/ \
  --batch-size 1000 \
  --max-concurrent 5
```

または Docker 環境:

```bash
docker-compose exec mcp-server python scripts/data/ingestion/patent_pdf_ingester.py \
  --prefix v2/pdfs/ \
  --batch-size 1000 \
  --max-concurrent 5
```

#### 2. テスト実行（10件のみ投入）

```bash
docker-compose exec mcp-server python scripts/data/ingestion/patent_pdf_ingester.py \
  --prefix v2/pdfs/ \
  --max-files 10
```

#### 3. 処理再開（既存ファイルのスキップ）

```bash
# デフォルトで既存をスキップ（フラグ不要）
docker-compose exec mcp-server python scripts/data/ingestion/patent_pdf_ingester.py \
  --prefix v2/pdfs/
```

#### 4. 強制再投入（既存ファイルを再処理）

```bash
docker-compose exec mcp-server python scripts/data/ingestion/patent_pdf_ingester.py \
  --prefix v2/pdfs/ \
  --force-reimport
```

#### 5. 範囲指定投入（ファイル100〜200のみ）

```bash
docker-compose exec mcp-server python scripts/data/ingestion/patent_pdf_ingester.py \
  --prefix v2/pdfs/ \
  --start-index 100 \
  --end-index 200
```

---

## 使い方オプション一覧

| オプション | 説明 | デフォルト値 |
|-----------|------|------------|
| `--container` | Blob Storageコンテナ名（明示的に指定する場合） | `None` |
| `--index-name` | Azure AI Searchインデックス名（明示的に指定する場合） | `None` |
| `--purpose, -p` | 用途 (`clearance` / `whitespace`) - 環境変数から自動取得 | `None` |
| `--prefix` | Blob Storage内のプレフィックス（フォルダ指定） | `""` (ルート) |
| `--batch-size` | バッチ投入時の Azure AI Search投入ずつ数 | `1000` |
| `--skip-existing` | デフォルトで既存スキップ | `False` |
| `--max-files` | 最大処理ファイル数（テスト用） | `None` (全て) |
| `--force-reimport` | 強制再投入（既存データを再処理） | `False` |
| `--max-concurrent` | 最大並列処理数 | `5` |
| `--start-index` | 処理開始ファイル番号（1始まり） | `None` |
| `--end-index` | 処理終了ファイル番号（1始まり） | `None` |
| `--metadata-csv` | メタデータCSVファイルのパス（オプション） | `None` |

**優先順位:**
- コンテナ名: `--container` > `--purpose` > エラー
- インデックス名: `--index-name` > `--purpose` > エラー

---

## メタデータCSVの使用

### 概要

特許PDFの投入時に、メタデータCSVファイルを指定することで、出願人、出願日、公知日などのメタデータを補完できます。

**主な用途:**
- J-PlatPatからエクスポートしたメタデータを活用
- クリアランス/ホワイトスペース探索用の特許メタデータの統合
- 手動で管理されたメタデータの反映

**補完されるフィールド:**
- `applicant`: 出願人/権利者
- `application_date`: 出願日（ISO 8601形式）
- `publication_date`: 公知日（ISO 8601形式）

### CSVフォーマット

メタデータCSVは以下のカラムを含む必要があります：

| カラム名 | 説明 | 例 |
|---------|------|-----|
| `文献番号` | 特許番号（日本語形式） | `特開2025-036041`, `特許7748603` |
| `出願人/権利者` | 出願人または権利者の名称 | `旭化成株式会社` |
| `出願日` | 出願日（YYYY/MM/DD形式） | `2024/03/25` |
| `公知日` | 公開日または公告日（YYYY/MM/DD形式） | `2025/03/14` |
| `公開番号` | 公開番号（オプション） | `特開2025-036041` |
| `登録番号` | 登録番号（オプション） | `特許7759425` |

**サンプルCSV:**
```csv
文献番号,出願番号,出願日,公知日,発明の名称,出願人/権利者,FI,公開番号,公告番号,登録番号,審判番号,その他,ステージ,イベント詳細,文献URL
特開2025-036041,特願2024-048472,2024/03/25,2025/03/14,感光性樹脂積層体及びその適用,長春人造樹脂廠股▲分▼有限公司,G03F7/004,特開2025-036041,,特許7759425,,,特許 有効,登録公報の発行,https://www.j-platpat.inpit.go.jp/c1801/PU/JP-2025-036041/11/ja
特開2025-026431,特願2024-165848,2024/10/10,2025/02/21,樹脂組成物,住友化学株式会社,C08L67/00,特開2025-026431,,,,,出願 審査中,,https://www.j-platpat.inpit.go.jp/c1801/PU/JP-2025-026431/11/ja
特許7748603,特願2023-114320,2023/07/12,2024/10/30,ポリエステル樹脂組成物,旭化成株式会社,C08L67/02,,,,,,特許 有効,登録公報の発行,https://www.j-platpat.inpit.go.jp/c1801/PU/JP-7748603/11/ja
```

### 使用例

#### 1. メタデータCSVを使用してPDFを投入

```bash
# クリアランス用メタデータCSVを指定
docker-compose exec mcp-server python scripts/data/ingestion/patent_pdf_ingester.py \
  --purpose clearance \
  --prefix v2/pdfs/ \
  --metadata-csv /path/to/クリアランス特許メタデータ.csv
```

```bash
# ホワイトスペース用メタデータCSVを指定
docker-compose exec mcp-server python scripts/data/ingestion/patent_pdf_ingester.py \
  --purpose whitespace \
  --prefix v2/pdfs/ \
  --metadata-csv /path/to/ホワイトスペース_機構材_メタデータ.csv
```

#### 2. サンプルメタデータCSVでテスト実行

```bash
# サンプルCSVでテスト（10件のみ投入）
docker-compose exec mcp-server python scripts/data/ingestion/patent_pdf_ingester.py \
  --prefix v2/pdfs/ \
  --max-files 10 \
  --metadata-csv docs/domains/patent/sample/特許PDF/meta-data/クリアランス特許メタデータ.csv
```

### マッチングロジック

メタデータCSVのマッチングは以下のように動作します：

1. **PDFから特許番号を抽出**（3段階フォールバック）
   - 例: `JP2025036041A` （patent_code）

2. **CSVの複数カラムからpatent_codeを生成**
   - `文献番号`: `特開2025-036041` → `JP2025036041A`
   - `公開番号`: `特開2025-036041` → `JP2025036041A`
   - `登録番号`: `特許7759425` → `JP7759425B2`

3. **patent_codeでマッチング**
   - マッチした場合: メタデータをドキュメントに補完
   - マッチしない場合: メタデータフィールドは `None`（従来通り）

4. **ベストエフォート方式**
   - CSVファイルが存在しない、またはCSV読み込みに失敗した場合でも処理は継続
   - 警告ログが出力され、メタデータなしで投入される

### 注意事項

- **文字エンコーディング**: CSVは `utf-8-sig` (BOM付きUTF-8) で保存してください
- **日付フォーマット**: `YYYY/MM/DD` 形式（例: `2024/03/25`）を使用してください
- **特許番号の正規化**:
  - `特許7748603` → `特許7748603号` （"号"が自動補完されます）
- **複数番号マッチング**: 同一特許が公開番号と登録番号の両方を持つ場合、どちらでもマッチします
  - 例: `JP2025036041A` と `JP7759425B2` が同じ特許メタデータにマッチ

### トラブルシューティング

#### メタデータがマッチしない場合

1. **CSVの特許番号フォーマットを確認**
   ```bash
   # CSVの内容を確認
   head -n 5 クリアランス特許メタデータ.csv
   ```

2. **PDFファイル名を確認**
   ```bash
   # Blob Storage内のファイル名を確認
   az storage blob list --container-name clearance-patents --prefix v2/pdfs/ --query "[].name" -o table
   ```

3. **ログでマッチング結果を確認**
   ```
   [DEBUG] メタデータマッチング成功: JP2025036041A
   [DEBUG] メタデータマッチング失敗: JP9999999999A
   ```

#### CSVファイルが見つからない場合

```
[WARNING] メタデータCSVの読み込みに失敗しました: FileNotFoundError: CSVファイルが見つかりません: /path/to/file.csv
[WARNING] メタデータなしで処理を続行します
```

- CSVパスが正しいか確認してください
- 相対パスではなく絶対パスを使用することを推奨します

### オプションの詳細説明

#### --prefix

Blob Storage内のPDFファイルのプレフィックス（フォルダ指定）を指定します。

```bash
# v2/pdfs/ 配下のPDFを処理
python patent_pdf_ingester.py --prefix v2/pdfs/

# v3/pdfs/clearance/ 配下のPDFを処理
python patent_pdf_ingester.py --prefix v3/pdfs/clearance/
```

#### --batch-size

Azure AI Searchへの投入ずつ数を指定します。大きすぎると一時メモリ消費が増え、小さすぎると投入回数が増えます。

```bash
# 500件ずつ投入（メモリ節約）
python patent_pdf_ingester.py --prefix v2/pdfs/ --batch-size 500

# 2000件ずつ投入（高速化）
python patent_pdf_ingester.py --prefix v2/pdfs/ --batch-size 2000
```

#### --max-concurrent

並列処理数を指定します。Azure OpenAIのレート制限に注意して設定してください。

```bash
# 並列数を10に増やす（高速化、レート制限注意）
python patent_pdf_ingester.py --prefix v2/pdfs/ --max-concurrent 10

# 並列数を3に減らす（安定性重視）
python patent_pdf_ingester.py --prefix v2/pdfs/ --max-concurrent 3
```

#### --start-index / --end-index

複数プロセスで並列化したい場合に使用します。

```bash
# プロセス1: ファイル1〜1000を処理
python patent_pdf_ingester.py --prefix v2/pdfs/ --start-index 1 --end-index 1000 &

# プロセス2: ファイル1001〜2000を処理
python patent_pdf_ingester.py --prefix v2/pdfs/ --start-index 1001 --end-index 2000 &

# プロセス3: ファイル2001〜3000を処理
python patent_pdf_ingester.py --prefix v2/pdfs/ --start-index 2001 --end-index 3000 &
```

---

## 実行ログ

```
============================================================
特許PDFデータ投入処理を開始します
============================================================
プレフィックス: v2/pdfs/
バッチサイズ: 1000
既存スキップ: False
強制再処理: False
最大並列処理数: 5
============================================================
PDFファイル一覧を取得中...
└─ファイル数: 1,500 件
並列処理を開始します（最大5 並列）
処理中 [1 - 5 / 1,500 ] (5 ファイル並列)
[1/1500] 処理中: v2/pdfs/JP2024123456A.pdf
[2/1500] 処理中: v2/pdfs/JP2024123457A.pdf
[3/1500] 処理中: v2/pdfs/JP2024123458A.pdf
[4/1500] 処理中: v2/pdfs/JP2024123459A.pdf
[5/1500] 処理中: v2/pdfs/JP2024123460A.pdf
処理中 [6 - 10 / 1,500 ] (5 ファイル並列)
...
ドキュメントバッチ投入中: 1000件
投入完了: 1,000件
ドキュメントバッチ投入中: 500件
投入完了: 500件
============================================================
処理完了
============================================================
処理時間: 1250.43秒
対象ファイル数: 1500件
処理成功: 1480件
スキップ: 10件
失敗: 10件
投入完了: 1480件
============================================================
```

---

## パフォーマンス

### 処理速度の目安

| 並列数 | 処理速度 (ファイル/秒) | 1000件完了時の所要時間 |
|-------|---------------------|------------------|
| 1 | 0.5 | 約33分 |
| 3 | 1.2 | 約14分 |
| 5 | 1.8 | 約9分 |
| 10 | 2.5 | 約7分 |

**注意点:**
- Azure OpenAI のレート制限に依存し、並列数を増やしすぎるとメモリ消費量が増加して逆効果になります
- 推奨並列数: 5〜10（TPM/RPMレート制限次第で調整）

### メモリ使用量

| バッチサイズ | メモリ使用量（概算） |
|------------|------------------|
| 500 | 約500MB |
| 1000 | 約1GB |
| 2000 | 約2GB |

---

## エラーハンドリング

### エラー: `特許番号抽出失敗`

**原因:** PDFから特許番号を抽出できませんでした。

**対処法:**
1. ファイル名が正しいか確認（例: `JP2024123456A.pdf`）
2. PDFが壊れていないか確認
3. OCRチューニング設定を確認（DPI: 800、ページ数: 5）

### エラー: `Embeddingエラー`

**原因:** Azure OpenAI のレート制限に達しました。

**対処法:**
1. 並列数を減らす: `--max-concurrent 3`
2. 少し待機してから再実行
3. Azure OpenAI のクォータを確認

### エラー: `投入失敗しました`

**原因:** Azure AI Search への投入に失敗しました。

**対処法:**
1. インデックスが存在するか確認
2. ドキュメントスキーマが正しいか確認
3. Azure AI Search の状態確認

### 警告: `トークン数 XXX が YYY を超過しました`

**原因:** 特許文書のトークン数が上限（8192）を超えました。

**対処法:**
- 警告のみで処理は継続します
- Embeddingテキストは切り詰められて逆効果になりますが、致命的な問題ではありません

---

## クリアランス / ホワイトスペース探索のインデックス管理

Phase 3 以降では、用途別にインデックスを分離管理します:

### クリアランス用インデックスへの投入

```bash
# 環境変数を設定
export AZURE_SEARCH_INDEX_NAME=patents-clearance-index
export AZURE_STORAGE_CONTAINER_NAME=clearance-patents

# 投入実行
docker-compose exec mcp-server python scripts/data/ingestion/patent_pdf_ingester.py \
  --prefix v2/pdfs/
```

### ホワイトスペース探索用インデックスへの投入

```bash
# 環境変数を設定
export AZURE_SEARCH_INDEX_NAME=patents-whitespace-index
export AZURE_STORAGE_CONTAINER_NAME=whitespace-patents

# 投入実行
docker-compose exec mcp-server python scripts/data/ingestion/patent_pdf_ingester.py \
  --prefix v2/pdfs/
```

---

## 関連ドキュメント

- [特許インデックス作成スクリプト](./patent_index_creation.md)
- [特許データ投入スクリプト（XML版）](./patent_ingestion.md)
- [Blob Storage アップロードスクリプト](./patent_upload_to_blob.md)
- [Azure AI Search データ仕様書（設計書）](/docs/spec-driven-dev/patent/azure-ai-search-data.md)

---

**作成日:** 2025-12-08
**バージョン:** 1.0
