import { Card, CardContent } from "@/components/shared/ui-elements/card";
import { Button } from "@/components/shared/ui-elements/button";
import { PatentSearchType } from "@/types/enum/PatentSearchType";
import { useState } from "react";

interface PatentSearchSelectorProps {
  onSelectSearchType: (searchType: PatentSearchType | null) => void;
}

const SEARCH_TYPE_OPTIONS = [
  {
    type: PatentSearchType.J_PLATPAT,
    label: "J-PlatPat",
    description: "日本の特許情報プラットフォーム",
    icon: "🇯🇵",
  },
  {
    type: PatentSearchType.GOOGLE_PATENTS,
    label: "Google Patents",
    description: "世界中の特許を検索",
    icon: "🌐",
  },
];

export const PatentSearchSelector = ({
  onSelectSearchType,
}: PatentSearchSelectorProps) => {
  const [selectedType, setSelectedType] = useState<PatentSearchType | null>(
    null
  );

  const handleSelect = (type: PatentSearchType) => {
    // 同じ検索タイプを選択した場合は、選択状態を解除する。
    if (type === selectedType) {
      setSelectedType(null);
      onSelectSearchType(null);
      return;
    }
    setSelectedType(type);
    onSelectSearchType(type);
  };

  return (
    <Card className="mb-4 bg-gradient-to-br from-blue-50 to-indigo-50 border-blue-200">
      <CardContent className="pt-6">
        <div className="space-y-4">
          <div>
            <h3 className="text-lg font-semibold text-gray-800 mb-1">
              特許検索式作成
            </h3>
            <p className="text-sm text-gray-600">
              発明内容を入力すると、選択した検索サイト用の検索式を自動生成します
            </p>
          </div>

          <div className="space-y-2">
            <p className="text-sm font-medium text-gray-700">
              検索サイトを選択してください
            </p>
            <div className="grid grid-cols-1 gap-2">
              {SEARCH_TYPE_OPTIONS.map((option) => (
                <Button
                  key={option.type}
                  variant={selectedType === option.type ? "default" : "outline"}
                  className="h-auto py-3 px-4 justify-start text-left"
                  onClick={() => handleSelect(option.type)}
                >
                  <div className="flex items-start gap-3 w-full">
                    <span className="text-2xl">{option.icon}</span>
                    <div className="flex-1">
                      <div className="font-semibold">{option.label}</div>
                      <div className="text-xs opacity-80">
                        {option.description}
                      </div>
                    </div>
                  </div>
                </Button>
              ))}
            </div>
          </div>

          {selectedType && (
            <div className="bg-white rounded-md p-3 border border-blue-200">
              <p className="text-sm text-gray-700">
                📝 下のテキストボックスに発明内容を入力してください
              </p>
            </div>
          )}
        </div>
      </CardContent>
    </Card>
  );
};
