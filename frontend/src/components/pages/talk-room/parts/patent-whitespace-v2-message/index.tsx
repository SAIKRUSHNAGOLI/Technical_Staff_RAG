/**
 * Patent Whitespace V2 AI Agent 用メッセージコンポーネント
 */
import { MessageRes } from "@/types/res/message/MessageRes";
import {
  Avatar,
  AvatarFallback,
  AvatarImage,
} from "@/components/shared/ui-elements/avatar";
import { Badge } from "@/components/shared/ui-elements/badge";
import { Progress } from "@/components/shared/ui-elements/progress";
import { cn } from "@/libs/utils";
import { useEffect, useState, useRef } from "react";
import { useUser } from "@/stores/user";
import { AI_AGENT_TYPE_LABELS } from "@/types/enum/AIAgentType";
import { PatentWhitespaceV2Step1ResultTable } from "../patent-whitespace-v2-step1-result-table";
import { PatentWhitespaceV2Step2ResultTable } from "../patent-whitespace-v2-step2-result-table";
import {
  PatentWhitespaceV2Status,
  Step1ComparisonTable,
  Step2DetailedComparisonTable,
} from "@/types/entity/PatentWhitespaceV2Task";
import { usePatentWhitespaceV2Progress } from "@/hooks/usePatentWhitespaceV2Progress";

interface PatentWhitespaceV2Data {
  // Step1結果（概要リスト）
  comparisonTable?: Step1ComparisonTable | null;
  totalCount?: number;

  // Step2結果（詳細リスト）
  detailedComparisonTable?: Step2DetailedComparisonTable | null;
  totalPatents?: number;
  matchCount?: number;
  uncertainCount?: number;
  mismatchCount?: number;

  taskId: string;
  status: PatentWhitespaceV2Status;
}

interface PatentWhitespaceV2MessageProps {
  message: MessageRes;
  whitespaceV2Data?: PatentWhitespaceV2Data;
  threadId?: string;
  isExecutingStep2?: boolean;
  onExecuteStep2?: () => void;
  onDataRefresh?: () => void;
  onMessageUpdate?: () => void;
}

/**
 * Step1完了メッセージかどうかを判定
 */
const isStep1CompletionMessage = (content: string): boolean => {
  return content.includes("概要リスト生成が完了しました");
};

/**
 * Step2完了メッセージかどうかを判定
 */
const isStep2CompletionMessage = (content: string): boolean => {
  return content.includes("詳細リスト生成が完了しました");
};

/**
 * Patent Whitespace V2 AI Agent 用メッセージ UI Component
 */
