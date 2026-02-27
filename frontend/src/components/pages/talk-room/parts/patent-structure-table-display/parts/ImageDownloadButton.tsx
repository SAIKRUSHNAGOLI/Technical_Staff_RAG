/**
 * 画像ダウンロードボタンコンポーネント
 * Base64エンコードされた画像データをファイルとしてダウンロード
 */
import { Download } from "lucide-react";
import { Button } from "@/components/shared/ui-elements/button";
import { ClaimImageSchema } from "@/types/entity/PatentStructureTableTask";

interface ImageDownloadButtonProps {
  image: ClaimImageSchema;
  patentNumber: string;
  className?: string;
}

export const ImageDownloadButton = ({
  image,
  patentNumber,
  className = "",
}: ImageDownloadButtonProps) => {
  const handleDownload = () => {
    try {
      // Base64データをBlobに変換
      const byteCharacters = atob(image.imageData);
      const byteNumbers = new Array(byteCharacters.length);
      for (let i = 0; i < byteCharacters.length; i++) {
        byteNumbers[i] = byteCharacters.charCodeAt(i);
      }
      const byteArray = new Uint8Array(byteNumbers);
      const blob = new Blob([byteArray], { type: `image/${image.imageFormat}` });

      // ダウンロードリンクを作成
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;

      // ファイル名: {patentNumber}_{referenceTag}.{format}
      // 参照タグから特殊文字を除去してファイル名に使用
      const safeReferenceTag = (image.referenceTag || "image").replace(/[【】[\]]/g, "");
      link.download = `${patentNumber}_${safeReferenceTag}.${image.imageFormat}`;

      // ダウンロード実行
      document.body.appendChild(link);
      link.click();

      // クリーンアップ
      document.body.removeChild(link);
      URL.revokeObjectURL(url);
    } catch (error) {
      console.error("画像のダウンロードに失敗しました:", error);
      alert("画像のダウンロードに失敗しました。");
    }
  };

  return (
    <Button
      variant="outline"
      size="sm"
      onClick={handleDownload}
      className={className}
      aria-label={`${image.referenceTag || "画像"}をダウンロード`}
    >
      <Download className="w-4 h-4 mr-1" />
      ダウンロード
    </Button>
  );
};
