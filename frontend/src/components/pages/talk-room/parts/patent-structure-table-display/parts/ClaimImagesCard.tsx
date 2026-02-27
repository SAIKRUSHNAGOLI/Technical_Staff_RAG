/**
 * 請求項関連画像カードコンポーネント
 * 請求項に関連するすべての画像をカルーセル形式で表示
 */
import { useState, useEffect } from "react";
import { ChevronLeft, ChevronRight } from "lucide-react";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/shared/ui-elements/card";
import { Button } from "@/components/shared/ui-elements/button";
import { ClaimImageSchema } from "@/types/entity/PatentStructureTableTask";
import { ImageDownloadButton } from "./ImageDownloadButton";

interface ClaimImagesCardProps {
  claimNumber: string;
  patentNumber: string;
  allImages: ClaimImageSchema[]; // 請求項レベル + 構成要素レベルの全画像
}

export const ClaimImagesCard = ({
  claimNumber,
  patentNumber,
  allImages,
}: ClaimImagesCardProps) => {
  const [currentIndex, setCurrentIndex] = useState(0);

  const currentImage = allImages[currentIndex];
  const hasPrevious = currentIndex > 0;
  const hasNext = currentIndex < allImages.length - 1;

  // キーボードナビゲーション
  useEffect(() => {
    // 画像がない場合はイベントリスナーを登録しない
    if (allImages.length === 0) return;

    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "ArrowLeft" && hasPrevious) {
        setCurrentIndex((prev) => prev - 1);
      } else if (e.key === "ArrowRight" && hasNext) {
        setCurrentIndex((prev) => prev + 1);
      }
    };

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [currentIndex, hasPrevious, hasNext, allImages.length]);

  // 画像がない場合は何も表示しない
  if (allImages.length === 0 || !currentImage) {
    return null;
  }

  return (
    <Card className="mt-4">
      <CardHeader>
        <CardTitle className="text-lg flex items-center gap-2">
          <span className="text-blue-600">🖼️</span>
          請求項 {claimNumber} の関連画像 ({allImages.length}枚)
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* 画像表示エリア（カルーセル） */}
        <div className="relative flex items-center justify-center bg-gray-100 rounded-lg p-4">
          {/* 前へボタン */}
          {hasPrevious && (
            <Button
              variant="outline"
              size="icon"
              className="absolute left-2 top-1/2 -translate-y-1/2 z-10"
              onClick={() => setCurrentIndex((prev) => prev - 1)}
              aria-label="前の画像"
            >
              <ChevronLeft className="w-6 h-6" />
            </Button>
          )}

          {/* 画像 */}
          <img
            src={`data:image/${currentImage.imageFormat};base64,${currentImage.imageData}`}
            alt={currentImage.referenceTag || ""}
            className="max-w-[85%] max-h-[60vh] object-contain"
          />

          {/* 次へボタン */}
          {hasNext && (
            <Button
              variant="outline"
              size="icon"
              className="absolute right-2 top-1/2 -translate-y-1/2 z-10"
              onClick={() => setCurrentIndex((prev) => prev + 1)}
              aria-label="次の画像"
            >
              <ChevronRight className="w-6 h-6" />
            </Button>
          )}
        </div>

        {/* 画像情報 */}
        <div className="space-y-2 text-sm text-gray-600">
          <div className="flex justify-between items-center">
            <span>
              画像 {currentIndex + 1} / {allImages.length}
            </span>
            <ImageDownloadButton
              image={currentImage}
              patentNumber={patentNumber}
            />
          </div>
          <div className="grid grid-cols-2 gap-2 bg-gray-50 p-3 rounded">
            <div>
              <span className="font-medium">参照タグ:</span>{" "}
              {currentImage.referenceTag || "N/A"}
            </div>
            <div>
              <span className="font-medium">ページ:</span>{" "}
              {currentImage.pageNumber}
            </div>
          </div>
        </div>

        {/* ナビゲーションヒント */}
        {allImages.length > 1 && (
          <div className="text-xs text-gray-500 text-center">
            ← → キーで画像を切り替え
          </div>
        )}
      </CardContent>
    </Card>
  );
};