export const PatentWhitespaceV2Message = ({
  message,
  whitespaceV2Data,
  threadId,
  isExecutingStep2 = false,
  onExecuteStep2,
  onDataRefresh,
  onMessageUpdate,
}: PatentWhitespaceV2MessageProps) => {
  const isUser = message.sender === "USER";
  const { user } = useUser();
  const [userProfileImage] = useState<string | null>(null);
  const [isTimedOut, setIsTimedOut] = useState(false);

  // whitespaceV2Dataの最新値を保持するRef（クロージャー問題回避）
  const whitespaceV2DataRef = useRef(whitespaceV2Data);
  // Step1リトライ回数を保持するRef（クロージャー問題回避）
  const step1RetryCountRef = useRef(0);
  // Step2リトライ回数を保持するRef（クロージャー問題回避）
  const step2RetryCountRef = useRef(0);

  // SSE進捗接続（Step2処理中のみ）
  const { progress } = usePatentWhitespaceV2Progress(
    threadId || "",
    onMessageUpdate
  );

  // whitespaceV2DataRefを常に最新値に保つ（クロージャー問題回避）
  useEffect(() => {
    whitespaceV2DataRef.current = whitespaceV2Data;
  }, [whitespaceV2Data]);

  // Step1完了判定
  const hasStep1Results =
    whitespaceV2Data?.comparisonTable !== null &&
    whitespaceV2Data?.comparisonTable !== undefined;

  // Step2処理中判定
  const isStep2Processing =
    whitespaceV2Data?.status === PatentWhitespaceV2Status.STEP2_PROCESSING ||
    isExecutingStep2;

  // Step2完了判定
  const hasStep2Results =
    whitespaceV2Data?.detailedComparisonTable !== null &&
    whitespaceV2Data?.detailedComparisonTable !== undefined;

  // Step1完了メッセージが表示された時に、データが存在しない場合はタスクを再取得
  useEffect(() => {
    if (
      !isUser &&
      isStep1CompletionMessage(message.content) &&
      !hasStep1Results &&
      message.relatedTaskId &&
      onDataRefresh
    ) {
      const maxRetries = 5; // 最大5回リトライ
      const retryDelay = 1000; // 1秒間隔

      const fetchWithRetry = async (): Promise<void> => {
        // データが既に存在する場合は早期リターン（Refから最新値を取得）
        const currentData = whitespaceV2DataRef.current;
        if (
          currentData?.comparisonTable !== null &&
          currentData?.comparisonTable !== undefined
        ) {
          console.log(
            "[PatentWhitespaceV2] データが既に存在するため、リトライをスキップ"
          );
          return;
        }

        console.log(
          `[PatentWhitespaceV2] Step1データ取得試行 ${
            step1RetryCountRef.current + 1
          }/${maxRetries + 1}`
        );

        await onDataRefresh();

        // Promise化して確実な待機を実現
        return new Promise<void>((resolve) => {
          setTimeout(() => {
            // Refから最新値を取得してチェック（クロージャー問題回避）
            const currentDataAfterRefresh = whitespaceV2DataRef.current;
            const hasData =
              currentDataAfterRefresh?.comparisonTable !== null &&
              currentDataAfterRefresh?.comparisonTable !== undefined;

            if (hasData) {
              console.log("[PatentWhitespaceV2] データ取得成功");
              resolve();
            } else {
              step1RetryCountRef.current += 1;
              if (step1RetryCountRef.current < maxRetries) {
                console.log(
                  `[PatentWhitespaceV2] Step1データ未取得、${retryDelay}ms後に再試行`
                );
                setTimeout(() => {
                  fetchWithRetry().then(resolve);
                }, retryDelay);
              } else {
                console.warn(
                  "[PatentWhitespaceV2] Step1最大リトライ回数に達しました"
                );
                resolve();
              }
            }
          }, retryDelay);
        });
      };

      // 初回実行
      fetchWithRetry();
    }
  }, [
    isUser,
    message.content,
    message.relatedTaskId,
    hasStep1Results,
    onDataRefresh,
  ]);

  // Step2完了メッセージが表示された時に、データが存在しない場合はタスクを再取得
  useEffect(() => {
    if (
      !isUser &&
      isStep2CompletionMessage(message.content) &&
      !hasStep2Results &&
      message.relatedTaskId &&
      onDataRefresh
    ) {
      const maxRetries = 5; // 最大5回リトライ
      const retryDelay = 1000; // 1秒間隔

      const fetchWithRetry = async (): Promise<void> => {
        // データが既に存在する場合は早期リターン（Refから最新値を取得）
        const currentData = whitespaceV2DataRef.current;
        if (
          currentData?.detailedComparisonTable !== null &&
          currentData?.detailedComparisonTable !== undefined
        ) {
          console.log(
            "[PatentWhitespaceV2] Step2データが既に存在するため、リトライをスキップ"
          );
          return;
        }

        console.log(
          `[PatentWhitespaceV2] Step2データ取得試行 ${
            step2RetryCountRef.current + 1
          }/${maxRetries + 1}`
        );

        await onDataRefresh();

        // Promise化して確実な待機を実現
        return new Promise<void>((resolve) => {
          setTimeout(() => {
            // Refから最新値を取得してチェック（クロージャー問題回避）
            const currentDataAfterRefresh = whitespaceV2DataRef.current;
            const hasData =
              currentDataAfterRefresh?.detailedComparisonTable !== null &&
              currentDataAfterRefresh?.detailedComparisonTable !== undefined;

            if (hasData) {
              console.log("[PatentWhitespaceV2] Step2データ取得成功");
              resolve();
            } else {
              step2RetryCountRef.current += 1;
              if (step2RetryCountRef.current < maxRetries) {
                console.log(
                  `[PatentWhitespaceV2] Step2データ未取得、${retryDelay}ms後に再試行`
                );
                setTimeout(() => {
                  fetchWithRetry().then(resolve);
                }, retryDelay);
              } else {
                console.warn(
                  "[PatentWhitespaceV2] Step2最大リトライ回数に達しました"
                );
                resolve();
              }
            }
          }, retryDelay);
        });
      };

      // 初回実行
      fetchWithRetry();
    }
  }, [
    isUser,
    message.content,
    message.relatedTaskId,
    hasStep2Results,
    onDataRefresh,
  ]);

  // タイムアウト判定（30分）
  useEffect(() => {
    if (isStep2Processing) {
      const timeout = setTimeout(() => {
        setIsTimedOut(true);
      }, 30 * 60 * 1000); // 30分

      return () => clearTimeout(timeout);
    }
  }, [isStep2Processing]);

  return (
    <div
      className={cn(
        "flex items-start gap-4 w-full",
        isUser ? "flex-row-reverse" : "flex-row"
      )}
    >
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
      <div className={cn("flex flex-col gap-2", "max-w-[70%] w-full")}>
        {!isUser && message.agentType && (
          <Badge variant="outline" className="w-fit text-xs">
            {AI_AGENT_TYPE_LABELS[message.agentType]}
          </Badge>
        )}
        <div
          className={cn(
            "rounded-lg px-4 py-3 text-sm whitespace-pre-wrap break-words",
            isUser
              ? "bg-blue-100 text-blue-900 self-end"
              : "bg-purple-100 text-purple-900 self-start"
          )}
        >
          {message.content}
        </div>
        {isStep1CompletionMessage(message.content) &&
          hasStep1Results &&
          whitespaceV2Data && (
            <div className="mt-2">
              <PatentWhitespaceV2Step1ResultTable
                comparisonTable={whitespaceV2Data.comparisonTable}
                totalCount={whitespaceV2Data.totalCount || 0}
                onExecuteStep2={onExecuteStep2}
                disabled={isExecutingStep2}
              />
            </div>
          )}
        {isStep2Processing && !isTimedOut && (
          <div className="mt-2 p-4 bg-blue-50 rounded-lg border border-blue-200">
            {/* ヘッダー */}
            <div className="flex items-center gap-2 mb-2">
              <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-blue-600"></div>
              <span className="text-sm font-medium text-blue-900">
                {progress?.message || "詳細リスト生成を実行中..."}
              </span>
              <span className="ml-auto text-sm font-semibold text-gray-700">
                {progress?.progress || 0}%
              </span>
            </div>

            {/* 進捗バー */}
            {progress && (
              <div className="mb-3">
                <Progress value={progress.progress || 0} className="h-2" />
              </div>
            )}

            {/* バッチ情報（詳細表示） */}
            {progress?.batch_info && (
              <>
                <div className="grid grid-cols-2 gap-2 text-xs text-gray-600 mb-2">
                  <div className="flex items-center gap-1">
                    <span className="font-medium">総特許数:</span>
                    <span>{progress.batch_info.total_patents}件</span>
                  </div>
                  <div className="flex items-center gap-1">
                    <span className="font-medium">バッチサイズ:</span>
                    <span>{progress.batch_info.batch_size}件</span>
                  </div>
                  <div className="flex items-center gap-1">
                    <span className="font-medium">バッチ進捗:</span>
                    <span>
                      {progress.batch_info.current_batch} /{" "}
                      {progress.batch_info.batch_count}
                    </span>
                  </div>
                  <div className="flex items-center gap-1">
                    <span className="font-medium">処理済み:</span>
                    <span>
                      {progress.batch_info.processed_patents || 0} /{" "}
                      {progress.batch_info.total_patents}件
                    </span>
                  </div>
                </div>

                {/* 処理時間の目安 */}
                <div className="text-xs text-gray-600 bg-blue-100 p-2 rounded">
                  ⏱️ 処理時間の目安: 約
                  {Math.ceil(progress.batch_info.batch_count / 3) * 2}〜
                  {Math.ceil(progress.batch_info.batch_count / 3) * 4}分
                  （並列処理: 3バッチ）
                </div>
              </>
            )}
          </div>
        )}
        {isStep2CompletionMessage(message.content) &&
          hasStep2Results &&
          whitespaceV2Data && (
            <div className="mt-2">
              <PatentWhitespaceV2Step2ResultTable
                detailedComparisonTable={
                  whitespaceV2Data.detailedComparisonTable
                }
                totalPatents={whitespaceV2Data.totalPatents || 0}
                matchCount={whitespaceV2Data.matchCount || 0}
                uncertainCount={whitespaceV2Data.uncertainCount || 0}
                mismatchCount={whitespaceV2Data.mismatchCount || 0}
              />
            </div>
          )}
        {isTimedOut && (
          <div className="mt-2 p-4 bg-yellow-50 rounded-lg border border-yellow-200">
            <p className="text-sm text-yellow-800">
              ⚠️
              処理がタイムアウトしました。ページをリロードして結果を確認してください。
            </p>
          </div>
        )}
      </div>
    </div>
  );
};
