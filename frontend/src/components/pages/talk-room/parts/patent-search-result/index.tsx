import {
  Card,
  CardContent,
  CardHeader,
} from "@/components/shared/ui-elements/card";
import { Button } from "@/components/shared/ui-elements/button";
import { Badge } from "@/components/shared/ui-elements/badge";
import type { PatentSearchTask } from "@/types/entity/PatentSearchTask";
import { PatentSearchType } from "@/types/enum/PatentSearchType";
import { PATENT_SEARCH_URLS } from "@/constants/patentSearch";
import { ExternalLinkIcon, CopyIcon, CheckIcon } from "@radix-ui/react-icons";
import { useState } from "react";
import { copyToClipboard } from "@/utils/textUtils";

interface PatentSearchResultProps {
  task: PatentSearchTask;
}

const SEARCH_TYPE_LABELS: Record<PatentSearchType, string> = {
  [PatentSearchType.J_PLATPAT]: "J-PlatPat",
  [PatentSearchType.GOOGLE_PATENTS]: "Google Patents",
  [PatentSearchType.PATENTSQUARE]: "PatentSQUARE",
};

export const PatentSearchResult = ({ task }: PatentSearchResultProps) => {
  const [isCopied, setIsCopied] = useState(false);

  const handleCopy = () => {
    copyToClipboard(task.patentSearchQuery);
    setIsCopied(true);
    setTimeout(() => setIsCopied(false), 2000);
  };

  /**
   * 検索URLを作成 & 開く。
   */
  const handleOpenSearch = () => {
    let url = PATENT_SEARCH_URLS[task.patentSearchType];

    // Google Patentsの場合は検索クエリを追加
    if (task.patentSearchType === PatentSearchType.GOOGLE_PATENTS) {
      url = `${url}?q=${encodeURIComponent(task.patentSearchQuery)}`;
    }

    window.open(url, "_blank");
  };

  return (
    <Card className="mb-4 bg-blue-50 border-blue-200">
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Badge variant="outline" className="bg-blue-100">
              {SEARCH_TYPE_LABELS[task.patentSearchType]}
            </Badge>
            <span className="text-sm text-gray-600">
              {new Date(task.createdAt).toLocaleString("ja-JP")}
            </span>
          </div>
        </div>
      </CardHeader>
      <CardContent>
        <div className="space-y-3">
          {/* 検索式の作成依頼メッセージを表示する。 */}
          <div className="flex items-center gap-2">
            <span className="text-sm text-gray-600">
              発明内容：{task.originalQuery}
            </span>
          </div>
          {/* 検索式表示 */}
          <div className="bg-white rounded-md p-4 border border-gray-200">
            <div className="flex items-start justify-between gap-2">
              {/* 検索式を表示する。 */}
              <pre className="flex-1 text-sm font-mono whitespace-pre-wrap break-all">
                {task.patentSearchQuery}
              </pre>
              {/* 検索表示 Button */}
              <Button
                size="sm"
                variant="ghost"
                onClick={handleCopy}
                className="shrink-0"
              >
                {isCopied ? (
                  <CheckIcon className="h-4 w-4 text-green-600" />
                ) : (
                  <CopyIcon className="h-4 w-4" />
                )}
              </Button>
            </div>
          </div>

          {/* アクションボタン */}
          <div className="flex gap-2">
            <Button
              size="sm"
              variant="default"
              onClick={handleOpenSearch}
              className="gap-2"
            >
              <ExternalLinkIcon className="h-4 w-4" />
              {SEARCH_TYPE_LABELS[task.patentSearchType]}で検索
            </Button>
          </div>

          {/* ヘルプテキスト */}
          <p className="text-xs text-gray-500">
            {task.patentSearchType === PatentSearchType.J_PLATPAT
              ? "検索式をコピーして、J-PlatPatの検索窓に貼り付けてください。"
              : task.patentSearchType === PatentSearchType.GOOGLE_PATENTS
              ? "ボタンをクリックすると、Google Patentsで自動的に検索が実行されます。"
              : "検索式をコピーして、PatentSQUAREの検索窓に貼り付けてください。"}
          </p>
        </div>
      </CardContent>
    </Card>
  );
};
