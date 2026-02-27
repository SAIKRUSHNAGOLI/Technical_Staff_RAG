# 特許の構成表作成 AI Agent 機能 設計書 Ver.2.0

## 1. 概要

### 1.1 目的

本設計書は、特許の構成表作成 AI Agent Ver.2 の詳細設計を定義します。Ver.2 では、以下の 2 つの主要機能を追加します：

1. **画像表示機能の完成**: MCP Server で抽出済みの請求項関連画像を Frontend で表示
2. **エクスポート機能の追加**: 構成表データを CSV/Excel/PDF 形式でエクスポート

### 1.2 Ver.1 からの変更点

- **Backend（AI Agent Server、System Server）**: 変更なし（Ver.1 で実装済み）
- **Frontend**: 画像表示コンポーネント、エクスポート機能を新規実装
- **MCP Server**: 変更なし（Ver.1 で画像抽出機能実装済み）

### 1.3 設計原則

- **既存実装の活用**: Ver.1 で実装済みの Backend 機能を最大限活用
- **コンポーネント設計**: 再利用可能なコンポーネント設計
- **段階的リリース**: 画像表示機能（Phase 1）→ エクスポート機能（Phase 2）の順で実装
- **テスト駆動**: テストカバレッジ 80%以上を維持

---

## 2. アーキテクチャ設計

### 2.1 システム構成（変更なし）

```
┌─────────────┐
│   Frontend  │ (React/Vite)
│             │ - AI Agent選択UI
│             │ - PDFアップロードUI
│             │ - 構成表テーブル表示
│             │ - [NEW] 画像表示コンポーネント
│             │ - [NEW] エクスポート機能
└──────┬──────┘
       │ REST API (統合API)
       │ POST /api/threads/:threadId/messages
       │ {agentType: "PATENT_STRUCTURE_TABLE", fileData: "base64..."}
       ↓
┌─────────────┐
│   System    │ (Node.js/Hono)
│   Server    │ - API Gateway
│             │ - AgentDispatcher
│             │ - Thread/Message管理
│             │ - タスク管理
└──────┬──────┘
       │ REST API
       │ POST /patent-structure-table/extract
       ↓
┌─────────────┐
│ AI Agent    │ (Python/FastAPI)
│   Server    │ - Patent Structure Table Service
│             │ - MCP Server連携
└──────┬──────┘
       │ MCP Protocol (HTTP/SSE)
       │ POST /mcp-http
       │ {method: "tools/call", name: "patent_claim_extract"}
       ↓
┌─────────────┐
│ MCP Server  │ (Python/FastAPI)
│             │ - patent_claim_extract ツール
│             │ - Azure OpenAI Vision API
│             │ - PyMuPDF (PDF処理)
│             │ - [DONE] 画像抽出機能（Ver.1で実装済み）
└─────────────┘
```

### 2.2 Ver.2 で追加する機能

#### 2.2.1 Frontend

1. **画像表示コンポーネント**:

   - `ClaimImageViewer`: 画像表示の親コンポーネント
   - `ImageThumbnail`: サムネイル表示コンポーネント
   - `ImageModal`: 拡大表示モーダルコンポーネント
   - `ImageDownloadButton`: 画像ダウンロードボタン

2. **エクスポート機能**:
   - `ExportButtonGroup`: エクスポートボタン群コンポーネント
   - CSV エクスポートロジック
   - Excel エクスポートロジック（ExcelJS）
   - PDF エクスポートロジック（jsPDF）

#### 2.2.2 Backend（変更なし）

- AI Agent Server: Ver.1 で実装済み、変更なし
- System Server: Ver.1 で実装済み、変更なし
- MCP Server: Ver.1 で画像抽出機能実装済み、変更なし

---

## 3. 画像表示機能の設計

### 3.1 データフロー

```
[MCP Server] → [AI Agent Server] → [System Server] → [Frontend]
    ↓               ↓                    ↓                ↓
画像抽出      レスポンス中継      DB保存          画像表示
(Ver.1済)     (Ver.1済)          (Ver.1済)       [NEW]
```

**Ver.2 で実装する部分**: Frontend の画像表示のみ

### 3.2 データ構造（既存）

MCP Server から返却される画像データ構造（Ver.1 で実装済み）：

