/**
 * Patent Clearance AI Agent 用メッセージコンポーネント
 */
import { MessageRes } from "@/types/res/message/MessageRes";
import {
  Avatar,
  AvatarFallback,
  AvatarImage,
} from "@/components/shared/ui-elements/avatar";
import { Badge } from "@/components/shared/ui-elements/badge";
import { cn } from "@/libs/utils";
import { useEffect, useState, useMemo } from "react";
import { useUser } from "@/stores/user";
import { AI_AGENT_TYPE_LABELS } from "@/types/enum/AIAgentType";
import { PatentClearanceResultTable } from "../patent-clearance-result-table";
import { usePatentClearanceProgress } from "@/hooks/usePatentClearanceProgress";
import { PatentClearanceProgressDisplay } from "../patent-clearance-progress";
import { PatentClearanceStatus } from "@/types/enum/PatentClearanceStatus";

interface PatentClearanceData {
  analysisResults?: unknown; // JSON形式の分析結果
  csvContent?: string; // Base64エンコードされたCSV（後方互換性のため）
  totalPatents: number;
  highRiskCount: number;
  csvFileName?: string;
  taskId: string; // タスクID（詳細ページへのリンク用）
  status: PatentClearanceStatus; // タスクステータス
}

interface PatentClearanceMessageProps {
  message: MessageRes;
  clearanceData?: PatentClearanceData;
  threadId?: string;
  onDataRefresh?: () => void; // データ再取得コールバック
}

/**
 * Patent Clearance AI Agent 用メッセージ UI Component
 *
 * - メッセージの送信者(AI/User)によって表示を変える
 * - AI Agentのバッジを表示する
 * - 分析完了時は対比表を表示
 */
