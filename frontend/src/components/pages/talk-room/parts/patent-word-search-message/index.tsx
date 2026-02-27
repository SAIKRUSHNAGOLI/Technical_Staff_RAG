/**
 * Patent Word Search AI Agent 用メッセージコンポーネント
 */
import { MessageRes } from "@/types/res/message/MessageRes";
import {
  Avatar,
  AvatarFallback,
  AvatarImage,
} from "@/components/shared/ui-elements/avatar";
import { Badge } from "@/components/shared/ui-elements/badge";
import { cn } from "@/libs/utils";
import { useEffect, useState } from "react";
import { useUser } from "@/stores/user";
import { AI_AGENT_TYPE_LABELS } from "@/types/enum/AIAgentType";
import { PatentSearchResultTable } from "../patent-search-result-table";
import {
  PatentSearchResult,
  SearchParameters,
} from "@/types/entity/PatentWordSearchTask";

interface PatentWordSearchMessageProps {
  message: MessageRes;
  searchResults?: PatentSearchResult[];
  searchParameters?: SearchParameters;
  taskId?: string;
  isHearingPhase?: boolean;
  waitingForUserInput?: boolean;
}

/**
 * Patent Word Search AI Agent 用メッセージ UI Component
 *
 * - メッセージの送信者(AI/User)によって表示を変える
 * - AI Agentのバッジを表示する
 * - 検索完了時は検索結果テーブルを表示
 */
export const PatentWordSearchMessage = ({
  message,
  searchResults = [],
  searchParameters,
  taskId,
  isHearingPhase = false,
  waitingForUserInput = false,
}: PatentWordSearchMessageProps) => {
  const isUser = message.sender === "USER";
  const { user } = useUser();
  const [userProfileImage, setUserProfileImage] = useState<string | null>(null);

  // ユーザープロフィール画像をローカルストレージから取得
  useEffect(() => {
    if (isUser) {
      const profileImageUrl = localStorage.getItem("userProfileImage");
      setUserProfileImage(profileImageUrl);
    }
  }, [isUser]);

  // 検索完了かどうか判定
  // 【検索結果】メッセージの場合のみ、検索結果テーブルを表示する
  const isCompleted =
    !isUser &&
    searchResults.length > 0 &&
    searchParameters &&
    (message.content.includes("【検索結果】") ||
      message.content.includes("検索結果"));

  // AI メッセージで、ヒアリング中の最新メッセージかどうか判定
  const isLatestHearingMessage =
    !isUser && isHearingPhase && waitingForUserInput;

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
            <div className="flex gap-2 mb-2">
              <Badge variant="outline" className="text-xs">
                {AI_AGENT_TYPE_LABELS[message.agentType] || message.agentType}
              </Badge>
              {/* ヒアリング中バッジ */}
              {isLatestHearingMessage && (
                <Badge variant="secondary" className="text-xs bg-yellow-100 text-yellow-800 border-yellow-300">
                  🔄 ヒアリング中
                </Badge>
              )}
              {/* 承認待ちバッジ */}
              {isLatestHearingMessage && waitingForUserInput && (
                <Badge variant="secondary" className="text-xs bg-blue-100 text-blue-800 border-blue-300">
                  ✅ 承認待ち
                </Badge>
              )}
            </div>
          )}

          <p className="whitespace-pre-wrap break-words">{message.content}</p>

          {/* ヒアリング中のヒント表示 */}
          {isLatestHearingMessage && waitingForUserInput && (
            <div className="mt-3 p-3 bg-blue-50 border border-blue-200 rounded-md text-sm text-blue-700">
              <p className="font-semibold mb-1">💡 次のステップ:</p>
              <ul className="list-disc list-inside space-y-1 ml-2">
                <li>内容が正しい場合: 「はい」「お願いします」などと返信</li>
                <li>変更したい場合: 追加・削除したいキーワードを伝えてください</li>
              </ul>
            </div>
          )}

          <div className="text-xs mt-1 text-gray-500">
            {new Date(message.createdAt).toLocaleTimeString()}
          </div>
        </div>

        {/* AIメッセージで検索完了している場合、検索結果テーブルを表示 */}
        {!isUser && isCompleted && taskId && (
          <div className="mt-3">
            <PatentSearchResultTable
              taskId={taskId}
              results={searchResults}
              searchParameters={searchParameters}
            />
          </div>
        )}
      </div>
    </div>
  );
};