```typescript
interface ClaimImageSchema {
  image_data: string; // Base64エンコード画像データ
  image_format: string; // 画像形式（png, jpeg, tiff等）
  page_number: number; // ページ番号
  position_x: number; // X座標
  position_y: number; // Y座標
  width: number; // 幅（ピクセル）
  height: number; // 高さ（ピクセル）
  reference_tag: string; // 参照タグ（【化1】等）
}

interface PatentClaimItem {
  item_number: string; // 構成要素番号
  description: string; // 構成要素の説明
  reference_numbers: string[]; // 参照符号リスト
  images: ClaimImageSchema[]; // 構成要素関連画像
}

interface PatentClaim {
  claim_number: string; // 請求項番号
  claim_text: string; // 請求項全文
  claim_type: string; // 独立/従属
  claim_items: PatentClaimItem[]; // 構成要素リスト
  summary: string; // 請求項の概要
  images: ClaimImageSchema[]; // 請求項関連画像（構成要素に紐づかない）
}

interface PatentClaimExtractResult {
  patent_number: string; // 特許番号
  patent_code: string; // 特許コード
  title: string; // 発明の名称
  claims: PatentClaim[]; // 請求項リスト
  summary: string; // 全体の概要
}
```

### 3.3 Frontend コンポーネント設計

#### 3.3.1 ディレクトリ構成

```bash
frontend/src/components/pages/talk-room/parts/
├── patent-structure-table/
│   ├── index.tsx                      # 構成表テーブル（既存）
│   ├── ClaimImagesCard.tsx            # [NEW] 請求項関連画像カード
│   ├── ImageThumbnail.tsx             # [NEW] サムネイル表示
│   ├── ImageModal.tsx                 # [NEW] 拡大表示モーダル
│   └── ImageDownloadButton.tsx        # [NEW] ダウンロードボタン
```

#### 3.3.2 ClaimImagesCard コンポーネント

**責務**: 請求項に関連する全画像を独立したカードとして表示

```typescript
interface ClaimImagesCardProps {
  claimNumber: string; // 請求項番号
  patentNumber: string; // 特許番号
  allImages: ClaimImageSchema[]; // 請求項レベル + 構成要素レベルの全画像
}

export const ClaimImagesCard: React.FC<ClaimImagesCardProps> = ({
  claimNumber,
  patentNumber,
  allImages,
}) => {
  const [selectedImageIndex, setSelectedImageIndex] = React.useState<
    number | null
  >(null);

  // 画像がない場合は何も表示しない
  if (allImages.length === 0) {
    return null;
  }

  return (
    <Card className="mt-4">
      <CardHeader>
        <CardTitle>請求項 {claimNumber} の関連画像 ({allImages.length}枚)</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
          {allImages.map((image, index) => (
            <ImageThumbnail
              key={index}
              image={image}
              onClick={() => setSelectedImageIndex(index)}
            />
          ))}
        </div>
      </CardContent>

      {selectedImageIndex !== null && (
        <ImageModal
          images={allImages}
          currentIndex={selectedImageIndex}
          onClose={() => setSelectedImageIndex(null)}
          onNavigate={setSelectedImageIndex}
          patentNumber={patentNumber}
          claimNumber={claimNumber}
        />
      )}
    </Card>
  );
};
```

#### 3.3.3 ImageThumbnail コンポーネント

**責務**: サムネイル画像の表示

```typescript
interface ImageThumbnailProps {
  image: ClaimImageSchema;
  onClick: () => void;
}

export const ImageThumbnail: React.FC<ImageThumbnailProps> = ({
  image,
  onClick,
}) => {
  const imageDataUrl = `data:image/${image.image_format};base64,${image.image_data}`;

  return (
    <div
      className="relative cursor-pointer border-2 border-gray-300 rounded-md hover:border-blue-500 transition-colors"
      onClick={onClick}
      role="button"
      tabIndex={0}
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") {
          onClick();
        }
      }}
    >
      <img
        src={imageDataUrl}
        alt={`${image.reference_tag} (${image.page_number}ページ)`}
        className="w-full h-36 object-contain"
      />
      <div className="absolute bottom-0 left-0 right-0 bg-black bg-opacity-60 text-white text-xs px-1 py-0.5 text-center">
        {image.reference_tag}
      </div>
    </div>
  );
};
```

#### 3.3.4 ImageModal コンポーネント

**責務**: 画像の拡大表示とナビゲーション

