# 特許番号抽出 - トラブルシューティングガイド

## 概要

このドキュメントでは、特許番号抽出処理で発生する問題のトラブルシューティング手順を説明します。

**関連ファイル:**
- `/mcp-server/app/api/infra/services/patent_number_extractor.py`
- `/mcp-server/app/api/infra/validators/patent_filename_validator.py`
- `/mcp-server/scripts/data/reprocess/retry_failed_patents.py`

---

## 抽出システム概要

### 3段階フォールバック方式

特許番号抽出は、以下の3段階フォールバックで実行されます:

| Layer | 方法 | 対象 | 信頼度 | 処理速度 |
|-------|------|------|--------|---------|
| Layer 1 | ファイル名解析 | ファイル名 | 低 | 最速 |
| Layer 2 | PyMuPDF + 正規表現 | PDF埋め込みテキスト | 高 | 速い |
| Layer 3 | Tesseract OCR + 正規表現 | PDFページ画像（800dpi、5ページ） | 中 | 遅い |

**抽出成功率の目安:**
- デジタルPDF（Layer 2成功）: **99%以上**
- スキャンPDF（Layer 3成功）: **90%以上**
- 全体: **95%以上**

---

## 一般的なエラーと対処法

### エラー: `特許番号の抽出に失敗しました`

**症状:**
```
ERROR 特許番号の抽出に失敗しました: filename=unknown_patent.pdf, pdf_size=1234.56KB, layers_tried=['filename', 'pymupdf', 'tesseract_ocr']
```

**原因:**
1. ファイル名が命名規則に従っていない
2. PDFがスキャン文書で、OCRでも読み取れない
3. 特許番号が表紙に記載されていない
4. PDFが破損している

**対処法:**

#### 1. ファイル名を確認する

推奨形式: `JP{number}{kind_code}.pdf`

**正しい例:**
- `JP2021123456A.pdf`
- `JP7748603B2.pdf`

**間違った例:**
- `patent_file.pdf` → ❌ 特許番号が含まれていない
- `JP2021-123456A.pdf` → ❌ ハイフンが含まれている

#### 2. PDFの品質を確認する

```bash
# PyMuPDFでテキストを抽出してみる
python -c "
import fitz
doc = fitz.open('unknown_patent.pdf')
print(doc[0].get_text()[:500])
"
```

**デジタルPDFの場合:**
- Layer 2（PyMuPDF）で成功するはず
- 失敗する場合は、PDFが破損している可能性

**スキャンPDFの場合:**
- Layer 3（Tesseract OCR）で成功するはず
- 失敗する場合は、解像度が低い、手書き文字、汚れなどの可能性

#### 3. ログから詳細情報を確認する

```bash
# 失敗ファイルをログから抽出
python scripts/data/reprocess/retry_failed_patents.py list \
  --log-file extraction.log \
  --output-csv failed_patents.csv
```

---

### エラー: `Tesseract OCR失敗`

**症状:**
```
WARNING Tesseract OCR失敗: [Errno 2] No such file or directory: 'tesseract'
```

**原因:**
Tesseract OCRがインストールされていない

**対処法:**

```bash
# macOS
brew install tesseract tesseract-lang

# Ubuntu/Debian
sudo apt-get install tesseract-ocr tesseract-ocr-jpn

# Docker環境（Dockerfileに追加）
RUN apt-get update && apt-get install -y \
    tesseract-ocr \
    tesseract-ocr-jpn
```

---

## 再処理手順

### 1. 失敗ファイルのリストアップ

```bash
cd mcp-server

# ログから失敗ファイルをリストアップ
python scripts/data/reprocess/retry_failed_patents.py list \
  --log-file extraction.log \
  --output-csv failed_patents.csv
```

**出力例:**
```csv
filename,patent_number,status
v2/pdfs/unknown_patent_1.pdf,,pending
v2/pdfs/unknown_patent_2.pdf,,pending
```

### 2. 特許番号を手動で入力

CSVファイルの `patent_number` カラムに正しい特許番号を入力:

