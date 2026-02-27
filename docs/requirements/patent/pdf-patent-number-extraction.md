# PDF特許番号抽出機能 要件定義書

## 1. 概要

### 1.1 目的

PDF形式の特許公報ファイルから特許番号を自動抽出し、Azure AI Searchで検索可能な形式に変換する機能を実装します。これにより、PDFファイル名に依存せず、PDF内容から正確な特許番号を取得できるようになります。

### 1.2 背景

現在、Azure AI Searchデータ投入においてPDFを主要データソースとして採用していますが、以下の課題があります：

1. **特許番号の抽出方法が未定義**:
   - PDFファイル名からの推定は信頼性が低い
   - PDF内容から特許番号を抽出する仕組みが必要

2. **検索可能な形式への変換が必要**:
   - 人間可読形式（例: `特開2021-123456`）
   - Google Patents標準形式（例: `JP2021123456A`）
   - 両方の形式で検索できる必要がある

3. **様々なPDF品質への対応**:
   - テキスト埋め込みPDF
   - スキャンPDF（画像のみ）
   - 低品質スキャンPDF

### 1.3 関連ドキュメント

- `/docs/spec-driven-dev/patent/azure-ai-search-data.md` - Azure AI Search データソース分離設計書（PDF優先・画像解析対応版）
- `/docs/requirements/patent/azure-ai-search-data.md` - Azure AI Search データソース分離要件定義書

---

## 2. 機能要件

### 2.1 特許番号フォーマット要件

#### 2.1.1 出力形式

PDFから抽出した特許番号は、以下の2形式で出力すること:

1. **patent_number** (人間可読形式・表示用):
   - **公開系**: `特開{年}-{番号}` （例: `特開2021-123456`）
   - **登録系**: `特許{番号}号` （例: `特許7748603号`）
   - **再公表系**: `再表{年}-{番号}`
   - **国際公開**: `WO{年}{番号}`

2. **patent_code** (Google Patents標準形式・検索用):
   - **形式**: `JP{番号}{Kind Code}`
   - **例**:
     - `JP2021123456A` （公開特許）
     - `JP7748603B2` （登録特許）
     - `JP2005132889A`

3. **kind_code** (公報種別):
   - `A`, `A1`: 公開特許
   - `B1`, `B2`: 登録特許
   - その他: 再公表、国際公開など

#### 2.1.2 正規化要件

抽出した特許番号は、以下のルールで正規化すること:

- スペース、スラッシュ、カンマを削除（ハイフンは保持）
- "PCT"プレフィックスを削除
- Kind Code（末尾のアルファベット1-2文字）を分離

### 2.2 抽出方法要件

#### 2.2.1 多層フォールバックシステム

特許番号抽出は、以下の4段階フォールバックシステムで実装すること:

**Layer 1: ファイル名推定（補助的）**
- **対象**: PDFファイル名
- **方法**: 正規表現パターンマッチング
- **優先度**: 低（補助的）
- **コスト**: 無料
- **処理時間**: < 0.01秒
- **信頼度**: 低（`confidence: low`）

**Layer 2: PyMuPDF埋め込みテキスト抽出 + 正規表現（優先）**
- **対象**: PDF埋め込みテキスト（最初の5ページ）
- **方法**: PyMuPDF (fitz) + 正規表現パターンマッチング
- **優先度**: 最高
- **コスト**: 無料
- **処理時間**: < 1秒
- **信頼度**: 高（`confidence: high`）

**Layer 3: Tesseract OCR + 正規表現**
- **対象**: PDFページ画像（最初の3ページ、600dpi）
- **方法**: Tesseract OCR + 正規表現パターンマッチング
- **優先度**: 中
- **コスト**: 無料
- **処理時間**: 5-10秒
- **信頼度**: 中（`confidence: medium`）

**Layer 4: Vision API + 正規表現（フォールバック）**
- **対象**: PDFページ画像（最初の2ページ、150dpi）
- **方法**: Azure OpenAI GPT-4o with Vision + 正規表現パターンマッチング
- **優先度**: 低（フォールバック）
- **コスト**: 約 $0.01-0.02 / PDF
- **処理時間**: 15-30秒
- **信頼度**: 高（`confidence: high`）

#### 2.2.2 正規表現パターン要件

以下の正規表現パターンで特許番号を抽出すること:

1. **Google Patents形式**:
   ```python
   r"JP([0-9]{10,13})([A-Z][0-9]?)"
   ```
   - 例: `JP2021123456A`, `JP7748603B2`

2. **日本語公開形式**:
   ```python
   r"特開([0-9]{4})-?([0-9]{6,7})"
   ```
   - 例: `特開2021-123456`, `特開2021123456`

3. **日本語登録形式**:
   ```python
   r"特許([0-9]{7})号"
   ```
   - 例: `特許7748603号`

### 2.3 性能要件

#### 2.3.1 処理時間要件