```typescript
interface ImageModalProps {
  images: ClaimImageSchema[];
  currentIndex: number;
  onClose: () => void;
  onNavigate: (index: number) => void;
  patentNumber: string;
  claimNumber: string;
}

export const ImageModal: React.FC<ImageModalProps> = ({
  images,
  currentIndex,
  onClose,
  onNavigate,
  patentNumber,
  claimNumber,
}) => {
  const currentImage = images[currentIndex];
  const imageDataUrl = `data:image/${currentImage.image_format};base64,${currentImage.image_data}`;

  const handlePrevious = () => {
    if (currentIndex > 0) {
      onNavigate(currentIndex - 1);
    }
  };

  const handleNext = () => {
    if (currentIndex < images.length - 1) {
      onNavigate(currentIndex + 1);
    }
  };

  // キーボードショートカット
  React.useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
      if (e.key === "ArrowLeft") handlePrevious();
      if (e.key === "ArrowRight") handleNext();
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [currentIndex]);

  return (
    <Dialog open={true} onOpenChange={onClose}>
      <DialogContent className="max-w-4xl">
        <DialogHeader>
          <DialogTitle>
            {currentImage.reference_tag} ({currentIndex + 1} / {images.length})
          </DialogTitle>
          <DialogDescription>
            特許番号: {patentNumber} | 請求項: {claimNumber} | ページ: {currentImage.page_number}
          </DialogDescription>
        </DialogHeader>

        <div className="relative flex items-center justify-center bg-gray-100 rounded-md p-4">
          <img
            src={imageDataUrl}
            alt={`${currentImage.reference_tag} (${currentImage.page_number}ページ)`}
            className="max-w-full max-h-[600px] object-contain"
          />
        </div>

        <div className="flex items-center justify-between">
          <Button
            onClick={handlePrevious}
            disabled={currentIndex === 0}
            variant="outline"
          >
            <ChevronLeft className="w-4 h-4" /> 前へ
          </Button>

          <ImageDownloadButton
            image={currentImage}
            patentNumber={patentNumber}
            claimNumber={claimNumber}
          />

          <Button
            onClick={handleNext}
            disabled={currentIndex === images.length - 1}
            variant="outline"
          >
            次へ <ChevronRight className="w-4 h-4" />
          </Button>
        </div>

        <div className="text-sm text-gray-600">
          <p>形式: {currentImage.image_format.toUpperCase()}</p>
          <p>
            サイズ: {currentImage.width} x {currentImage.height} ピクセル
          </p>
        </div>
      </DialogContent>
    </Dialog>
  );
};
```

#### 3.3.5 ImageDownloadButton コンポーネント

**責務**: 画像のダウンロード

```typescript
interface ImageDownloadButtonProps {
  image: ClaimImageSchema;
  patentNumber: string;
  claimNumber: string;
}

export const ImageDownloadButton: React.FC<ImageDownloadButtonProps> = ({
  image,
  patentNumber,
  claimNumber,
}) => {
  const handleDownload = () => {
    const imageDataUrl = `data:image/${image.image_format};base64,${image.image_data}`;

    // ファイル名生成
    const filename =
      [
        patentNumber,
        `claim_${claimNumber}`,
        image.reference_tag.replace(/【|】/g, ""), // 【化1】 → 化1
      ]
        .join("_") + `.${image.image_format}`;

    // ダウンロード処理
    const link = document.createElement("a");
    link.href = imageDataUrl;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  return (
    <Button onClick={handleDownload} variant="outline">
      <Download className="w-4 h-4 mr-2" />
      ダウンロード
    </Button>
  );
};
```

### 3.4 既存コンポーネントへの統合

#### 3.4.1 PatentStructureTable コンポーネント更新

**場所**: `frontend/src/components/pages/talk-room/parts/patent-structure-table/index.tsx`

**変更内容**:
- 構成表テーブルから画像カラムを削除
- 各請求項の構成表テーブルの後に、独立した画像カードを配置

```typescript
export const PatentStructureTable: React.FC<PatentStructureTableProps> = ({
  structuredData,
}) => {
  return (
    <Card className="mt-4">
      <CardHeader>
        <CardTitle>特許の構成表</CardTitle>
        <CardDescription>
          特許番号: {structuredData.patent_number} | タイトル:{" "}
          {structuredData.title}
        </CardDescription>
      </CardHeader>
      <CardContent>
        {structuredData.claims.map((claim, claimIndex) => (
          <div key={claimIndex} className="mb-6">
            {/* 請求項セクション */}
            <h3 className="text-lg font-semibold mb-2">
              請求項 {claim.claim_number}
            </h3>
            <p className="text-sm text-gray-600 mb-3">{claim.summary}</p>

            {/* 構成表テーブル（画像カラムなし） */}
            <Table className="mb-4">
              <TableHeader>
                <TableRow>
                  <TableHead className="w-20">項番</TableHead>
                  <TableHead>構成要素の説明</TableHead>
                  <TableHead className="w-32">参照符号</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {claim.claim_items.map((item, itemIndex) => (
                  <TableRow key={itemIndex}>
                    <TableCell className="font-medium">
                      {item.item_number}
                    </TableCell>
                    <TableCell>{item.description}</TableCell>
                    <TableCell>
                      {item.reference_numbers.length > 0 ? (
                        <div className="flex gap-1 flex-wrap">
                          {item.reference_numbers.map((ref, refIndex) => (
                            <Badge key={refIndex} variant="outline">
                              {ref}
                            </Badge>
                          ))}
                        </div>
                      ) : (
                        <span className="text-gray-400">-</span>
                      )}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>

            {/* 独立した画像カード（請求項ごと） */}
            <ClaimImagesCard
              claimNumber={claim.claim_number}
              patentNumber={structuredData.patent_number}
              allImages={[
                ...(claim.images || []), // 請求項レベルの画像
                ...claim.claim_items.flatMap(item => item.images || []), // 構成要素レベルの画像
              ]}
            />
          </div>
        ))}
      </CardContent>
      <CardFooter>{/* エクスポートボタンは後で追加 */}</CardFooter>
    </Card>
  );
};
```

