import { useState, useEffect, useRef, useCallback } from "react";
import { SERVER_URL } from "@/constants/env";

/**
 * Patent Clearance進捗情報の型
 */
export interface PatentClearanceProgress {
  taskId: string;
  phase: "PROCESSING" | "COMPLETED" | "ERROR";
  message: string;
  progress_percentage: number;
  batch_info?: {
    total_patents: number;
    batch_size: number;
    batch_count: number;
    current_batch: number;
    processed_patents?: number;
    error?: string;
  };
  result?: {
    analysisResults?: unknown;
    totalPatents?: number;
    highRiskCount?: number;
  };
  error?: string;
  timestamp?: string;
}

/**
 * Patent Clearance進捗表示用カスタムフック
 *
 * SSE（Server-Sent Events）でリアルタイムに進捗を受信
 *
 * @param threadId - スレッドID
 * @param currentStatus - 現在のタスクステータス（DB状態）
 */
export const usePatentClearanceProgress = (
  threadId?: string,
  currentStatus?: "PROCESSING" | "COMPLETED" | "ERROR"
) => {
  const [progress, setProgress] = useState<PatentClearanceProgress | null>(
    null
  );
  const [progressHistory, setProgressHistory] = useState<
    PatentClearanceProgress[]
  >([]);
  const [isConnected, setIsConnected] = useState(false);
  const [hasCompleted, setHasCompleted] = useState(false); // COMPLETED状態を永続化
  const eventSourceRef = useRef<EventSource | null>(null);
  const maxCurrentBatchRef = useRef<number>(0); // 進捗の最大値を追跡（古い進捗を無視）

  /**
   * SSE接続を開始
   */
  const connect = useCallback(() => {
    if (!threadId) {
      return; // threadIdが存在しない場合は接続しない
    }

    if (eventSourceRef.current) {
      return; // 既に接続されている
    }

    try {
      const eventSource = new EventSource(
        `${SERVER_URL}/patent-clearance/${threadId}/progress/stream`
      );

      eventSource.onopen = () => {
        console.log(`[SSE] 接続確立: ${threadId}`);
        setIsConnected(true);
      };

      eventSource.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);

          if (data.type === "connected") {
            console.log(`[SSE] 接続メッセージ受信:`, data);
          } else if (data.type === "progress") {
            console.log(`[SSE] 進捗受信:`, data.data);

            // バッチ処理の進捗の場合、current_batchの最大値を追跡して古い進捗を無視
            if (data.data.phase === "PROCESSING" && data.data.batch_info) {
              const currentBatch = data.data.batch_info.current_batch || 0;

              // 古い進捗情報（current_batchが前の値より小さい）を無視
              if (currentBatch >= maxCurrentBatchRef.current) {
                maxCurrentBatchRef.current = currentBatch;
                setProgress(data.data);
                setProgressHistory((prev) => [...prev, data.data]);
              } else {
                console.log(
                  `[SSE] 古い進捗を無視: current_batch=${currentBatch}, max=${maxCurrentBatchRef.current}`
                );
              }
            } else {
              // COMPLETEDやERRORなどの進捗は常に更新
              setProgress(data.data);
              setProgressHistory((prev) => [...prev, data.data]);

              // COMPLETEDフラグを一度立てたら永続化
              if (data.data.phase === "COMPLETED") {
                console.log("[SSE] COMPLETED検知 - hasCompletedフラグを設定");
                setHasCompleted(true);
              }

              // 処理完了時は最大値をリセット
              if (data.data.phase !== "PROCESSING") {
                maxCurrentBatchRef.current = 0;
              }
            }
          }
        } catch (error) {
          console.error("[SSE] メッセージパースエラー:", error);
        }
      };

      eventSource.onerror = (error) => {
        console.error("[SSE] 接続エラー:", error);
        setIsConnected(false);
        eventSource.close();
        eventSourceRef.current = null;
      };

      eventSourceRef.current = eventSource;
    } catch (error) {
      console.error("[SSE] 接続失敗:", error);
      setIsConnected(false);
    }
  }, [threadId]);

  /**
   * SSE接続を切断
   */
  const disconnect = useCallback(() => {
    if (eventSourceRef.current) {
      console.log(`[SSE] 接続切断: ${threadId}`);
      eventSourceRef.current.close();
      eventSourceRef.current = null;
      setIsConnected(false);
    }
  }, [threadId]);

  /**
   * 進捗をクリア
   */
  const clearProgress = useCallback(() => {
    setProgress(null);
    setProgressHistory([]);
    setHasCompleted(false); // COMPLETEDフラグもリセット
    maxCurrentBatchRef.current = 0; // 最大値もリセット
  }, []);

  /**
   * コンポーネントマウント時にSSE接続を開始
   * アンマウント時に切断
   * threadIdが変更されたときのみ再接続
   */
  useEffect(() => {
    if (!threadId) return;

    connect();

    return () => {
      disconnect();
    };
  }, [threadId, connect, disconnect]);

  /**
   * DB状態（currentStatus）を監視してhasCompletedを更新
   * SSE接続が間に合わない場合や、ページリロード時にも対応
   */
  useEffect(() => {
    if (currentStatus === "COMPLETED") {
      console.log(
        "[usePatentClearanceProgress] DB status COMPLETED検知 - hasCompletedフラグを設定"
      );
      setHasCompleted(true);
    }
  }, [currentStatus]);

  return {
    progress,
    progressHistory,
    isConnected,
    hasCompleted, // COMPLETEDフラグを返す
    connect,
    disconnect,
    clearProgress,
  };
};