| 抽出方法 | 処理時間目標 | 最大処理時間 |
|---------|------------|------------|
| Layer 1: ファイル名 | < 0.01秒 | 0.1秒 |
| Layer 2: PyMuPDF | < 1秒 | 3秒 |
| Layer 3: Tesseract OCR | < 10秒 | 30秒 |
| Layer 4: Vision API | < 30秒 | 60秒 |

#### 2.3.2 精度要件

| 抽出方法 | 精度目標 | 備考 |
|---------|---------|------|
| Layer 2: PyMuPDF | > 95% | テキスト埋め込みPDFの場合 |
| Layer 3: Tesseract OCR | > 85% | スキャンPDFの場合 |
| Layer 4: Vision API | > 95% | 低品質スキャンPDFの場合 |

#### 2.3.3 コスト要件

- **無料層の優先**: Layer 1-3を優先的に使用
- **Vision APIの最小化**: Layer 4はフォールバックとしてのみ使用
- **ページ数制限**: Vision APIは最初の2ページのみ処理（コスト削減）

**コスト見積もり**:
- Layer 1-3: 無料
- Layer 4: 約 $0.01-0.02 / PDF
- **年間コスト目標**: < $200（10,000件のうち20%がLayer 4を使用する場合）

### 2.4 エラーハンドリング要件

#### 2.4.1 エラーケース

以下のエラーケースに対応すること:

1. **テキスト抽出失敗**:
   - **原因**: スキャンPDF、画像PDF
   - **対応**: Tesseract OCR → Vision API にフォールバック

2. **特許番号が見つからない**:
   - **原因**: 表紙ページなし、フォーマット不一致
   - **対応**: ファイル名から推定 → それでも失敗時はエラーログを記録し、仮のpatent_code（UUID）を生成

3. **Kind Code不明**:
   - **原因**: 公報種別が読み取れない
   - **対応**: デフォルト "A" を使用

4. **複数の特許番号が検出**:
   - **原因**: 引用文献を含む
   - **対応**: 最初に検出された番号を採用

5. **OCR誤認識**:
   - **原因**: スキャン品質低下
   - **対応**: Vision API にフォールバック

#### 2.4.2 フォールバック戦略

```
特許番号抽出失敗
  ↓
ファイル名から推定を試行
  ↓（失敗時）
エラーログを記録
  ↓
仮のpatent_code生成（UNKNOWN_{UUID}）
  ↓
処理続行（エラーで中断しない）
```

#### 2.4.3 信頼度スコア要件

抽出結果には、以下の信頼度スコアを付与すること:

| 信頼度 | 条件 |
|-------|------|
| `high` | Layer 2（PyMuPDF）または Layer 4（Vision API）で抽出成功 |
| `medium` | Layer 3（Tesseract OCR）で抽出成功 |
| `low` | Layer 1（ファイル名）で抽出成功 |
| `none` | 全ての層で抽出失敗 |

### 2.5 データ統合要件

#### 2.5.1 Azure AI Search インデックス統合

抽出した特許番号は、以下のAzure AI Searchインデックスフィールドに投入すること:

```python
SearchField(name="patent_number", type=String, searchable=True, filterable=True)
SearchField(name="patent_code", type=String, searchable=True, filterable=True)
SimpleField(name="kind_code", type=String, filterable=True)
```

#### 2.5.2 データ投入スクリプト統合

`batch_ingest_job_pdf_first.py` スクリプト内で、以下のフローで特許番号を抽出すること:

```
PDFファイル
  ↓
PatentPdfParser.parse_patent_pdf()
  ├─ PatentNumberExtractor.extract_patent_number() ← 【新規】
  ├─ PatentPdfTextParser（テキスト抽出）
  └─ PatentPdfImageAnalyzer（画像解析）
  ↓
統合データ生成
  ├─ patent_number: "特開2021-123456"
  ├─ patent_code: "JP2021123456A"
  ├─ kind_code: "A"
  ├─ title, summary, claims, ...
  └─ image_analysis_results
  ↓
Azure AI Search インデックス投入
```

---

## 3. 非機能要件

### 3.1 拡張性要件

- **新しい特許番号フォーマット対応**: 正規表現パターンを追加するだけで対応可能
- **新しい抽出方法の追加**: Layerを追加するだけで対応可能

### 3.2 保守性要件

- **疎結合設計**: 各Layerは独立して動作すること
- **テスタビリティ**: 各Layerは単体テスト可能であること
- **ログ出力**: 抽出方法、信頼度スコア、処理時間をログ出力すること

### 3.3 互換性要件

- **既存XMLパーサーとの互換性**: 同じpatent_number/patent_code形式を出力すること
- **Azure AI Searchスキーマとの互換性**: 既存のインデックススキーマに適合すること

---

## 4. ユースケース

### 4.1 ユースケース1: テキスト埋め込みPDFから抽出

**前提条件**:
- PDF内にテキストが埋め込まれている
- ファイル名: `JP2021123456.pdf`