---

## 4. エクスポート機能の設計

### 4.1 エクスポートボタンコンポーネント

#### 4.1.1 ExportButtonGroup コンポーネント

**場所**: `frontend/src/components/pages/talk-room/parts/patent-structure-table/ExportButtonGroup.tsx`

```typescript
interface ExportButtonGroupProps {
  structuredData: PatentClaimExtractResult;
}

export const ExportButtonGroup: React.FC<ExportButtonGroupProps> = ({
  structuredData,
}) => {
  const [isExporting, setIsExporting] = React.useState<string | null>(null);

  const handleExportCSV = async () => {
    setIsExporting("csv");
    try {
      await exportToCSV(structuredData);
      toast.success("CSVエクスポートが完了しました");
    } catch (error) {
      toast.error("CSVエクスポートに失敗しました");
      console.error(error);
    } finally {
      setIsExporting(null);
    }
  };

  const handleExportExcel = async () => {
    setIsExporting("excel");
    try {
      await exportToExcel(structuredData);
      toast.success("Excelエクスポートが完了しました");
    } catch (error) {
      toast.error("Excelエクスポートに失敗しました");
      console.error(error);
    } finally {
      setIsExporting(null);
    }
  };

  const handleExportPDF = async () => {
    setIsExporting("pdf");
    try {
      await exportToPDF(structuredData);
      toast.success("PDFエクスポートが完了しました");
    } catch (error) {
      toast.error("PDFエクスポートに失敗しました");
      console.error(error);
    } finally {
      setIsExporting(null);
    }
  };

  return (
    <div className="flex gap-2">
      <Button
        onClick={handleExportCSV}
        variant="outline"
        disabled={isExporting !== null}
      >
        {isExporting === "csv" ? (
          <Loader2 className="w-4 h-4 mr-2 animate-spin" />
        ) : (
          <Download className="w-4 h-4 mr-2" />
        )}
        CSVエクスポート
      </Button>

      <Button
        onClick={handleExportExcel}
        variant="outline"
        disabled={isExporting !== null}
      >
        {isExporting === "excel" ? (
          <Loader2 className="w-4 h-4 mr-2 animate-spin" />
        ) : (
          <Download className="w-4 h-4 mr-2" />
        )}
        Excelエクスポート
      </Button>

      <Button
        onClick={handleExportPDF}
        variant="outline"
        disabled={isExporting !== null}
      >
        {isExporting === "pdf" ? (
          <Loader2 className="w-4 h-4 mr-2 animate-spin" />
        ) : (
          <Download className="w-4 h-4 mr-2" />
        )}
        PDFエクスポート
      </Button>
    </div>
  );
};
```

### 4.2 CSV エクスポート

#### 4.2.1 実装

**場所**: `frontend/src/utils/export/csv.ts`

```typescript
import { PatentClaimExtractResult } from "@/types/entity/PatentStructureTableTask";

export const exportToCSV = (data: PatentClaimExtractResult): void => {
  // ヘッダー行
  const headers = [
    "特許番号",
    "特許コード",
    "特許名",
    "請求項番号",
    "請求項タイプ",
    "項番",
    "構成要素の説明",
    "参照符号",
    "請求項概要",
  ];

  // データ行
  const rows: string[][] = [];
  data.claims.forEach((claim) => {
    claim.claim_items.forEach((item) => {
      rows.push([
        data.patent_number,
        data.patent_code || "",
        data.title,
        claim.claim_number,
        claim.claim_type || "",
        item.item_number,
        item.description,
        item.reference_numbers.join(", "),
        claim.summary,
      ]);
    });
  });

  // CSV文字列生成
  const csvContent = [
    headers.join(","),
    ...rows.map((row) =>
      row.map((cell) => `"${cell.replace(/"/g, '""')}"`).join(",")
    ),
  ].join("\n");

  // UTF-8 with BOM（Excelで文字化けしないように）
  const bom = "\uFEFF";
  const blob = new Blob([bom + csvContent], {
    type: "text/csv;charset=utf-8;",
  });

  // ファイル名生成
  const timestamp = new Date().toISOString().replace(/[:.]/g, "-").slice(0, -5);
  const filename = `${data.patent_number}_構成表_${timestamp}.csv`;

  // ダウンロード
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(link.href);
};
```

### 4.3 Excel エクスポート

#### 4.3.1 ライブラリ選定

**[ExcelJS](https://github.com/exceljs/exceljs)** を使用

```bash
npm install exceljs
```

#### 4.3.2 実装

**場所**: `frontend/src/utils/export/excel.ts`

```typescript
import ExcelJS from "exceljs";
import { PatentClaimExtractResult } from "@/types/entity/PatentStructureTableTask";

