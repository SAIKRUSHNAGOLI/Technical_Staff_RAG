/**
 * キーワード特許クリアランスメッセージコンポーネント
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
import { KeywordClearanceResultTable } from "../keyword-clearance-result-table";
import {
  SummaryTableItem,
  ClaimEvaluationItem,
} from "@/types/entity/KeywordClearance";
import { useKeywordClearanceProgress } from "@/hooks/useKeywordClearanceProgress";

interface KeywordClearanceData {
  summaryTable?: SummaryTableItem[]; // 対比表（サマリー表）データ
  claimEvaluations?: ClaimEvaluationItem[]; // 請求項・構成要件ごとの評価リスト
  totalPatents: number;
  matchCount: number;
  uncertainCount: number;
  mismatchCount: number;
  taskId: string; // タスクID
  threadId: string; // スレッドID
  status: "PROCESSING" | "COMPLETED" | "ERROR"; // タスクステータス
}

interface KeywordClearanceMessageProps {
  message: MessageRes;
  keywordClearanceData?: KeywordClearanceData;
  threadId?: string;
  onDataRefresh?: () => void; // データ再取得コールバック
}

/**
 * Keyword Clearance AI Agent 用メッセージ UI Component
 *
 * - メッセージの送信者(AI/User)によって表示を変える
 * - AI Agentのバッジを表示する
 * - 分析完了時は対比表を表示
 */
export const KeywordClearanceMessage = ({
  message,
  keywordClearanceData,
  threadId,
  onDataRefresh,
}: KeywordClearanceMessageProps) => {
  const isUser = message.sender === "USER";
  const { user } = useUser();
  const [userProfileImage, setUserProfileImage] = useState<string | null>(null);

  // SSE進捗接続（処理中のみ）
  // DB状態（keywordClearanceData.status）も渡してCOMPLETED判定を確実にする
  const { hasCompleted } = useKeywordClearanceProgress(
    threadId,
    keywordClearanceData?.status
  );

  // ユーザープロフィール画像をローカルストレージから取得
  useEffect(() => {
    if (isUser) {
      const profileImageUrl = localStorage.getItem("userProfileImage");
      setUserProfileImage(profileImageUrl);
    }
  }, [isUser]);

  // COMPLETED通知を受信したらタスクデータを再取得
  useEffect(() => {
    if (hasCompleted && onDataRefresh) {
      console.log("[KeywordClearance] COMPLETED検知、DBデータを取得");
      onDataRefresh(); // fetchKeywordClearanceTasks() を呼び出す
    }
  }, [hasCompleted, onDataRefresh]);

  // 分析完了かどうか判定
  const isCompleted =
    !isUser &&
    keywordClearanceData &&
    keywordClearanceData.summaryTable &&
    Array.isArray(keywordClearanceData.summaryTable) &&
    keywordClearanceData.totalPatents > 0;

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
              : "bg-orange-100 text-orange-900"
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

          {/* 統計情報バッジ */}
          {!isUser && isCompleted && keywordClearanceData && (
            <div className="flex gap-2 mt-3 flex-wrap">
              <Badge variant="secondary" className="text-xs">
                📊 総特許数: {keywordClearanceData.totalPatents}件
              </Badge>
              <Badge variant="default" className="text-xs bg-green-600">
                ✅ 一致: {keywordClearanceData.matchCount}件
              </Badge>
              <Badge variant="default" className="text-xs bg-yellow-600">
                ⚠️ 不確実: {keywordClearanceData.uncertainCount}件
              </Badge>
              <Badge variant="default" className="text-xs bg-gray-600">
                ❌ 不一致: {keywordClearanceData.mismatchCount}件
              </Badge>
            </div>
          )}
        </div>

        {/* AIメッセージで分析完了している場合、対比表を表示 */}
        {!isUser &&
          isCompleted &&
          keywordClearanceData &&
          keywordClearanceData.summaryTable && (
            <div className="mt-3">
              <KeywordClearanceResultTable
                summaryTable={keywordClearanceData.summaryTable}
                totalPatents={keywordClearanceData.totalPatents}
                matchCount={keywordClearanceData.matchCount}
                uncertainCount={keywordClearanceData.uncertainCount}
                mismatchCount={keywordClearanceData.mismatchCount}
                csvFileName={`keyword_clearance_${keywordClearanceData.taskId}.csv`}
                threadId={keywordClearanceData.threadId}
              />
            </div>
          )}
      </div>
    </div>
  );
};