**処理フロー**:
1. Layer 1（ファイル名）で `JP2021123456` を検出 → 信頼度低
2. Layer 2（PyMuPDF）で `JP2021123456A` を検出 → 信頼度高
3. 結果:
   ```json
   {
     "patent_number": "特開2021-123456",
     "patent_code": "JP2021123456A",
     "kind_code": "A",
     "extraction_method": "pymupdf",
     "confidence": "high"
   }
   ```

### 4.2 ユースケース2: スキャンPDFから抽出

**前提条件**:
- PDF内にテキストが埋め込まれていない（画像のみ）
- ファイル名: `unknown.pdf`

**処理フロー**:
1. Layer 1（ファイル名）で検出失敗
2. Layer 2（PyMuPDF）で検出失敗（テキストなし）
3. Layer 3（Tesseract OCR）で `特開2021-123456` を検出 → 信頼度中
4. 結果:
   ```json
   {
     "patent_number": "特開2021-123456",
     "patent_code": "JP2021123456A",
     "kind_code": "A",
     "extraction_method": "ocr",
     "confidence": "medium"
   }
   ```

### 4.3 ユースケース3: 低品質スキャンPDFから抽出

**前提条件**:
- PDF内にテキストが埋め込まれていない
- スキャン品質が低く、OCRで読み取れない
- ファイル名: `patent.pdf`

**処理フロー**:
1. Layer 1（ファイル名）で検出失敗
2. Layer 2（PyMuPDF）で検出失敗
3. Layer 3（Tesseract OCR）で検出失敗（OCR精度低）
4. Layer 4（Vision API）で `JP7748603B2` を検出 → 信頼度高
5. 結果:
   ```json
   {
     "patent_number": "特許7748603号",
     "patent_code": "JP7748603B2",
     "kind_code": "B2",
     "extraction_method": "vision_api",
     "confidence": "high"
   }
   ```

### 4.4 ユースケース4: 抽出失敗時の処理

**前提条件**:
- PDFに特許番号が記載されていない（社内資料など）
- ファイル名: `internal_doc.pdf`

**処理フロー**:
1. Layer 1-4 全てで検出失敗
2. エラーログを記録
3. 仮のpatent_codeを生成（`UNKNOWN_a1b2c3d4`）
4. 結果:
   ```json
   {
     "patent_number": "UNKNOWN_a1b2c3d4",
     "patent_code": "UNKNOWN_a1b2c3d4",
     "kind_code": null,
     "extraction_method": "fallback",
     "confidence": "none"
   }
   ```
5. 処理続行（エラーで中断しない）

---

## 5. 受入基準

### 5.1 機能受入基準

- [ ] Layer 1-4のフォールバックシステムが正常に動作する
- [ ] 3種類の正規表現パターンで特許番号を抽出できる
- [ ] patent_number, patent_code, kind_codeが正しく出力される
- [ ] 信頼度スコアが正しく付与される

### 5.2 性能受入基準

- [ ] Layer 2（PyMuPDF）の処理時間が3秒以内
- [ ] Layer 3（Tesseract OCR）の処理時間が30秒以内
- [ ] Layer 4（Vision API）の処理時間が60秒以内
- [ ] テキスト埋め込みPDFの精度が95%以上

### 5.3 エラーハンドリング受入基準

- [ ] 全ての層で抽出失敗時、エラーで中断せず処理続行する
- [ ] 仮のpatent_code（UNKNOWN_{UUID}）が生成される
- [ ] エラーログが正しく記録される

### 5.4 統合受入基準

- [ ] Azure AI Searchインデックスに正しくデータ投入される
- [ ] patent_number/patent_codeで検索できる
- [ ] 既存XMLパーサーと同じ形式で出力される

---

## 6. 制約事項

### 6.1 技術的制約

- **対象国**: 日本特許のみ（JP形式）
- **対象公報種別**: 公開（A）、登録（B1, B2）のみ
- **PDF形式**: PDF 1.4以降
- **言語**: 日本語および英語

### 6.2 運用制約

- **Vision API利用制限**: 月間10,000リクエスト以内
- **処理時間制限**: 1PDFあたり最大60秒
- **ファイルサイズ制限**: 最大50MB

---

## 7. 用語集

| 用語 | 説明 |
|------|------|
| patent_number | 人間可読形式の特許番号（例: 特開2021-123456） |
| patent_code | Google Patents標準形式の特許番号（例: JP2021123456A） |
| kind_code | 公報種別（A: 公開、B1/B2: 登録） |
| PyMuPDF (fitz) | PDFからテキスト・画像を抽出するPythonライブラリ |
| Tesseract OCR | 光学文字認識エンジン |
| Vision API | Azure OpenAI GPT-4o with Vision（画像解析AI） |
| フォールバック | 失敗時に別の方法に切り替えること |
| 信頼度スコア | 抽出結果の信頼性を示す指標（high/medium/low/none） |

---

**ドキュメント作成日**: 2025-12-08
**バージョン**: 1.0
