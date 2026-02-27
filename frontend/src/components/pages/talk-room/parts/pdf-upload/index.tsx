/**
 * PDFアップロードコンポーネント
 * 特許構成表作成用のPDFファイルアップロード機能を提供
 */
import { Button } from "@/components/shared/ui-elements/button";
import { UploadIcon, Cross2Icon, FileTextIcon } from "@radix-ui/react-icons";
import { useState, useRef, ChangeEvent } from "react";

interface PdfUploadProps {
  onFileSelect: (pdfContent: string, filename: string) => void;
  onFileClear?: () => void;
  disabled?: boolean;
  maxSizeMB?: number;
}

export const PdfUpload = ({
  onFileSelect,
  onFileClear,
  disabled = false,
  maxSizeMB = 10,
}: PdfUploadProps) => {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFileChange = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];

    if (!file) {
      return;
    }

    // ファイルタイプチェック
    if (file.type !== "application/pdf") {
      setError("PDFファイルのみアップロード可能です");
      return;
    }

    // ファイルサイズチェック
    const maxSizeBytes = maxSizeMB * 1024 * 1024;
    if (file.size > maxSizeBytes) {
      setError(`ファイルサイズは${maxSizeMB}MB以下にしてください`);
      return;
    }

    setError(null);
    setIsLoading(true);

    try {
      // ファイルをBase64エンコード
      const reader = new FileReader();

      reader.onload = () => {
        const base64String = reader.result as string;
        // "data:application/pdf;base64," を除去
        const base64Content = base64String.split(",")[1];

        setSelectedFile(file);
        onFileSelect(base64Content, file.name);
        setIsLoading(false);
      };

      reader.onerror = () => {
        setError("ファイルの読み込みに失敗しました");
        setIsLoading(false);
      };

      reader.readAsDataURL(file);
    } catch (err) {
      console.error("ファイル処理エラー:", err);
      setError("ファイルの処理中にエラーが発生しました");
      setIsLoading(false);
    }
  };

  const handleClear = () => {
    setSelectedFile(null);
    setError(null);
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
    if (onFileClear) {
      onFileClear();
    }
  };

  const handleButtonClick = () => {
    if (fileInputRef.current) {
      fileInputRef.current.click();
    }
  };

  const formatFileSize = (bytes: number): string => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  return (
    <div className="w-full space-y-2">
      <input
        ref={fileInputRef}
        type="file"
        accept="application/pdf"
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
            className="flex items-center gap-2"
          >
            <UploadIcon className="h-4 w-4 text-[#005BAC]" />
            <span className="text-xs text-[#005BAC] font-semibold">{isLoading ? "読み込み中..." : "PDFをアップロード"}</span>
          </Button>
        ) : (
          <div className="flex items-center gap-2 p-2 bg-gray-100 rounded-md flex-1">
            <FileTextIcon className="h-4 w-4 text-blue-600" />
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-gray-900 truncate">
                {selectedFile.name}
              </p>
              <p className="text-xs text-gray-500">
                {formatFileSize(selectedFile.size)}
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

      {error && (
        <p className="text-xs text-red-500 flex items-center gap-1">
          <span>⚠️</span>
          {error}
        </p>
      )}

      {!selectedFile && (
        <p className="text-xs text-gray-500">
          💡 特許公報のPDFファイル（最大{maxSizeMB}MB）をアップロードしてください
        </p>
      )}
    </div>
  );
};
