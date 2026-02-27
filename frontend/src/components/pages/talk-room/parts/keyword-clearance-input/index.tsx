/**
 * キーワード特許クリアランス入力コンポーネント
 * キーワード情報と対象特許番号リストのCSVファイルをアップロード
 */
import { Button } from "@/components/shared/ui-elements/button";
import { Label } from "@/components/shared/ui-elements/label";
import {
  UploadIcon,
  Cross2Icon,
  FileTextIcon,
  PlusIcon,
  TrashIcon,
  Pencil1Icon,
} from "@radix-ui/react-icons";
import { useState, useRef, ChangeEvent } from "react";
import { readCSVFile, validatePatentNumbers } from "@/utils/csvParser";
import TextareaAutosize from "react-textarea-autosize";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/shared/ui-elements/select";
import { Input } from "@/components/shared/ui-elements/input";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/shared/ui-elements/dialog";

// eslint-disable-next-line react-refresh/only-export-components
export enum ClearanceCategory {
  MOLECULAR_STRUCTURE = "MOLECULAR_STRUCTURE", // 分子構造
  COMPOSITION = "COMPOSITION", // 組成
  MORPHOLOGICAL_STRUCTURE = "MORPHOLOGICAL_STRUCTURE", // 形態・外観構造
  PROPERTY = "PROPERTY", // 物性・特性
  PROCESS = "PROCESS", // 製法
  OTHER = "OTHER", // その他
}

export const CATEGORY_LABELS: Record<ClearanceCategory, string> = {
  [ClearanceCategory.MOLECULAR_STRUCTURE]: "分子構造",
  [ClearanceCategory.COMPOSITION]: "組成",
  [ClearanceCategory.MORPHOLOGICAL_STRUCTURE]: "形態・外観構造",
  [ClearanceCategory.PROPERTY]: "物性・特性",
  [ClearanceCategory.PROCESS]: "製法",
  [ClearanceCategory.OTHER]: "その他",
};

export interface KeywordData {
  title: string; // 記載名
  category: ClearanceCategory; // カテゴリー
  keyword: {
    base: string; // ベースキーワード
    topConcept: string[]; // 上位概念
    bottomConcept: string[]; // 下位概念
    synonym: string[]; // 同義語
  };
  importance: number; // 重要度（0.0-1.0）
}

interface KeywordClearanceInputProps {
  onSubmit: (
    inventionClaims: string,
    keywords: Array<{
      title: string;
      category: string;
      keyword: {
        base: string;
        top_concept: string[];
        bottom_concept: string[];
        synonym: string[];
      };
      importance: number;
    }>,
    targetPatentNumbers: string[],
    csvFileName: string,
    useTargetPatents: boolean
  ) => void;
  disabled?: boolean;
}

/**
 * キーワード編集ダイアログコンポーネント
 */