export const exportToExcel = async (
  data: PatentClaimExtractResult
): Promise<void> => {
  const workbook = new ExcelJS.Workbook();

  // シート1: 基本情報
  const infoSheet = workbook.addWorksheet("基本情報");
  infoSheet.columns = [
    { header: "項目", key: "label", width: 20 },
    { header: "内容", key: "value", width: 50 },
  ];
  infoSheet.addRows([
    { label: "特許番号", value: data.patent_number },
    { label: "特許コード", value: data.patent_code || "-" },
    { label: "特許名", value: data.title },
    { label: "出願人", value: data.applicant || "-" },
    { label: "発明者", value: data.inventor || "-" },
    { label: "出願日", value: data.application_date || "-" },
    { label: "公開日", value: data.publication_date || "-" },
    { label: "概要", value: data.summary },
  ]);

  // ヘッダー行のスタイリング
  infoSheet.getRow(1).font = { bold: true, color: { argb: "FFFFFFFF" } };
  infoSheet.getRow(1).fill = {
    type: "pattern",
    pattern: "solid",
    fgColor: { argb: "FF4472C4" },
  };

  // シート2: 構成表
  const claimSheet = workbook.addWorksheet("構成表");
  claimSheet.columns = [
    { header: "請求項番号", key: "claimNumber", width: 12 },
    { header: "請求項タイプ", key: "claimType", width: 15 },
    { header: "項番", key: "itemNumber", width: 10 },
    { header: "構成要素の説明", key: "description", width: 50 },
    { header: "参照符号", key: "referenceNumbers", width: 15 },
    { header: "画像参照", key: "imageRefs", width: 20 },
    { header: "請求項概要", key: "summary", width: 30 },
  ];

  data.claims.forEach((claim) => {
    claim.claim_items.forEach((item) => {
      claimSheet.addRow({
        claimNumber: claim.claim_number,
        claimType: claim.claim_type || "-",
        itemNumber: item.item_number,
        description: item.description,
        referenceNumbers: item.reference_numbers.join(", "),
        imageRefs:
          item.images?.map((img) => img.reference_tag).join(", ") || "-",
        summary: claim.summary,
      });
    });
  });

  // ヘッダー行のスタイリング
  claimSheet.getRow(1).font = { bold: true, color: { argb: "FFFFFFFF" } };
  claimSheet.getRow(1).fill = {
    type: "pattern",
    pattern: "solid",
    fgColor: { argb: "FF4472C4" },
  };

  // ボーダー追加
  claimSheet.eachRow((row, rowNumber) => {
    row.eachCell((cell) => {
      cell.border = {
        top: { style: "thin" },
        left: { style: "thin" },
        bottom: { style: "thin" },
        right: { style: "thin" },
      };
    });
  });

  // シート3: 画像一覧（オプション）
  // TODO: 画像をExcelに埋め込む実装（Base64 → Buffer変換）

  // ファイル生成・ダウンロード
  const buffer = await workbook.xlsx.writeBuffer();
  const blob = new Blob([buffer], {
    type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
  });

  const timestamp = new Date().toISOString().replace(/[:.]/g, "-").slice(0, -5);
  const filename = `${data.patent_number}_構成表_${timestamp}.xlsx`;

  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(link.href);
};
```

### 4.4 PDF エクスポート

#### 4.4.1 ライブラリ選定

**[jsPDF](https://github.com/parallax/jsPDF) + [jspdf-autotable](https://github.com/simonbengtsson/jsPDF-AutoTable)** を使用

```bash
npm install jspdf jspdf-autotable
```

#### 4.4.2 実装

**場所**: `frontend/src/utils/export/pdf.ts`

```typescript
import jsPDF from "jspdf";
import autoTable from "jspdf-autotable";
import { PatentClaimExtractResult } from "@/types/entity/PatentStructureTableTask";

// 日本語フォント対応のため、フォントを追加（要検討）
// import "@/assets/fonts/NotoSansJP-Regular-normal.js";

