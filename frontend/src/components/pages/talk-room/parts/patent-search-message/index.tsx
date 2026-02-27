/**
 * 特許検索文作成 AI Agent 用メッセージコンポーネント
 */
import { MessageRes } from "@/types/res/message/MessageRes";
import {
  Avatar,
  AvatarFallback,
  AvatarImage,
} from "@/components/shared/ui-elements/avatar";
import { Badge } from "@/components/shared/ui-elements/badge";
import { Button } from "@/components/shared/ui-elements/button";
import { Card, CardContent } from "@/components/shared/ui-elements/card";
import { cn } from "@/libs/utils";
import { useEffect, useState } from "react";
import { useUser } from "@/stores/user";
import { AI_AGENT_TYPE_LABELS } from "@/types/enum/AIAgentType";
import { PatentSearchType } from "@/types/enum/PatentSearchType";
import { PATENT_SEARCH_URLS } from "@/constants/patentSearch";
import { ExternalLinkIcon, CopyIcon, CheckIcon } from "@radix-ui/react-icons";
import { copyToClipboard } from "@/utils/textUtils";
import type { PatentSearchTask } from "@/types/entity/PatentSearchTask";

interface PatentSearchMessageProps {
  message: MessageRes;
  task?: PatentSearchTask; // オプションで特許検索タスク情報を渡せる
}

const SEARCH_TYPE_LABELS: Record<PatentSearchType, string> = {
  [PatentSearchType.J_PLATPAT]: "J-PlatPat",
  [PatentSearchType.GOOGLE_PATENTS]: "Google Patents",
  [PatentSearchType.PATENTSQUARE]: "PatentSQUARE",
};

/**
 * 特許検索文作成 AI Agent 用メッセージ UI Component
 *
 * - メッセージの送信者(AI/User)によって表示を変える
 * - AI Agentのバッジを表示する
 * - 特許検索式のコピー機能を提供する
 * - 特許検索サイトへのリンクを提供する
 */
export const PatentSearchMessage = ({
  message,
  task,
}: PatentSearchMessageProps) => {
  const isUser = message.sender === "USER";
  const { user } = useUser();
  const [userProfileImage, setUserProfileImage] = useState<string | null>(null);
  const [isCopied, setIsCopied] = useState(false);

  // ユーザープロフィール画像をローカルストレージから取得
  useEffect(() => {
    if (isUser) {
      const profileImageUrl = localStorage.getItem("userProfileImage");
      setUserProfileImage(profileImageUrl);
    }
  }, [isUser]);

  const handleCopy = (text: string) => {
    copyToClipboard(text);
    setIsCopied(true);
    setTimeout(() => setIsCopied(false), 2000);
  };

  /**
   * 検索URLを作成 & 開く
   */
  const handleOpenSearch = (searchType: PatentSearchType, query: string) => {
    let url = PATENT_SEARCH_URLS[searchType];

    // Google Patentsの場合は検索クエリを追加
    if (searchType === PatentSearchType.GOOGLE_PATENTS) {
      url = `${url}?q=${encodeURIComponent(query)}`;
    }

    window.open(url, "_blank");
  };

  return (
    <div
      className={cn(
        "flex items-start gap-4 w-full",
        isUser ? "flex-row-reverse" : "flex-row"
      )}
    >
      {/* アバター */}
      <Avatar
        className={cn("h-10 w-10", isUser ? "bg-blue-500" : "bg-green-500")}
      >
        <AvatarImage
          src={
            isUser ? userProfileImage || "/user-avatar.png" : "/crowd-chem.png"
          }
        />
        <AvatarFallback>
          {isUser ? user?.name?.charAt(0) || "U" : "AI"}
        </AvatarFallback>
      </Avatar>

      {/* メッセージ */}
      <div className={cn("max-w-[80%]", isUser ? "" : "")}>
        <div
          className={cn(
            "rounded-lg p-3",
            isUser ? "bg-blue-100 text-blue-900" : "bg-green-100 text-green-900"
          )}
        >
          {/* AI Agent バッジ */}
          {!isUser && message.agentType && (
            <Badge variant="outline" className="mb-2 text-xs">
              {AI_AGENT_TYPE_LABELS[message.agentType] || message.agentType}
            </Badge>
          )}

          <p className="whitespace-pre-wrap break-words">{message.content}</p>
          <div className="text-xs mt-1 text-gray-500">
            {new Date(message.createdAt).toLocaleTimeString()}
          </div>
        </div>

        {/* 特許検索タスク情報がある場合は検索式カードを表示 */}
        {!isUser && task && (
          <Card className="mt-3 bg-blue-50 border-blue-200">
            <CardContent className="pt-4">
              <div className="space-y-3">
                {/* 検索タイプバッジ */}
                <div className="flex items-center gap-2">
                  <Badge variant="outline" className="bg-blue-100">
                    {SEARCH_TYPE_LABELS[task.patentSearchType]}
                  </Badge>
                  <span className="text-xs text-gray-500">
                    検索式が生成されました
                  </span>
                </div>

                {/* 発明内容 */}
                {task.originalQuery && (
                  <div className="text-sm text-gray-600">
                    <span className="font-medium">発明内容：</span>
                    {task.originalQuery}
                  </div>
                )}

                {/* 検索式表示 */}
                <div className="bg-white rounded-md p-3 border border-gray-200">
                  <div className="flex items-start justify-between gap-2">
                    <pre className="flex-1 text-sm font-mono whitespace-pre-wrap break-all">
                      {task.patentSearchQuery}
                    </pre>
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={() => handleCopy(task.patentSearchQuery)}
                      className="shrink-0"
                      title="検索式をコピー"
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
                <div className="flex gap-2 flex-wrap">
                  <Button
                    size="sm"
                    variant="default"
                    onClick={() =>
                      handleOpenSearch(
                        task.patentSearchType,
                        task.patentSearchQuery
                      )
                    }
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
        )}
      </div>
    </div>
  );
};