```csv
filename,patent_number,status
v2/pdfs/unknown_patent_1.pdf,JP2021123456A,pending
v2/pdfs/unknown_patent_2.pdf,JP7748603B2,pending
```

### 3. バッチ再処理

```bash
# CSVファイルから一括再処理
python scripts/data/reprocess/retry_failed_patents.py batch \
  --csv-file failed_patents.csv \
  --container patent-pdfs
```

---

## ファイル名命名規則の徹底

### 推奨フォーマット

```
JP{number}{kind_code}.pdf
```

**詳細:**
- `JP`: 国コード（固定）
- `{number}`: 7-13桁の数字
- `{kind_code}`: 公報種別コード（A, A1, B1, B2など）

**例:**
| 形式 | 特許番号 | ファイル名 |
|------|---------|-----------|
| 公開特許 | 特開2021-123456 | `JP2021123456A.pdf` |
| 登録特許 | 特許7748603号 | `JP7748603B2.pdf` |

### ファイル名バリデーション

```python
from app.api.infra.validators import validate_patent_filename

result = validate_patent_filename("JP2021123456A.pdf")
print(result)
# {
#     "is_valid": True,
#     "patent_code": "JP2021123456A",
#     "warning": None
# }
```

---

## OCRチューニング

### 現在の設定

| パラメータ | 値 | 説明 |
|-----------|---|------|
| DPI | 800 | 解像度（Vision API削除後に600→800に向上） |
| ページ数 | 5 | 処理対象ページ数（Vision API削除後に3→5に拡大） |
| 言語 | eng+jpn | 英語+日本語 |
| PSM | 6 | ページセグメンテーションモード（通常の文書） |
| OEM | 3 | OCRエンジンモード（デフォルト） |

### カスタマイズ方法

`patent_number_extractor.py` の `_extract_text_with_ocr()` メソッドを編集:

```python
def _extract_text_with_ocr(self, pdf_binary: bytes) -> str:
    # ...

    # 解像度を変更（デフォルト: 800）
    pix = page.get_pixmap(dpi=1000)  # 1000dpiに向上

    # ページ数を変更（デフォルト: 5）
    if page_num > 10:  # 10ページに拡大
        break
```

---

## ログ監視

### 構造化ログの確認

抽出失敗時には、以下のJSON形式のログが出力されます:

```json
{
  "event": "patent_number_extraction_failed",
  "filename": "unknown_patent.pdf",
  "pdf_size_kb": 1234.56,
  "layers_attempted": ["filename", "pymupdf", "tesseract_ocr"]
}
```

**監視アラート設定例（Datadog）:**
```
logs("event:patent_number_extraction_failed").rollup("count").by("filename").last("5m") > 10
```

---

## よくある質問

### Q1: ファイル名を変更すれば抽出成功率は上がりますか？

**A:** はい。ファイル名を `JP{number}{kind_code}.pdf` 形式にすれば、Layer 1（ファイル名解析）で即座に抽出成功します。

### Q2: Vision APIを削除した影響は？

**A:**
- **抽出失敗率**: 推定1-3%増加（5%未満 → 6-8%）
- **コスト削減**: Vision API呼び出しコストが0になる
- **処理速度**: 最大2秒/ファイル高速化
- **対策**: OCRチューニング（DPI 800、ページ数5）で精度を維持

### Q3: OCRが遅すぎる場合は？

**A:** 以下の方法で高速化できます:
1. 処理ページ数を減らす（5 → 3）
2. DPIを下げる（800 → 600）
3. 並列処理数を増やす（`--max-concurrent 10`）

### Q4: 手書き特許文書の対処法は？

**A:** 手書き文書はOCRでの抽出が困難です。以下の対処法を推奨:
1. ファイル名を命名規則に従って変更
2. 再処理スクリプトで手動で特許番号を入力

---

## 関連ドキュメント

- [特許PDFデータ投入スクリプト](./scripts/patent_pdf_ingestion.md)
- [Azure AI Search設定ガイド](/docs/infra/deploy/azure/azure-ai-search.md)
- [再処理スクリプト詳細](../../scripts/data/reprocess/retry_failed_patents.py)

---

**作成日:** 2025-12-08
**バージョン:** 1.0