export const PatentClearanceMessage = ({
  message,
  clearanceData,
  threadId,
  onDataRefresh,
}: PatentClearanceMessageProps) => {
  const isUser = message.sender === "USER";
  const { user } = useUser();
  const [userProfileImage, setUserProfileImage] = useState<string | null>(null);
  const [isTimedOut, setIsTimedOut] = useState(false);

  // SSE進捗接続（処理中のみ）
  // DB状態（clearanceData.status）も渡してCOMPLETED判定を確実にする
  const { progress, hasCompleted } = usePatentClearanceProgress(
    threadId,
    clearanceData?.status
  );

  // SSEのprogress.resultから取得したデータをclearanceDataとして使用
  // 優先順位: progress.result (SSE経由) > clearanceData (DB経由、常にフォールバック)
  const effectiveClearanceData: PatentClearanceData | undefined = useMemo(
    () =>
      progress?.result?.analysisResults
        ? {
            // SSE経由（progress.result優先）
            analysisResults: progress.result.analysisResults,
            totalPatents: progress.result.totalPatents || 0,
            highRiskCount: progress.result.highRiskCount || 0,
            taskId: progress.taskId,
            status: PatentClearanceStatus.COMPLETED,
          }
        : clearanceData, // DB経由（シンプルにclearanceDataを使用）
    [
      progress?.result?.analysisResults,
      progress?.result?.totalPatents,
      progress?.result?.highRiskCount,
      progress?.taskId,
      clearanceData,
    ]
  );

  // タイムアウト処理（30分 = 1800000ms）
  useEffect(() => {
    if (clearanceData?.status === PatentClearanceStatus.PROCESSING) {
      const timeout = setTimeout(() => {
        setIsTimedOut(true);
      }, 1800000); // 30分

      return () => clearTimeout(timeout);
    } else {
      setIsTimedOut(false);
    }
  }, [clearanceData?.status]);

  // ユーザープロフィール画像をローカルストレージから取得
  useEffect(() => {
    if (isUser) {
      const profileImageUrl = localStorage.getItem("userProfileImage");
      setUserProfileImage(profileImageUrl);
    }
  }, [isUser]);

  // 分析完了かどうか判定（JSON or CSV）
  // タスクのステータスがCOMPLETEDの場合のみ対比表を表示
  // progress.resultから取得したデータも考慮
  const hasResults =
    !isUser &&
    effectiveClearanceData &&
    effectiveClearanceData.status === PatentClearanceStatus.COMPLETED &&
    (effectiveClearanceData.analysisResults ||
      effectiveClearanceData.csvContent) &&
    effectiveClearanceData.totalPatents > 0;

  // 処理中かどうか判定
  const isProcessing =
    !isUser &&
    (effectiveClearanceData?.status === PatentClearanceStatus.PROCESSING ||
      progress?.phase === "PROCESSING");

  // データ読み込み中判定: statusがCOMPLETEDだが、データがまだない状態
  // progress.resultがある場合はデータ読み込み中ではない
  const isDataLoading =
    !isUser &&
    effectiveClearanceData?.status === PatentClearanceStatus.COMPLETED &&
    !hasResults &&
    !progress?.result;

  // デバッグログ（開発時のみ）
  useEffect(() => {
    if (effectiveClearanceData && !isUser) {
      console.log(
        "[PatentClearance Debug] effectiveClearanceData:",
        effectiveClearanceData
      );
      console.log(
        "[PatentClearance Debug] status:",
        effectiveClearanceData.status
      );
      console.log(
        "[PatentClearance Debug] analysisResults:",
        effectiveClearanceData.analysisResults
      );
      console.log(
        "[PatentClearance Debug] totalPatents:",
        effectiveClearanceData.totalPatents
      );
      console.log("[PatentClearance Debug] hasResults:", hasResults);
      console.log("[PatentClearance Debug] isDataLoading:", isDataLoading);
      console.log("[PatentClearance Debug] hasCompleted:", hasCompleted);
      console.log("[PatentClearance Debug] progress.result:", progress?.result);
    }
  }, [
    effectiveClearanceData,
    isUser,
    hasResults,
    isDataLoading,
    hasCompleted,
    progress?.result,
  ]);

  // COMPLETED通知を受信したらタスクデータを再取得
  // progress.resultは一時的なので、clearanceDataも更新する（DBを信頼）
  useEffect(() => {
    if (hasCompleted && onDataRefresh) {
      console.log("[PatentClearance] COMPLETED検知、DBデータを取得");
      onDataRefresh(); // fetchPatentClearanceTasks() を呼び出す
    }
  }, [hasCompleted, onDataRefresh]);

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
          {!isUser && hasResults && effectiveClearanceData && (
            <div className="flex gap-2 mt-3 flex-wrap">
              <Badge variant="secondary" className="text-xs">
                📊 総特許数: {effectiveClearanceData.totalPatents}件
              </Badge>
              <Badge
                variant={
                  effectiveClearanceData.highRiskCount > 0
                    ? "destructive"
                    : "default"
                }
                className="text-xs"
              >
                ⚠️ 高リスク: {effectiveClearanceData.highRiskCount}件
              </Badge>
            </div>
          )}
        </div>

        {/* AIメッセージで処理中の場合、進捗表示 */}
        {!isUser && isProcessing && !isTimedOut && (
          <div className="mt-3">
            <PatentClearanceProgressDisplay progress={progress} />
          </div>
        )}

        {/* タイムアウト時の表示 */}
        {!isUser && isTimedOut && (
          <div className="mt-3 p-4 bg-yellow-50 border border-yellow-200 rounded-lg">
            <p className="text-sm text-yellow-800">
              ⚠️
              処理がタイムアウトしました（30分経過）。処理は継続していますが、画面更新が遅れる可能性があります。
            </p>
          </div>
        )}

        {/* AIメッセージでデータ読み込み中の場合 */}
        {!isUser && isDataLoading && (
          <div className="mt-3 p-4 bg-gray-50 rounded-lg">
            <p className="text-sm text-gray-600">
              📥 データを読み込んでいます...
            </p>
          </div>
        )}

        {/* AIメッセージで分析完了している場合、対比表を表示 */}
        {!isUser && hasResults && effectiveClearanceData && (
          <div className="mt-3">
            <PatentClearanceResultTable
              analysisResults={effectiveClearanceData.analysisResults}
              csvContent={effectiveClearanceData.csvContent}
              totalPatents={effectiveClearanceData.totalPatents}
              highRiskCount={effectiveClearanceData.highRiskCount}
              csvFileName={effectiveClearanceData.csvFileName}
              taskId={effectiveClearanceData.taskId}
              threadId={threadId}
            />
          </div>
        )}
      </div>
    </div>
  );
};
