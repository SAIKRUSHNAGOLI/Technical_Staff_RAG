/**
 * Patent Record Detail Modal Component
 * 特許レコードの詳細情報を表示し、新しいワード検索を開始できるModal
 */

import React from "react";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/shared/ui-elements/dialog";
import { Button } from "@/components/shared/ui-elements/button";
import { Badge } from "@/components/shared/ui-elements/badge";
import { toast } from "sonner";
import { PatentSearchResult } from "@/types/entity/PatentWordSearchTask";
import { Copy } from "lucide-react";

interface PatentRecordDetailModalProps {
  isOpen: boolean;
  onClose: () => void;
  record: PatentSearchResult | null;
}

/**
 * 主要フィールド定義
 */
const MAIN_FIELDS = [
  { key: "title", label: "タイトル", important: true },
  { key: "material_text", label: "構成要素", important: true },
  { key: "example_name", label: "実施例", important: false },
  { key: "claim_text", label: "請求項", important: true },
  { key: "usage_text", label: "使用用途", important: true },
];

export const PatentRecordDetailModal: React.FC<
  PatentRecordDetailModalProps
> = ({ isOpen, onClose, record }) => {
  if (!record) return null;

  /**
   * フィールド値をクリップボードにコピー
   */
  const handleCopyField = (fieldLabel: string, value: string) => {
    if (!value) return;

    navigator.clipboard.writeText(value);
    toast.success(`${fieldLabel}をコピーしました`);
  };

  /**
   * レコードの全フィールドを取得（主要フィールド以外）
   */
  const otherFields = Object.entries(record).filter(
    ([key]) => !MAIN_FIELDS.some((field) => field.key === key)
  );

  return (
    <Dialog open={isOpen} onOpenChange={onClose}>
      <DialogContent className="sm:max-w-6xl w-[60%] max-h-[90vh] flex flex-col overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="text-xl font-bold">
            特許レコード詳細
          </DialogTitle>
          <DialogDescription>
            このレコードの詳細情報を確認できます
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 py-4">
          {/* 主要フィールド */}
          <div className="space-y-3">
            <h3 className="text-sm font-semibold text-gray-700 flex items-center gap-2">
              <Badge variant="default">主要情報</Badge>
            </h3>
            {MAIN_FIELDS.map((field) => {
              const value = record[field.key];
              if (!value) return null;

              const valueStr = String(value);

              return (
                <div
                  key={field.key}
                  className="border border-gray-200 rounded-md p-3 bg-gray-50"
                >
                  <div className="flex items-start justify-between gap-2 mb-1">
                    <span className="text-sm font-semibold text-gray-700">
                      {field.label}
                      {field.important && (
                        <Badge variant="secondary" className="ml-2 text-xs">
                          重要
                        </Badge>
                      )}
                    </span>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => handleCopyField(field.label, valueStr)}
                      className="h-6 px-2"
                    >
                      <Copy className="h-3 w-3 mr-1" />
                      コピー
                    </Button>
                  </div>
                  <p className="text-sm text-gray-900 whitespace-pre-wrap break-words">
                    {valueStr}
                  </p>
                </div>
              );
            })}
          </div>

          {/* その他のフィールド */}
          {otherFields.length > 0 && (
            <div className="space-y-3">
              <h3 className="text-sm font-semibold text-gray-700 flex items-center gap-2">
                <Badge variant="outline">その他の情報</Badge>
              </h3>
              <div className="grid grid-cols-2 gap-3">
                {otherFields.map(([key, value]) => {
                  if (!value) return null;

                  const displayValue =
                    typeof value === "object"
                      ? JSON.stringify(value, null, 2)
                      : String(value);

                  return (
                    <div
                      key={key}
                      className="border border-gray-200 rounded-md p-2 bg-white"
                    >
                      <div className="flex items-center justify-between gap-2 mb-1">
                        <span className="text-xs font-medium text-gray-600">
                          {key}
                        </span>
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => handleCopyField(key, displayValue)}
                          className="h-5 px-1"
                        >
                          <Copy className="h-3 w-3" />
                        </Button>
                      </div>
                      <p
                        className="text-xs text-gray-800 truncate"
                        title={displayValue}
                      >
                        {displayValue}
                      </p>
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={onClose}>
            閉じる
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};
