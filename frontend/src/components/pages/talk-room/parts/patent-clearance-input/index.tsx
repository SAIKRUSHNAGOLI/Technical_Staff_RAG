/**
 * 特許クリアランス入力コンポーネント
 * 発明製品の説明と対象特許番号リストのCSVファイルをアップロード
 */
import { Button } from "@/components/shared/ui-elements/button";
import { Label } from "@/components/shared/ui-elements/label";
import { UploadIcon, Cross2Icon, FileTextIcon } from "@radix-ui/react-icons";
import { useState, useRef, ChangeEvent } from "react";
import { readCSVFile, validatePatentNumbers } from "@/utils/csvParser";
import TextareaAutosize from "react-textarea-autosize";

interface PatentClearanceInputProps {
  onSubmit: (
    inventionClaims: string,
    targetPatentNumbers: string[],
    csvFileName: string,
    useTargetPatents: boolean
  ) => void;
  disabled?: boolean;
}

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

export const PatentClearanceInput = ({
  onSubmit,
  disabled = false,
}: PatentClearanceInputProps) => {
  const [inventionClaims, setInventionClaims] = useState(DEFAULT_TEMPLATE);
  const [useTargetPatents, setUseTargetPatents] = useState(false); // CSVアップロードON/OFF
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

      // Ver.2: 20件制限を撤廃（並列Batch処理対応）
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

  const handleSubmit = () => {
    // バリデーション
    if (!inventionClaims.trim()) {
      setError("発明製品の説明を入力してください");
      return;
    }

    // CSVアップロードがONの場合のみ、特許番号リストをチェック
    if (useTargetPatents && patentNumbers.length === 0) {
      setError("対象特許番号リストのCSVファイルをアップロードしてください");
      return;
    }

    setError(null);
    onSubmit(
      inventionClaims,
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
          className="flex w-full rounded-md border border-input bg-background px-3 py-2 text-base ring-offset-background placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50 resize-none overflow-y-auto max-h-[380px]"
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
          💡 チェックOFF: Azure AI Searchから類似特許を上位1,000件抽出してクリアランスを実行
        </p>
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
            <p className="text-green-600 font-semibold">
              ※ 20件ずつのバッチに自動分割され、並列実行されます（処理時間:
              100件で約15-25分）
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
            (useTargetPatents && patentNumbers.length === 0)
          }
          className="flex items-center gap-2 h-auto py-2 px-6"
        >
          <span className="text-md">⚖️&nbsp;クリアランス分析を実行</span>
        </Button>
      </div>
    </div>
  );
};
