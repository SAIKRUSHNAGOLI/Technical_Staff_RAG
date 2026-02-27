/**
 * Patent Structure Table AI Agent 用メッセージコンポーネント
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
import { PatentStructureTableDisplay } from "../patent-structure-table-display";

interface PatentClaim {
  claimNumber: string;
  claimItems: Array<{
    itemNumber: string;
    description: string;
    referenceNumbers: string[];
  }>;
  summary: string;
}

interface PatentStructureData {
  patentNumber: string;
  title: string;
  claims: PatentClaim[];
  summary: string;
}

interface PatentStructureTableMessageProps {
  message: MessageRes;
  structureData?: PatentStructureData;
}

/**
 * Patent Structure Table AI Agent 用メッセージ UI Component
 *
 * - メッセージの送信者(AI/User)によって表示を変える
 * - AI Agentのバッジを表示する
 * - 抽出完了時は構成表を表示
 */
export const PatentStructureTableMessage = ({
  message,
  structureData,
}: PatentStructureTableMessageProps) => {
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

  // 抽出完了かどうか判定
  const isCompleted =
    !isUser &&
    structureData &&
    structureData.claims &&
    structureData.claims.length > 0;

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
            isUser
              ? "bg-blue-100 text-blue-900"
              : "bg-purple-100 text-purple-900"
          )}
        >
          {/* AI Agent バッジ */}
          {!isUser && message.agentType && (
            <div className="flex gap-2 mb-2">
              <Badge variant="outline" className="text-xs">
                {AI_AGENT_TYPE_LABELS[message.agentType] || message.agentType}
              </Badge>
            </div>
          )}

          <p className="whitespace-pre-wrap break-words">{message.content}</p>

          <div className="text-xs mt-1 text-gray-500">
            特許の構成表が作成されました。
          </div>
        </div>

        {/* AIメッセージで抽出完了している場合、構成表を表示 */}
        {!isUser && isCompleted && structureData && (
          <div className="mt-3">
            <PatentStructureTableDisplay data={structureData} />
          </div>
        )}
      </div>
    </div>
  );
};