export const exportToPDF = (data: PatentClaimExtractResult): void => {
  const doc = new jsPDF({
    orientation: "portrait",
    unit: "mm",
    format: "a4",
  });

  // TODO: 日本語フォント設定
  // doc.setFont("NotoSansJP-Regular", "normal");

  let yPosition = 20;

  // ページ1: 表紙
  doc.setFontSize(20);
  doc.text("特許の構成表", 105, yPosition, { align: "center" });
  yPosition += 15;

  doc.setFontSize(14);
  doc.text(`特許番号: ${data.patent_number}`, 105, yPosition, {
    align: "center",
  });
  yPosition += 10;

  doc.setFontSize(12);
  doc.text(`特許名: ${data.title}`, 105, yPosition, { align: "center" });
  yPosition += 10;

  const now = new Date().toLocaleString("ja-JP");
  doc.setFontSize(10);
  doc.text(`作成日時: ${now}`, 105, yPosition, { align: "center" });

  // ページ2: 基本情報
  doc.addPage();
  yPosition = 20;

  doc.setFontSize(16);
  doc.text("基本情報", 20, yPosition);
  yPosition += 10;

  autoTable(doc, {
    startY: yPosition,
    head: [["項目", "内容"]],
    body: [
      ["特許番号", data.patent_number],
      ["特許コード", data.patent_code || "-"],
      ["特許名", data.title],
      ["出願人", data.applicant || "-"],
      ["発明者", data.inventor || "-"],
      ["出願日", data.application_date || "-"],
      ["公開日", data.publication_date || "-"],
      ["概要", data.summary],
    ],
    theme: "grid",
    headStyles: { fillColor: [68, 114, 196] },
  });

  // ページ3以降: 構成表
  doc.addPage();
  yPosition = 20;

  doc.setFontSize(16);
  doc.text("構成表", 20, yPosition);
  yPosition += 10;

  data.claims.forEach((claim) => {
    // 請求項ごとにセクション分け
    doc.setFontSize(14);
    doc.text(`請求項 ${claim.claim_number}`, 20, yPosition);
    yPosition += 5;

    doc.setFontSize(10);
    doc.text(`概要: ${claim.summary}`, 20, yPosition);
    yPosition += 10;

    // 構成表テーブル
    const tableData = claim.claim_items.map((item) => [
      item.item_number,
      item.description,
      item.reference_numbers.join(", "),
      item.images?.map((img) => img.reference_tag).join(", ") || "-",
    ]);

    autoTable(doc, {
      startY: yPosition,
      head: [["項番", "構成要素の説明", "参照符号", "画像参照"]],
      body: tableData,
      theme: "grid",
      headStyles: { fillColor: [68, 114, 196] },
      margin: { left: 20 },
    });

    yPosition = (doc as any).lastAutoTable.finalY + 15;

    // ページが足りない場合は新しいページを追加
    if (yPosition > 270) {
      doc.addPage();
      yPosition = 20;
    }
  });

  // TODO: 画像を埋め込む実装（Base64 → 画像変換）

  // ファイル生成・ダウンロード
  const timestamp = new Date().toISOString().replace(/[:.]/g, "-").slice(0, -5);
  const filename = `${data.patent_number}_構成表_${timestamp}.pdf`;

  doc.save(filename);
};
```

---

## 5. テスト設計

### 5.1 コンポーネントテスト

#### 5.1.1 ClaimImagesCard テスト

**場所**: `frontend/src/components/pages/talk-room/parts/patent-structure-table/ClaimImagesCard.test.tsx`

```typescript
import { render, screen, fireEvent } from "@testing-library/react";
import { ClaimImagesCard } from "./ClaimImagesCard";
import { ClaimImageSchema } from "@/types/entity/PatentStructureTableTask";

describe("ClaimImagesCard", () => {
  const mockImages: ClaimImageSchema[] = [
    {
      image_data: "base64string1",
      image_format: "png",
      page_number: 1,
      position_x: 100,
      position_y: 200,
      width: 300,
      height: 400,
      reference_tag: "【化1】",
    },
    {
      image_data: "base64string2",
      image_format: "jpeg",
      page_number: 2,
      position_x: 150,
      position_y: 250,
      width: 350,
      height: 450,
      reference_tag: "【化2】",
    },
  ];

  test("画像が0件の場合、何も表示されない", () => {
    const { container } = render(
      <ClaimImagesCard
        allImages={[]}
        patentNumber="JP2021-123456"
        claimNumber="1"
      />
    );
    expect(container.firstChild).toBeNull();
  });

  test("画像カードのタイトルが正しく表示される", () => {
    render(
      <ClaimImagesCard
        allImages={mockImages}
        patentNumber="JP2021-123456"
        claimNumber="1"
      />
    );
    expect(screen.getByText("請求項 1 の関連画像 (2枚)")).toBeInTheDocument();
  });

  test("画像サムネイルがグリッド形式で表示される", () => {
    render(
      <ClaimImagesCard
        allImages={mockImages}
        patentNumber="JP2021-123456"
        claimNumber="1"
      />
    );
    const thumbnails = screen.getAllByRole("button");
    expect(thumbnails).toHaveLength(2);
  });

  test("サムネイルクリックでモーダルが開く", () => {
    render(
      <ClaimImagesCard
        allImages={mockImages}
        patentNumber="JP2021-123456"
        claimNumber="1"
      />
    );
    const firstThumbnail = screen.getAllByRole("button")[0];
    fireEvent.click(firstThumbnail);
    // モーダルが開くことを確認（モーダル内の要素が表示される）
    expect(screen.getByText(/【化1】/)).toBeInTheDocument();
  });
});
```

#### 5.1.2 ExportButtonGroup テスト

**場所**: `frontend/src/components/pages/talk-room/parts/patent-structure-table/ExportButtonGroup.test.tsx`

```typescript
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { ExportButtonGroup } from "./ExportButtonGroup";
import { exportToCSV } from "@/utils/export/csv";
import { exportToExcel } from "@/utils/export/excel";
import { exportToPDF } from "@/utils/export/pdf";

