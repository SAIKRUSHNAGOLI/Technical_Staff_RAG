import { useState, useEffect, useRef, useCallback } from "react";
import {
  PatentWordSearchApi,
  PatentWordSearchProgress,
} from "@/apis/patentWordSearchApi";
import { AgentApi } from "@/apis/agentApi";
import { AIAgentType } from "@/types/enum/AIAgentType";
import { User } from "@/types/entity/User";
import { toast } from "sonner";
import {
  PatentSearchResult,
  SearchParameters,
} from "@/types/entity/PatentWordSearchTask";

interface UsePatentWordSearchProps {
  user: User;
  threadId?: string;
  onMessageUpdate?: () => void; // メッセージ更新時のコールバック
}

/**
 * Patent Word Search フック
 *
 * 特許ワード検索のSSE接続、進捗管理、ヒアリング対話を管理
 */
export const usePatentWordSearch = ({
  user,
  threadId,
  onMessageUpdate,
}: UsePatentWordSearchProps) => {
  const [progress, setProgress] = useState<PatentWordSearchProgress[]>([]);
  const [isExecuting, setIsExecuting] = useState(false);
  const [isConnected, setIsConnected] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [taskId, setTaskId] = useState<string | null>(null);

  // タスク一覧
  const [tasks, setTasks] = useState<unknown[]>([]);

  // 検索結果（後方互換性のため残すが、tasksから取得すべき）
  const [searchResults, setSearchResults] = useState<PatentSearchResult[]>([]);
  const [searchParameters, setSearchParameters] =
    useState<SearchParameters | null>(null);
  const [resultCount, setResultCount] = useState<number>(0);

  // ヒアリング対話関連の状態
  const [isHearingPhase, setIsHearingPhase] = useState(false);
  const [waitingForUserInput, setWaitingForUserInput] = useState(false);

  const eventSourceRef = useRef<EventSource | null>(null);
  const connectSSERef = useRef<(() => Promise<void>) | null>(null);

  /**
   * Patent Word Search実行を開始（統合API使用 - ヒアリング方式）
   */
  const executePatentWordSearch = async (userMessage: string) => {
    if (!threadId) {
      toast.error("スレッドが選択されていません");
      return;
    }

    try {
      setIsExecuting(true);
      setError(null);
      setProgress([]);
      setSearchResults([]);
      setSearchParameters(null);
      setResultCount(0);
      setIsHearingPhase(true); // 最初はヒアリング段階
      setWaitingForUserInput(false);

      // SSE接続を開始
      await connectSSE();

      // 統合APIでPatent Word Search実行を開始
      const result = await AgentApi.sendMessageWithAgent({
        threadId,
        userId: user.userId,
        content: userMessage,
        agentType: AIAgentType.PATENT_WORD_SEARCH,
      });

      setTaskId(result.taskId || null);

      // メッセージリストを更新（初回ユーザーメッセージが追加されたため）
      if (onMessageUpdate) {
        onMessageUpdate();
      }

      toast.success("特許ワード検索を開始しました");
    } catch (error) {
      console.error("Patent Word Search実行エラー:", error);
      setError(error instanceof Error ? error.message : "実行に失敗しました");
      setIsExecuting(false);
      setIsHearingPhase(false);
    }
  };

  /**
   * Patent Word Search直接検索を実行（統合API使用 - 直接検索方式）
   * カラム別キーワード指定による検索
   */
  const executePatentWordSearchDirect = async (
    keywordColumnMappings: import("@/types/entity/PatentWordSearchTask").KeywordColumnMapping[],
    keywordMatchMode: "AND" | "OR"
  ) => {
    if (!threadId) {
      toast.error("スレッドが選択されていません");
      return;
    }

    try {
      setIsExecuting(true);
      setError(null);
      setProgress([]);
      setSearchResults([]);
      setSearchParameters(null);
      setResultCount(0);
      setIsHearingPhase(false); // 直接検索ではヒアリング段階なし
      setWaitingForUserInput(false);

      // SSE接続を開始
      await connectSSE();

      // 統合APIで直接検索を実行
      const result = await AgentApi.sendMessageWithAgent({
        threadId,
        userId: user.userId,
        content: "特許ワード検索", // ダミーメッセージ
        agentType: AIAgentType.PATENT_WORD_SEARCH,
        agentOptions: {
          keywordColumnMappings,
          keywordMatchMode,
        },
      });

      setTaskId(result.taskId || null);

      // メッセージリストを更新
      if (onMessageUpdate) {
        onMessageUpdate();
      }

      toast.success("特許ワード検索を開始しました");
    } catch (error) {
      console.error("Patent Word Search直接検索エラー:", error);
      setError(error instanceof Error ? error.message : "検索に失敗しました");
      setIsExecuting(false);
      setIsHearingPhase(false);
    }
  };

  /**
   * SSE接続を開始
   */
  const connectSSE = useCallback(async () => {
    if (!threadId) return;

    try {
      // 既存の接続があれば閉じる
      if (eventSourceRef.current) {
        eventSourceRef.current.close();
      }

      const eventSource = await PatentWordSearchApi.connectSSE(
        threadId,
        user.userId,
        (progressData) => {
          setProgress((prev) => [...prev, progressData]);

          // ヒアリング段階の処理
          if (progressData.phase === "hearing") {
            setIsHearingPhase(true);
            setWaitingForUserInput(true);

            // ヒアリングAI応答がMessageテーブルに保存されるため、メッセージリストを更新
            if (progressData.message && onMessageUpdate) {
              // DBへの保存完了を待つため、1秒遅延させて確実に更新
              setTimeout(() => {
                onMessageUpdate();
              }, 1000);
            }
          }

          // 検索中の処理
          if (progressData.phase === "searching") {
            setIsHearingPhase(false);
            setWaitingForUserInput(false);
          }

          // 完了時の処理
          if (progressData.phase === "completed" && progressData.result) {
            setIsExecuting(false);
            setIsHearingPhase(false);
            setWaitingForUserInput(false);

            // 検索結果を保存
            setSearchResults(progressData.result.results || []);
            setSearchParameters(progressData.result.search_parameters);
            setResultCount(progressData.result.result_count || 0);

            toast.success(
              `検索が完了しました（${progressData.result.result_count}件）`
            );

            // メッセージリストを更新
            if (onMessageUpdate) {
              setTimeout(() => {
                onMessageUpdate();
              }, 500);
            }
          }

          // エラー時の処理
          if (progressData.phase === "error") {
            setIsExecuting(false);
            setIsHearingPhase(false);
            setWaitingForUserInput(false);
            setError(progressData.error || "検索中にエラーが発生しました");
          }
        },
        (errorMessage) => {
          setError(errorMessage);
          setIsExecuting(false);
          setIsHearingPhase(false);
          toast.error(errorMessage);
        },
        () => {
          setIsConnected(true);
        }
      );

      eventSourceRef.current = eventSource;
    } catch (error) {
      console.error("SSE接続エラー:", error);
      setError(
        error instanceof Error ? error.message : "SSE接続に失敗しました"
      );
    }
  }, [threadId, user.userId, onMessageUpdate]);

  /**
   * connectSSEの最新参照をRefに保存
   */
  useEffect(() => {
    connectSSERef.current = connectSSE;
  }, [connectSSE]);

  /**
   * SSE接続を切断
   */
  const disconnectSSE = () => {
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
      eventSourceRef.current = null;
      setIsConnected(false);
    }
  };

  /**
   * 進捗履歴を取得
   */
  const loadProgressHistory = useCallback(async () => {
    if (!threadId) return;

    try {
      const history = await PatentWordSearchApi.getProgressHistory(
        threadId,
        user.userId
      );
      setProgress(history);

      // 進捗履歴がある場合、完了した検索結果を復元
      if (history && history.length > 0) {
        const completedProgress = history.find(
          (item) => item.phase === "completed" && item.result
        );

        if (completedProgress && completedProgress.result) {
          setSearchResults(completedProgress.result.results || []);
          setSearchParameters(completedProgress.result.search_parameters);
          setResultCount(completedProgress.result.result_count || 0);
          setTaskId(completedProgress.taskId);
        }

        // 完了していないタスクがある場合のみSSE接続を開始
        const hasActiveTask = history.some(
          (item) => item.phase !== "completed" && item.phase !== "error"
        );
        if (hasActiveTask && connectSSERef.current) {
          connectSSERef.current();
          setIsExecuting(true);

          // ヒアリング段階かどうかを判定
          const latestHearingProgress = history
            .slice()
            .reverse()
            .find((item) => item.phase === "hearing");

          if (latestHearingProgress) {
            setIsHearingPhase(true);
            setWaitingForUserInput(true);
          }
        }
      }
    } catch (error) {
      console.error("進捗履歴取得エラー:", error);
    }
  }, [threadId, user.userId]);

  /**
   * ヒアリングAI Agentとの対話を送信（統合API使用）
   */
  const sendHearingMessage = async (message: string) => {
    if (!threadId || !taskId) {
      toast.error("タスクIDまたはスレッドIDが見つかりません");
      return;
    }

    try {
      setWaitingForUserInput(false);

      // 統合APIでヒアリング対話を送信
      // relatedTaskIdを指定することで、既存タスクの継続として処理される
      await AgentApi.sendMessageWithAgent({
        threadId,
        userId: user.userId,
        content: message,
        agentType: AIAgentType.PATENT_WORD_SEARCH,
        agentOptions: {
          relatedTaskId: taskId,
        },
      });

      // メッセージリストを更新（ユーザーメッセージとAI応答が追加されたため）
      if (onMessageUpdate) {
        onMessageUpdate();
      }

      // AI応答がある場合は、ヒアリング継続中とみなす
      // SSE経由で応答を受信するまで待機
      setWaitingForUserInput(true);
    } catch (error) {
      console.error("ヒアリング対話エラー:", error);
      toast.error("ヒアリング対話に失敗しました");
      setWaitingForUserInput(true);
    }
  };

  /**
   * タスク一覧を取得
   */
  const fetchTasks = useCallback(async () => {
    if (!threadId) return;

    try {
      const response = await PatentWordSearchApi.getPatentWordSearchTasks(
        threadId,
        user.userId
      );
      setTasks(response.tasks);
    } catch (error) {
      console.error("タスク取得エラー:", error);
    }
  }, [threadId, user.userId]);

  /**
   * 進捗をクリア
   */
  const clearProgress = async () => {
    if (!threadId) return;

    try {
      await PatentWordSearchApi.clearProgress(threadId, user.userId);
      setProgress([]);
      setError(null);
      setTaskId(null);
      setSearchResults([]);
      setSearchParameters(null);
      setResultCount(0);
      setIsHearingPhase(false);
      setWaitingForUserInput(false);
      toast.success("進捗をクリアしました");
    } catch (error) {
      console.error("進捗クリアエラー:", error);
    }
  };

  /**
   * スレッドが変更された時の処理
   */
  useEffect(() => {
    if (threadId) {
      // 既存の接続を切断
      disconnectSSE();

      // 進捗履歴を読み込み
      loadProgressHistory();
    }

    return () => {
      disconnectSSE();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [threadId]);

  /**
   * コンポーネントアンマウント時の処理
   */
  useEffect(() => {
    return () => {
      disconnectSSE();
    };
  }, []);

  return {
    progress,
    isExecuting,
    isConnected,
    error,
    taskId,
    tasks,
    fetchTasks,
    searchResults,
    searchParameters,
    resultCount,
    executePatentWordSearch,
    executePatentWordSearchDirect, // 直接検索関数を追加
    connectSSE,
    disconnectSSE,
    loadProgressHistory,
    clearProgress,
    // ヒアリング対話関連
    isHearingPhase,
    waitingForUserInput,
    sendHearingMessage,
  };
};
