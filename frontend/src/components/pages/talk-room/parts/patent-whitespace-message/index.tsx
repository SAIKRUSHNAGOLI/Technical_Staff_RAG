/**
 * Patent Whitespace AI Agent 用メッセージコンポーネント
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
import { PatentWhitespacePhase1ResultTable } from "../patent-whitespace-phase1-result-table";
import { PatentWhitespacePhase2ResultTable } from "../patent-whitespace-phase2-result-table";
import {
  PatentWhitespaceStatus,
  SimilarPatentsResult,
  NoveltyAnalysisResult,
} from "@/types/entity/PatentWhitespaceTask";
import { usePatentWhitespaceProgress } from "@/hooks/usePatentWhitespaceProgress";

interface PatentWhitespaceData {
  // Phase 1結果（類似特許探索）
  similarPatents?: SimilarPatentsResult | null; // JSON形式の類似特許リスト
  totalCount?: number; // Phase 1で取得した類似特許の総数

  // Phase 2結果（新規性評価）
  noveltyAnalysis?: NoveltyAnalysisResult | null; // JSON形式の新規性評価結果
  totalPatents?: number; // 分析した特許の総数
  highNoveltyCount?: number; // 高新規性特許の数
  lowNoveltyCount?: number; // 低新規性特許の数

  taskId: string; // タスクID
  status: PatentWhitespaceStatus; // タスクステータス
}

interface PatentWhitespaceMessageProps {
  message: MessageRes;
  whitespaceData?: PatentWhitespaceData;
  threadId?: string;
  isExecutingPhase2?: boolean; // Phase 2実行中フラグ（ボタンクリック直後に即座にtrue）
  onExecutePhase2?: () => void; // Phase 2実行コールバック
  onDataRefresh?: () => void; // データ再取得コールバック
}

/**
 * Phase 1完了メッセージかどうかを判定
 * @param content メッセージ内容
 * @returns Phase 1完了メッセージの場合はtrue
 */
const isPhase1CompletionMessage = (content: string): boolean => {
  return content.includes("類似特許探索が完了しました");
};

/**
 * Phase 2完了メッセージかどうかを判定
 * @param content メッセージ内容
 * @returns Phase 2完了メッセージの場合はtrue
 */
const isPhase2CompletionMessage = (content: string): boolean => {
  return content.includes("新規性評価が完了しました");
};

/**
 * Patent Whitespace AI Agent 用メッセージ UI Component
 *
 * - メッセージの送信者(AI/User)によって表示を変える
 * - AI Agentのバッジを表示する
 * - Phase 1完了時は類似特許リストを表示
 * - Phase 2完了時は新規性評価結果を表示
 */