jest.mock("@/utils/export/csv");
jest.mock("@/utils/export/excel");
jest.mock("@/utils/export/pdf");

describe("ExportButtonGroup", () => {
  const mockData = {
    patent_number: "JP2021-123456",
    patent_code: "JP2021123456A",
    title: "半導体装置",
    claims: [],
    summary: "テスト概要",
  };

  test("3つのエクスポートボタンが表示される", () => {
    render(<ExportButtonGroup structuredData={mockData} />);
    expect(screen.getByText("CSVエクスポート")).toBeInTheDocument();
    expect(screen.getByText("Excelエクスポート")).toBeInTheDocument();
    expect(screen.getByText("PDFエクスポート")).toBeInTheDocument();
  });

  test("CSVエクスポートボタンクリックでexportToCSVが呼ばれる", async () => {
    (exportToCSV as jest.Mock).mockResolvedValue(undefined);

    render(<ExportButtonGroup structuredData={mockData} />);
    const csvButton = screen.getByText("CSVエクスポート");
    fireEvent.click(csvButton);

    await waitFor(() => {
      expect(exportToCSV).toHaveBeenCalledWith(mockData);
    });
  });

  // Excel、PDFも同様のテスト
});
```

### 5.2 エクスポート関数テスト

#### 5.2.1 CSV エクスポートテスト

**場所**: `frontend/src/utils/export/csv.test.ts`

```typescript
import { exportToCSV } from "./csv";