const KeywordEditDialog = ({
  keyword,
  onSave,
  disabled,
}: {
  keyword: KeywordData;
  onSave: (keyword: KeywordData) => void;
  disabled?: boolean;
}) => {
  const [editingKeyword, setEditingKeyword] = useState<KeywordData>(keyword);
  const [isOpen, setIsOpen] = useState(false);

  const handleOpenChange = (open: boolean) => {
    setIsOpen(open);
    if (open) {
      setEditingKeyword({ ...keyword });
    }
  };

  const handleSave = () => {
    onSave(editingKeyword);
    setIsOpen(false);
  };

  const handleCancel = () => {
    setEditingKeyword({ ...keyword });
    setIsOpen(false);
  };

  const handleKeywordChange = (
    field: keyof KeywordData,
    value: string | ClearanceCategory | number
  ) => {
    setEditingKeyword({ ...editingKeyword, [field]: value });
  };

  const handleKeywordDataChange = (
    field: keyof KeywordData["keyword"],
    value: string | string[]
  ) => {
    setEditingKeyword({
      ...editingKeyword,
      keyword: { ...editingKeyword.keyword, [field]: value },
    });
  };

  const handleArrayFieldChange = (
    field: "topConcept" | "bottomConcept" | "synonym",
    arrayIndex: number,
    value: string
  ) => {
    const array = [...editingKeyword.keyword[field]];
    array[arrayIndex] = value;
    setEditingKeyword({
      ...editingKeyword,
      keyword: { ...editingKeyword.keyword, [field]: array },
    });
  };

  const handleAddArrayItem = (
    field: "topConcept" | "bottomConcept" | "synonym"
  ) => {
    setEditingKeyword({
      ...editingKeyword,
      keyword: {
        ...editingKeyword.keyword,
        [field]: [...editingKeyword.keyword[field], ""],
      },
    });
  };

  const handleRemoveArrayItem = (
    field: "topConcept" | "bottomConcept" | "synonym",
    arrayIndex: number
  ) => {
    setEditingKeyword({
      ...editingKeyword,
      keyword: {
        ...editingKeyword.keyword,
        [field]: editingKeyword.keyword[field].filter(
          (_, i) => i !== arrayIndex
        ),
      },
    });
  };

  return (
    <Dialog open={isOpen} onOpenChange={handleOpenChange}>
      <DialogTrigger asChild>
        <Button
          type="button"
          variant="ghost"
          size="icon"
          disabled={disabled}
          className="h-7 w-7"
        >
          <Pencil1Icon className="h-3 w-3" />
        </Button>
      </DialogTrigger>
      <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>キーワード編集</DialogTitle>
        </DialogHeader>
        <div className="space-y-4 mt-4">
          <div className="space-y-2">
            <Label className="text-sm font-medium">
              記載名 <span className="text-red-500">*</span>
            </Label>
            <Input
              placeholder="製品特長キーワードを区分・区別できる名称"
              value={editingKeyword.title}
              onChange={(e) => handleKeywordChange("title", e.target.value)}
              disabled={disabled}
            />
          </div>

          <div className="space-y-2">
            <Label className="text-sm font-medium">
              特徴 <span className="text-red-500">*</span>
            </Label>
            <Select
              value={editingKeyword.category}
              onValueChange={(value) =>
                handleKeywordChange("category", value as ClearanceCategory)
              }
              disabled={disabled}
            >
              <SelectTrigger>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {Object.entries(CATEGORY_LABELS).map(([value, label]) => (
                  <SelectItem key={value} value={value}>
                    {label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <div className="space-y-2">
            <Label className="text-sm font-medium">
              ベースキーワード <span className="text-red-500">*</span>
            </Label>
            <Input
              placeholder="製品特長を表すキーワード"
              value={editingKeyword.keyword.base}
              onChange={(e) => handleKeywordDataChange("base", e.target.value)}
              disabled={disabled}
            />
          </div>

          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <Label className="text-sm font-medium">上位概念</Label>
              <Button
                type="button"
                variant="ghost"
                size="sm"
                onClick={() => handleAddArrayItem("topConcept")}
                disabled={disabled}
                className="h-6 text-xs"
              >
                <PlusIcon className="h-3 w-3 mr-1" />
                追加
              </Button>
            </div>
            {editingKeyword.keyword.topConcept.map((item, arrayIndex) => (
              <div key={arrayIndex} className="flex items-center gap-2">
                <Input
                  placeholder="上位概念キーワード"
                  value={item}
                  onChange={(e) =>
                    handleArrayFieldChange(
                      "topConcept",
                      arrayIndex,
                      e.target.value
                    )
                  }
                  disabled={disabled}
                />
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  onClick={() =>
                    handleRemoveArrayItem("topConcept", arrayIndex)
                  }
                  disabled={disabled}
                  className="h-8 w-8"
                >
                  <Cross2Icon className="h-3 w-3" />
                </Button>
              </div>
            ))}
          </div>

          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <Label className="text-sm font-medium">下位概念</Label>
              <Button
                type="button"
                variant="ghost"
                size="sm"
                onClick={() => handleAddArrayItem("bottomConcept")}
                disabled={disabled}
                className="h-6 text-xs"
              >
                <PlusIcon className="h-3 w-3 mr-1" />
                追加
              </Button>
            </div>
            {editingKeyword.keyword.bottomConcept.map((item, arrayIndex) => (
              <div key={arrayIndex} className="flex items-center gap-2">
                <Input
                  placeholder="下位概念キーワード"
                  value={item}
                  onChange={(e) =>
                    handleArrayFieldChange(
                      "bottomConcept",
                      arrayIndex,
                      e.target.value
                    )
                  }
                  disabled={disabled}
                />
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  onClick={() =>
                    handleRemoveArrayItem("bottomConcept", arrayIndex)
                  }
                  disabled={disabled}
                  className="h-8 w-8"
                >
                  <Cross2Icon className="h-3 w-3" />
                </Button>
              </div>
            ))}
          </div>

          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <Label className="text-sm font-medium">同義語</Label>
              <Button
                type="button"
                variant="ghost"
                size="sm"
                onClick={() => handleAddArrayItem("synonym")}
                disabled={disabled}
                className="h-6 text-xs"
              >
                <PlusIcon className="h-3 w-3 mr-1" />
                追加
              </Button>
            </div>
            {editingKeyword.keyword.synonym.map((item, arrayIndex) => (
              <div key={arrayIndex} className="flex items-center gap-2">
                <Input
                  placeholder="同義語キーワード"
                  value={item}
                  onChange={(e) =>
                    handleArrayFieldChange(
                      "synonym",
                      arrayIndex,
                      e.target.value
                    )
                  }
                  disabled={disabled}
                />
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  onClick={() => handleRemoveArrayItem("synonym", arrayIndex)}
                  disabled={disabled}
                  className="h-8 w-8"
                >
                  <Cross2Icon className="h-3 w-3" />
                </Button>
              </div>
            ))}
          </div>

          <div className="space-y-2">
            <Label className="text-sm font-medium">
              重要度 <span className="text-red-500">*</span>
            </Label>
            <Input
              type="number"
              min="0"
              max="1"
              step="0.1"
              placeholder="0.0-1.0"
              value={editingKeyword.importance}
              onChange={(e) =>
                handleKeywordChange(
                  "importance",
                  parseFloat(e.target.value) || 0
                )
              }
              disabled={disabled}
            />
            <p className="text-xs text-gray-500">
              キーワードが請求項要件に含まれている場合に、結果の出力順に寄与する値（0.0-1.0）
            </p>
          </div>

          <div className="flex justify-end gap-2 pt-4">
            <Button
              type="button"
              variant="outline"
              onClick={handleCancel}
              disabled={disabled}
            >
              キャンセル
            </Button>
            <Button type="button" onClick={handleSave} disabled={disabled}>
              保存
            </Button>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
};

const DEFAULT_TEMPLATE = `[分子構造]
・芳香族ジアミン（p-フェニレンジアミン）を主骨格とする
・ビフェニル型テトラカルボン酸二無水物（BPDA）を使用したポリイミド前駆体構造
・側鎖にカルボキシ基を導入して現像性を付与

[組成]
・固形分 35 wt%
・NMP/GBL混合溶媒（NMP:GBL=7:3）
・光酸発生剤（トリフェニルスルホニウムヘキサフルオロホスフェート） 2 wt%

[形態・外観構造]
・スピンコート後に5 µm厚の均一膜を形成
・露光後に負性パターンを形成可能
・現像性良好（TMAH 2.38%対応）

[物性・特性]
・感光性ポリイミド硬化膜のガラス転移温度（Tg）：280 ℃
・感光性ポリイミド硬化膜の線膨張係数（CTE）：25 ppm/K
・半導体パッケージ用絶縁層の誘電率（1 MHz）：3.0

[製法]
・180 ℃でプレベーク 90 秒
・355 ℃で最終イミド化 60 分
・i-line (365 nm) 露光に対応
・スピンコート（3000 rpm 30 秒）

[その他]
・Cu配線への密着性良好（密着強度 1.2 kgf/cm）
・HALT評価クリア`;

export const KeywordClearanceInput = ({
  onSubmit,
  disabled = false,
}: KeywordClearanceInputProps) => {
  const [inventionClaims, setInventionClaims] = useState(DEFAULT_TEMPLATE);
  const [useTargetPatents, setUseTargetPatents] = useState(false); // CSVアップロードON/OFF
  const [keywords, setKeywords] = useState<KeywordData[]>([
    {
      title: "",
      category: ClearanceCategory.MOLECULAR_STRUCTURE,
      keyword: {
        base: "",
        topConcept: [],
        bottomConcept: [],
        synonym: [],
      },
      importance: 0.5,
    },
  ]);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [patentNumbers, setPatentNumbers] = useState<string[]>([]);
  const [invalidNumbers, setInvalidNumbers] = useState<string[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFileChange = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];

    if (!file) {
      return;
    }

    // ファイルタイプチェック
    if (!file.name.endsWith(".csv")) {
      setError("CSVファイルのみアップロード可能です");
      return;
    }

    // ファイルサイズチェック（最大1MB）
    const maxSizeBytes = 1 * 1024 * 1024;
    if (file.size > maxSizeBytes) {
      setError("ファイルサイズは1MB以下にしてください");
      return;
    }

    setError(null);
    setIsLoading(true);

    try {
      // CSV ファイルを読み込み
      const extractedNumbers = await readCSVFile(file);

      // 特許番号をバリデーション
      const { valid, invalid } = validatePatentNumbers(extractedNumbers);

      if (valid.length === 0) {
        setError("有効な特許番号が見つかりませんでした");
        setIsLoading(false);
        return;
      }

      setSelectedFile(file);
      setPatentNumbers(valid);
      setInvalidNumbers(invalid);

      // 無効な特許番号がある場合は警告表示
      if (invalid.length > 0) {
        setError(
          `⚠️ 不正な形式の特許番号が${invalid.length}件スキップされました（有効: ${valid.length}件）`
        );
      }

      setIsLoading(false);
    } catch (err) {
      console.error("CSV処理エラー:", err);
      setError(
        err instanceof Error
          ? err.message
          : "CSVファイルの処理中にエラーが発生しました"
      );
      setIsLoading(false);
    }
  };

  const handleClear = () => {
    setSelectedFile(null);
    setPatentNumbers([]);
    setInvalidNumbers([]);
    setError(null);
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  };

  const handleButtonClick = () => {
    if (fileInputRef.current) {
      fileInputRef.current.click();
    }
  };

  const handleAddKeyword = () => {
    setKeywords([
      ...keywords,
      {
        title: "",
        category: ClearanceCategory.MOLECULAR_STRUCTURE,
        keyword: {
          base: "",
          topConcept: [],
          bottomConcept: [],
          synonym: [],
        },
        importance: 0.5,
      },
    ]);
  };

  const handleRemoveKeyword = (index: number) => {
    setKeywords(keywords.filter((_, i) => i !== index));
  };

  const handleUpdateKeyword = (index: number, updatedKeyword: KeywordData) => {
    const updated = [...keywords];
    updated[index] = updatedKeyword;
    setKeywords(updated);
  };

  const handleSubmit = () => {
    // バリデーション
    if (!inventionClaims.trim()) {
      setError("発明製品の説明を入力してください");
      return;
    }

    const validKeywords = keywords.filter(
      (kw) => kw.title.trim() && kw.keyword.base.trim()
    );

    if (validKeywords.length === 0) {
      setError(
        "少なくとも1つのキーワード（記載名とベースキーワード）を入力してください"
      );
      return;
    }

    // CSVアップロードがONの場合のみ、特許番号リストをチェック
    if (useTargetPatents && patentNumbers.length === 0) {
      setError("対象特許番号リストのCSVファイルをアップロードしてください");
      return;
    }

    setError(null);

    // キーワードデータを変換（API形式に合わせる）
    const formattedKeywords = validKeywords.map((kw) => ({
      title: kw.title,
      category: kw.category,
      keyword: {
        base: kw.keyword.base,
        top_concept: kw.keyword.topConcept.filter((s) => s.trim()),
        bottom_concept: kw.keyword.bottomConcept.filter((s) => s.trim()),
        synonym: kw.keyword.synonym.filter((s) => s.trim()),
      },
      importance: kw.importance,
    }));

    onSubmit(
      inventionClaims,
      formattedKeywords,
      patentNumbers,
      selectedFile?.name || "",
      useTargetPatents
    );
  };

  const formatFileSize = (bytes: number): string => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  const formatArrayDisplay = (arr: string[]): string => {
    if (arr.length === 0) return "-";
    if (arr.length <= 2) return arr.join(", ");
    return `${arr.slice(0, 2).join(", ")} ... (+${arr.length - 2})`;
  };

  return (
    <div className="w-full space-y-6 p-4 bg-white rounded-lg border border-gray-200">
      <div className="space-y-2">
        <Label htmlFor="invention-claims" className="text-sm font-medium">
          📝 発明製品の説明 <span className="text-red-500">*</span>
        </Label>
        <TextareaAutosize
          id="invention-claims"
          placeholder="発明製品の構成要素や請求項を詳しく編集してください..."
          value={inventionClaims}
          onChange={(e) => setInventionClaims(e.target.value)}
          disabled={disabled}
          minRows={5}
          maxRows={20}
          className="flex w-full max-h-[200px] rounded-md border border-input bg-background px-3 py-2 text-base ring-offset-background placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50 resize-none overflow-y-auto"
        />
        <p className="text-xs text-gray-500">
          💡 発明製品の構成要素、請求項、技術的特徴を詳しく記載してください
        </p>
      </div>

      <div className="space-y-3">
        <div className="flex items-center gap-2">
          <input
            type="checkbox"
            id="use-target-patents"
            checked={useTargetPatents}
            onChange={(e) => {
              setUseTargetPatents(e.target.checked);
              // チェックボックスOFFの場合、CSVファイルをクリア
              if (!e.target.checked) {
                handleClear();
              }
            }}
            disabled={disabled}
            className="h-4 w-4 rounded border-gray-300"
          />
          <Label
            htmlFor="use-target-patents"
            className="text-sm font-medium cursor-pointer"
          >
            特許番号リストを指定する（CSVアップロード）
          </Label>
        </div>
        <p className="text-xs text-gray-500 pl-6">
          💡 チェックOFF: Azure AI
          Searchから類似特許を上位1,000件抽出してクリアランスを実行
        </p>
      </div>

      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <Label className="text-sm font-medium">
            🔑 キーワード情報 <span className="text-red-500">*</span>
          </Label>
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={handleAddKeyword}
            disabled={disabled}
            className="flex items-center gap-1"
          >
            <PlusIcon className="h-3 w-3" />
            <span className="text-xs">キーワードを追加</span>
          </Button>
        </div>

        {/* テーブルUI */}
        <div className="border rounded-lg overflow-hidden">
          <div className="overflow-x-auto overflow-y-auto max-h-[150px]">
            <table className="w-full text-sm">
              <thead className="bg-gray-50 border-b">
                <tr>
                  <th className="px-3 py-2 text-left font-medium text-gray-700 min-w-[120px]">
                    記載名
                  </th>
                  <th className="px-3 py-2 text-left font-medium text-gray-700 min-w-[100px]">
                    特徴
                  </th>
                  <th className="px-3 py-2 text-left font-medium text-gray-700 min-w-[120px]">
                    ベースキーワード
                  </th>
                  <th className="px-3 py-2 text-left font-medium text-gray-700 min-w-[100px]">
                    上位概念
                  </th>
                  <th className="px-3 py-2 text-left font-medium text-gray-700 min-w-[100px]">
                    下位概念
                  </th>
                  <th className="px-3 py-2 text-left font-medium text-gray-700 min-w-[100px]">
                    同義語
                  </th>
                  <th className="px-3 py-2 text-left font-medium text-gray-700 min-w-[80px]">
                    重要度
                  </th>
                  <th className="px-3 py-2 text-left font-medium text-gray-700 min-w-[100px]">
                    操作
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y">
                {keywords.map((keyword, index) => (
                  <tr key={index} className="hover:bg-gray-50">
                    <td className="px-3 py-2">
                      {keyword.title || (
                        <span className="text-gray-400">未入力</span>
                      )}
                    </td>
                    <td className="px-3 py-2">
                      {CATEGORY_LABELS[keyword.category]}
                    </td>
                    <td className="px-3 py-2">
                      {keyword.keyword.base || (
                        <span className="text-gray-400">未入力</span>
                      )}
                    </td>
                    <td className="px-3 py-2 text-xs text-gray-600">
                      {formatArrayDisplay(keyword.keyword.topConcept)}
                    </td>
                    <td className="px-3 py-2 text-xs text-gray-600">
                      {formatArrayDisplay(keyword.keyword.bottomConcept)}
                    </td>
                    <td className="px-3 py-2 text-xs text-gray-600">
                      {formatArrayDisplay(keyword.keyword.synonym)}
                    </td>
                    <td className="px-3 py-2">
                      <span className="font-medium">{keyword.importance}</span>
                    </td>
                    <td className="px-3 py-2">
                      <div className="flex items-center gap-1">
                        <KeywordEditDialog
                          keyword={keyword}
                          onSave={(updatedKeyword) =>
                            handleUpdateKeyword(index, updatedKeyword)
                          }
                          disabled={disabled}
                        />
                        {keywords.length > 1 && (
                          <Button
                            type="button"
                            variant="ghost"
                            size="icon"
                            onClick={() => handleRemoveKeyword(index)}
                            disabled={disabled}
                            className="h-7 w-7 text-red-500 hover:text-red-700"
                          >
                            <TrashIcon className="h-3 w-3" />
                          </Button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {keywords.length === 0 && (
          <div className="text-center py-8 text-gray-500 text-sm">
            キーワードがありません。「キーワードを追加」ボタンから追加してください。
          </div>
        )}
      </div>

      {useTargetPatents && (
        <div className="space-y-2">
          <Label className="text-sm font-medium">
            📄 対象特許番号リスト（CSV） <span className="text-red-500">*</span>
          </Label>

          <input
            ref={fileInputRef}
            type="file"
            accept=".csv"
            onChange={handleFileChange}
            className="hidden"
            disabled={disabled || isLoading}
          />

          <div className="flex items-center gap-2">
            {!selectedFile ? (
              <Button
                type="button"
                variant="outline"
                onClick={handleButtonClick}
                disabled={disabled || isLoading}
                className="flex items-center gap-2 h-auto py-2 px-6"
              >
                <UploadIcon className="h-4 w-4" />
                <span className="text-xs text-[#005BAC] font-semibold">
                  {isLoading ? "読み込み中..." : "CSVファイルをアップロード"}
                </span>
              </Button>
            ) : (
              <div className="flex items-center gap-2 p-2 bg-gray-100 rounded-md flex-1">
                <FileTextIcon className="h-4 w-4 text-green-600" />
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-gray-900 truncate">
                    {selectedFile.name}
                  </p>
                  <p className="text-xs text-gray-500">
                    {formatFileSize(selectedFile.size)} • {patentNumbers.length}
                    件の特許
                  </p>
                </div>
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  onClick={handleClear}
                  disabled={disabled}
                  className="h-6 w-6"
                >
                  <Cross2Icon className="h-3 w-3" />
                </Button>
              </div>
            )}
          </div>

          {!selectedFile && (
            <div className="text-xs text-gray-500 space-y-1">
              <p>
                💡
                クリアランス対象の特許番号リストをCSV形式でアップロードしてください（最大1MB）
              </p>
              <p className="font-mono text-[10px] bg-gray-50 p-2 rounded">
                CSV形式例:&#10;特許番号&#10;JP2021-123456&#10;JP2020-987654&#10;US2019-234567
              </p>
            </div>
          )}

          {invalidNumbers.length > 0 && (
            <details className="text-xs">
              <summary className="cursor-pointer text-orange-600 hover:text-orange-700">
                ⚠️ スキップされた特許番号（{invalidNumbers.length}件）
              </summary>
              <div className="mt-2 p-2 bg-orange-50 rounded text-orange-800 max-h-32 overflow-y-auto">
                {invalidNumbers.join(", ")}
              </div>
            </details>
          )}
        </div>
      )}

      {error && (
        <div className="p-3 bg-red-50 border border-red-200 rounded-md">
          <p className="text-xs text-red-700 flex items-center gap-1">
            <span>⚠️</span>
            {error}
          </p>
        </div>
      )}

      <div className="flex justify-end">
        <Button
          onClick={handleSubmit}
          disabled={
            disabled ||
            !inventionClaims.trim() ||
            keywords.filter((kw) => kw.title.trim() && kw.keyword.base.trim())
              .length === 0 ||
            (useTargetPatents && patentNumbers.length === 0)
          }
          className="flex items-center gap-2 h-auto py-2 px-6"
        >
          <span className="text-md">
            🔑&nbsp;キーワードクリアランス分析を実行
          </span>
        </Button>
      </div>
    </div>
  );
};