export const PatentWhitespaceMessage = ({
  message,
  whitespaceData,
  threadId,
  isExecutingPhase2 = false,
  onExecutePhase2,
  onDataRefresh,
}: PatentWhitespaceMessageProps) => {
  const isUser = message.sender === "USER";
  const { user } = useUser();
  const [userProfileImage, setUserProfileImage] = useState<string | null>(null);
  const [isTimedOut, setIsTimedOut] = useState(false);

  // noveltyAnalysisの最新値を保持するRef（クロージャー問題回避）
  const noveltyAnalysisRef = useRef(whitespaceData?.noveltyAnalysis);
  // whitespaceDataの最新値を保持するRef（クロージャー問題回避）
  const whitespaceDataRef = useRef(whitespaceData);
  // hasPhase2Resultsの最新値を保持するRef（クロージャー問題回避）
  const hasPhase2ResultsRef = useRef(false);
  // リトライ回数を保持するRef（クロージャー問題回避）
  const retryCountRef = useRef(0);

  // SSE進捗接続（Phase 2処理中のみ）
  // DB状態（whitespaceData.status）も渡してCOMPLETED判定を確実にする
  const { progress, hasCompleted } = usePatentWhitespaceProgress(
    threadId,
    whitespaceData?.status
  );

  // タイムアウト処理（30分 = 1800000ms）
  useEffect(() => {
    if (whitespaceData?.status === PatentWhitespaceStatus.PHASE2_PROCESSING) {
      const timeout = setTimeout(() => {
        setIsTimedOut(true);
      }, 1800000); // 30分

      return () => clearTimeout(timeout);
    } else {
      setIsTimedOut(false);
    }
  }, [whitespaceData?.status]);

  // Phase 1結果の判定条件（改善版）
  // Phase 2完了後もPhase 1結果を表示するため、statusチェックを削除
  const hasPhase1Results =
    !isUser &&
    whitespaceData?.similarPatents &&
    typeof whitespaceData.similarPatents === "object";

  // Phase 2結果の判定条件（改善版）
  // noveltyAnalysisの存在とitemsの有無のみで判定（totalPatentsがnullでも表示）
  const hasPhase2Results =
    whitespaceData?.noveltyAnalysis !== null &&
    whitespaceData?.noveltyAnalysis !== undefined &&
    Array.isArray(whitespaceData.noveltyAnalysis.items) &&
    whitespaceData.noveltyAnalysis.items.length > 0;

  const isPhase2Processing =
    !isUser &&
    (isExecutingPhase2 ||
      whitespaceData?.status === PatentWhitespaceStatus.PHASE2_PROCESSING ||
      progress?.phase === "PHASE2_PROCESSING");

  // データ読み込み中判定: statusがCOMPLETEDだが、データがまだない状態
  const isPhase2DataLoading =
    !isUser &&
    whitespaceData?.status === PatentWhitespaceStatus.COMPLETED &&
    !hasPhase2Results;

  // デバッグログ（開発時のみ）
  useEffect(() => {
    if (whitespaceData && !isUser) {
      console.log("[PatentWhitespace Debug] whitespaceData:", whitespaceData);
      console.log("[PatentWhitespace Debug] status:", whitespaceData.status);
      console.log(
        "[PatentWhitespace Debug] similarPatents:",
        whitespaceData.similarPatents
      );
      console.log(
        "[PatentWhitespace Debug] noveltyAnalysis:",
        whitespaceData.noveltyAnalysis
      );
      console.log(
        "[PatentWhitespace Debug] totalPatents:",
        whitespaceData.totalPatents
      );
      console.log(
        "[PatentWhitespace Debug] hasPhase1Results:",
        hasPhase1Results
      );
      console.log(
        "[PatentWhitespace Debug] hasPhase2Results:",
        hasPhase2Results
      );
      console.log(
        "[PatentWhitespace Debug] isPhase2DataLoading:",
        isPhase2DataLoading
      );
      console.log("[PatentWhitespace Debug] hasCompleted:", hasCompleted);
    }
  }, [
    whitespaceData,
    isUser,
    hasPhase1Results,
    hasPhase2Results,
    isPhase2DataLoading,
    hasCompleted,
  ]);

  useEffect(() => {
    if (isUser) {
      const profileImageUrl = localStorage.getItem("userProfileImage");
      setUserProfileImage(profileImageUrl);
    }
  }, [isUser]);

  // noveltyAnalysisRefを常に最新値に保つ（クロージャー問題回避）
  useEffect(() => {
    noveltyAnalysisRef.current = whitespaceData?.noveltyAnalysis;
  }, [whitespaceData?.noveltyAnalysis]);

  // whitespaceDataRefとhasPhase2ResultsRefを常に最新値に保つ（クロージャー問題回避）
  useEffect(() => {
    whitespaceDataRef.current = whitespaceData;
    hasPhase2ResultsRef.current =
      whitespaceData?.noveltyAnalysis !== null &&
      whitespaceData?.noveltyAnalysis !== undefined &&
      Array.isArray(whitespaceData.noveltyAnalysis.items) &&
      whitespaceData.noveltyAnalysis.items.length > 0;
  }, [whitespaceData]);

  // COMPLETED通知を受信したらデータを再取得（リトライロジック付き）
  useEffect(() => {
    // データが既に存在する場合はリトライロジックを実行しない
    if (
      hasCompleted &&
      onDataRefresh &&
      !hasPhase2Results &&
      !noveltyAnalysisRef.current
    ) {
      console.log("[PatentWhitespace] COMPLETED検知、データ再取得開始");

      // リトライカウントをリセット
      retryCountRef.current = 0;
      const maxRetries = 3;
      const retryInterval = 3000; // 3秒間隔（API処理+React更新を確実に待つ）

      const fetchWithRetry = async (): Promise<void> => {
        // データが既に存在する場合は早期リターン（Refから最新値を取得）
        if (
          noveltyAnalysisRef.current ||
          hasPhase2ResultsRef.current ||
          (whitespaceDataRef.current?.noveltyAnalysis !== null &&
            whitespaceDataRef.current?.noveltyAnalysis !== undefined &&
            Array.isArray(whitespaceDataRef.current.noveltyAnalysis.items) &&
            whitespaceDataRef.current.noveltyAnalysis.items.length > 0)
        ) {
          console.log(
            "[PatentWhitespace] データが既に存在するため、リトライをスキップ"
          );
          return;
        }

        console.log(
          `[PatentWhitespace] データ取得試行 ${retryCountRef.current + 1}/${
            maxRetries + 1
          }`
        );

        await onDataRefresh();

        // Promise化して確実な待機を実現
        return new Promise<void>((resolve) => {
          setTimeout(() => {
            // Refから最新値を取得してチェック（クロージャー問題回避）
            const currentNoveltyAnalysis = noveltyAnalysisRef.current;
            const currentHasPhase2Results = hasPhase2ResultsRef.current;
            const currentWhitespaceData = whitespaceDataRef.current;
            const hasData =
              currentNoveltyAnalysis ||
              currentHasPhase2Results ||
              (currentWhitespaceData?.noveltyAnalysis !== null &&
                currentWhitespaceData?.noveltyAnalysis !== undefined &&
                Array.isArray(currentWhitespaceData.noveltyAnalysis.items) &&
                currentWhitespaceData.noveltyAnalysis.items.length > 0);

            if (hasData) {
              // データ取得成功
              console.log("[PatentWhitespace] データ取得成功");
              resolve();
            } else if (retryCountRef.current < maxRetries) {
              // リトライ実行
              retryCountRef.current++;
              console.log(
                `[PatentWhitespace] データ未取得、リトライします (${retryCountRef.current}/${maxRetries})`
              );
              fetchWithRetry().then(resolve);
            } else {
              // 最大リトライ回数到達
              console.warn(
                "[PatentWhitespace] 最大リトライ回数到達、データ取得失敗"
              );
              resolve();
            }
          }, retryInterval);
        });
      };

      // 初回取得（1秒後に開始、DB更新完了を待つ）
      const timer = setTimeout(() => {
        fetchWithRetry();
      }, 1000);

      return () => clearTimeout(timer);
    }
  }, [hasCompleted, onDataRefresh, hasPhase2Results]);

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
        {isPhase1CompletionMessage(message.content) &&
          hasPhase1Results &&
          whitespaceData && (
            <div className="mt-2">
              <PatentWhitespacePhase1ResultTable
                similarPatents={whitespaceData.similarPatents}
                totalCount={whitespaceData.totalCount || 0}
                onExecutePhase2={onExecutePhase2}
                disabled={isExecutingPhase2}
              />
            </div>
          )}
        {isPhase2Processing && !isTimedOut && (
          <div className="mt-2 p-4 bg-blue-50 rounded-lg border border-blue-200">
            <div className="flex items-center gap-2 mb-2">
              <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-blue-600"></div>
              <span className="text-sm font-medium text-blue-900">
                {progress?.message || "新規性評価を実行中..."}
              </span>
            </div>
            {progress && progress.phase === "PHASE2_PROCESSING" ? (
              <>
                <Progress
                  value={progress.progress_percentage}
                  className="h-2"
                />
                <div className="mt-2 text-xs text-blue-700">
                  <div className="flex justify-between">
                    <span>進捗: {progress.progress_percentage}%</span>
                    {progress.batch_info && (
                      <span>
                        バッチ: {progress.batch_info.current_batch} /{" "}
                        {progress.batch_info.batch_count}
                        （処理済み: {progress.batch_info.processed_patents ||
                          0}{" "}
                        / {progress.batch_info.total_patents}件）
                      </span>
                    )}
                  </div>
                </div>
              </>
            ) : (
              <div className="mt-2 h-2 bg-blue-200 rounded-full overflow-hidden">
                <div
                  className="h-full bg-blue-600 animate-pulse"
                  style={{ width: "100%" }}
                ></div>
              </div>
            )}
          </div>
        )}
        {isPhase2Processing && isTimedOut && (
          <div className="mt-2 p-4 bg-red-50 rounded-lg border border-red-200">
            <div className="flex items-start gap-2">
              <svg
                className="h-5 w-5 text-red-600 mt-0.5"
                fill="currentColor"
                viewBox="0 0 20 20"
              >
                <path
                  fillRule="evenodd"
                  d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z"
                  clipRule="evenodd"
                />
              </svg>
              <div>
                <p className="text-sm font-medium text-red-900">
                  処理がタイムアウトしました
                </p>
                <p className="text-xs text-red-700 mt-1">
                  30分以上処理が完了しませんでした。ページを再読み込みするか、サポートにお問い合わせください。
                </p>
              </div>
            </div>
          </div>
        )}
        {isPhase2DataLoading && (
          <div className="mt-2 p-4 bg-yellow-50 rounded-lg border border-yellow-200">
            <div className="flex items-center gap-2">
              <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-yellow-600"></div>
              <span className="text-sm font-medium text-yellow-900">
                データ読み込み中...
              </span>
            </div>
          </div>
        )}

        {/* フェーズ2の結果表示UI */}
        {isPhase2CompletionMessage(message.content) &&
          hasPhase2Results &&
          whitespaceData && (
            <div className="mt-2">
              <PatentWhitespacePhase2ResultTable
                noveltyAnalysis={whitespaceData.noveltyAnalysis}
                totalPatents={whitespaceData.totalPatents || 0}
                highNoveltyCount={whitespaceData.highNoveltyCount || 0}
                lowNoveltyCount={whitespaceData.lowNoveltyCount || 0}
              />
            </div>
          )}
        <div
          className={cn(
            "text-xs text-gray-500",
            isUser ? "text-right" : "text-left"
          )}
        >
          {new Date(message.createdAt).toLocaleTimeString("ja-JP", {
            hour: "2-digit",
            minute: "2-digit",
          })}
        </div>
      </div>
    </div>
  );
};