describe("exportToCSV", () => {
  test("正しいCSVが生成される", () => {
    const mockData = {
      patent_number: "JP2021-123456",
      patent_code: "JP2021123456A",
      title: "半導体装置",
      claims: [
        {
          claim_number: "1",
          claim_type: "独立",
          claim_items: [
            {
              item_number: "1",
              description: "基板（10）と、",
              reference_numbers: ["10"],
            },
          ],
          summary: "半導体装置に関する請求項",
        },
      ],
      summary: "全体概要",
    };

    // DOM操作のモック
    const createElementSpy = jest.spyOn(document, "createElement");
    const appendChildSpy = jest.spyOn(document.body, "appendChild");
    const removeChildSpy = jest.spyOn(document.body, "removeChild");

    exportToCSV(mockData);

    expect(createElementSpy).toHaveBeenCalledWith("a");
    expect(appendChildSpy).toHaveBeenCalled();
    expect(removeChildSpy).toHaveBeenCalled();
  });
});
```

### 5.3 E2E テスト

#### 5.3.1 画像表示フロー

**シナリオ**:

1. 特許 PDF をアップロード
2. 構成表が表示される
3. 画像サムネイルが表示される
4. サムネイルクリックで拡大表示
5. 画像ダウンロード

#### 5.3.2 エクスポートフロー

**シナリオ**:

1. 特許 PDF をアップロード
2. 構成表が表示される
3. CSV エクスポートボタンをクリック
4. CSV ファイルがダウンロードされる
5. Excel エクスポートボタンをクリック
6. Excel ファイルがダウンロードされる
7. PDF エクスポートボタンをクリック
8. PDF ファイルがダウンロードされる

---

## 6. 実装タスク一覧

### Phase 1: 画像表示機能（1 週間）

#### Day 1-3: Frontend コンポーネント実装

- [ ] `ClaimImagesCard` コンポーネント実装（請求項ごとの画像カード）
- [ ] `ImageThumbnail` コンポーネント実装
- [ ] `ImageModal` コンポーネント実装
- [ ] `ImageDownloadButton` コンポーネント実装

#### Day 4: 既存コンポーネントへの統合

- [ ] `PatentStructureTable` コンポーネントから画像カラムを削除
- [ ] 各請求項の後に `ClaimImagesCard` を配置
- [ ] グリッドレイアウト実装（レスポンシブ対応）
- [ ] 画像がない場合の条件付きレンダリング

#### Day 5: テスト実装

- [ ] コンポーネントテスト実装
- [ ] E2E テスト実装
- [ ] ブラウザ互換性テスト

### Phase 2: エクスポート機能（1 週間）

#### Day 1: CSV エクスポート実装

- [ ] `exportToCSV` 関数実装
- [ ] UTF-8 with BOM 対応
- [ ] ファイル名生成ロジック
- [ ] テスト実装

#### Day 2-3: Excel エクスポート実装

- [ ] ExcelJS 導入
- [ ] `exportToExcel` 関数実装
- [ ] 複数シート生成
- [ ] スタイリング実装
- [ ] テスト実装

#### Day 4-5: PDF エクスポート実装

- [ ] jsPDF 導入
- [ ] `exportToPDF` 関数実装
- [ ] レイアウト実装
- [ ] 画像埋め込み（オプション）
- [ ] テスト実装

#### Day 6-7: 統合テスト・QA

- [ ] E2E テスト
- [ ] ブラウザ互換性テスト
- [ ] パフォーマンステスト
- [ ] バグ修正

---

## 7. 技術的検討事項

### 7.1 日本語フォント対応（PDF）

**課題**: jsPDF はデフォルトで日本語フォントをサポートしていない

**解決策**:

1. **オプション 1**: フォントを埋め込む

   - Noto Sans JP などの日本語フォントを Base64 エンコードして埋め込む
   - ファイルサイズが増加する（数 MB）

2. **オプション 2**: 画像としてレンダリング

   - HTML を Canvas に描画し、PNG として PDF に埋め込む
   - html2canvas + jsPDF の組み合わせ

3. **オプション 3**: サーバーサイドで生成
   - System Server で PDF 生成（puppeteer 等）
   - フロントエンドの負荷を軽減

**推奨**: オプション 2（html2canvas + jsPDF）

### 7.2 画像サイズ最適化

**課題**: Base64 エンコード画像がレスポンスサイズを増大させる

**解決策**:

1. **サムネイル用の画像を別途生成** (MCP Server 側で実装)

   - 小サイズのサムネイル画像を生成（100x100px）
   - オリジナル画像は拡大表示時のみダウンロード

2. **遅延読み込み**
   - サムネイルのみ最初に読み込み
   - 拡大表示時にオリジナル画像を読み込む

**推奨**: Ver.2 では現状のまま、Ver.3 で最適化を検討

### 7.3 エクスポート処理の非同期化

**課題**: 大量のデータや画像がある場合、エクスポート処理に時間がかかる

**解決策**:

1. **Web Worker 活用**

   - エクスポート処理を Web Worker で実行
   - UI がブロックされない

2. **プログレスバー表示**
   - 処理中の進捗を表示

**推奨**: Ver.2 では同期処理のまま、Ver.3 で非同期化を検討

---

## 8. まとめ

Ver.2 では、以下の 2 つの主要機能を追加します：

1. **画像表示機能の完成**: MCP Server で抽出済みの画像を Frontend で表示

   - **独立した画像カード**: 各請求項の構成表テーブルの後に、独立した画像カードを配置
   - **グリッド形式レイアウト**: モバイル2列、タブレット3列、デスクトップ4列のレスポンシブグリッド
   - **コンポーネント**: `ClaimImagesCard`、`ImageThumbnail`、`ImageModal`、`ImageDownloadButton`
   - **機能**: サムネイル表示、拡大表示、ダウンロード機能

2. **エクスポート機能の追加**: CSV/Excel/PDF 形式でのエクスポート
   - `ExportButtonGroup` コンポーネント
   - CSV、Excel（ExcelJS）、PDF（jsPDF）エクスポート実装

**設計のポイント**:

- 構成表テーブルから画像カラムを削除し、視認性を向上
- 請求項ごとに画像を独立したカードとして配置し、画像の視認性を最大化
- 構成要素の区別なく、請求項に関連する全画像を一覧表示
- 画像がない請求項では画像カードを表示しない（シンプル）

開発規模は小規模（1-2 週間）で、既存実装（Backend）を活用しながら、Frontend のみを実装します。

Ver.3 以降では、プログレス表示、編集機能、複数 PDF 一括処理等の追加機能を検討します。

---

## 参考資料

- Ver.1 要件定義書: `docs/requirements/patent/patent-structure-table.md`
- Ver.1 設計書: `docs/spec-driven-dev/patent/patent-structure-table.md`
- Ver.2 要件定義書: `docs/requirements/patent/patent-structure-table.ver.2.md`
- MCP Server の patent_claim_extract 機能: `mcp-server/app/routers/patent.py`
- ExcelJS ドキュメント: https://github.com/exceljs/exceljs
- jsPDF ドキュメント: https://github.com/parallax/jsPDF
- jspdf-autotable ドキュメント: https://github.com/simonbengtsson/jsPDF-AutoTable
