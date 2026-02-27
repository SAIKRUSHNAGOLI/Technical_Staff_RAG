import { useState, useEffect, useRef, useCallback } from "react";
import { SERVER_URL } from "@/constants/env";

/**
 * Keyword Clearance進捗情報の型
 */
export interface KeywordClearanceProgress {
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
    total_patents?: number;
    match_count?: number;
    uncertain_count?: number;
    mismatch_count?: number;
  };
  error?: string;
  timestamp?: string;
}

/**
 * Keyword Clearance進捗表示用カスタムフック
 *
 * SSE（Server-Sent Events）でリアルタイムに進捗を受信
 *
 * @param threadId - スレッドID
 * @param currentStatus - 現在のタスクステータス（DB状態）
 */
export const useKeywordClearanceProgress = (
  threadId?: string,
  currentStatus?: "PROCESSING" | "COMPLETED" | "ERROR"
) => {
  const [progress, setProgress] = useState<KeywordClearanceProgress | null>(
    null
  );
  const [progressHistory, setProgressHistory] = useState<
    KeywordClearanceProgress[]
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
        `${SERVER_URL}/keyword-clearance/${threadId}/progress/stream`
      );

      eventSource.onopen = () => {
        console.log(`[SSE Keyword Clearance] 接続確立: ${threadId}`);
        setIsConnected(true);
      };

      eventSource.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);

          if (data.type === "connected") {
            console.log(`[SSE Keyword Clearance] 接続メッセージ受信:`, data);
          } else if (data.type === "progress") {
            console.log(`[SSE Keyword Clearance] 進捗受信:`, data.data);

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
                  `[SSE Keyword Clearance] 古い進捗を無視: current_batch=${currentBatch}, max=${maxCurrentBatchRef.current}`
                );
              }
            } else {
              // COMPLETEDやERRORなどの進捗は常に更新
              setProgress(data.data);
              setProgressHistory((prev) => [...prev, data.data]);

              // COMPLETEDの場合、フラグを立てる
              if (data.data.phase === "COMPLETED") {
                setHasCompleted(true);
              }
            }
          }
        } catch (parseError) {
          console.error(
            `[SSE Keyword Clearance] JSONパースエラー:`,
            parseError
          );
        }
      };

      eventSource.onerror = (error) => {
        console.error(`[SSE Keyword Clearance] エラー:`, error);
        setIsConnected(false);

        // 自動リトライ（3秒後）
        setTimeout(() => {
          if (eventSourceRef.current) {
            eventSourceRef.current.close();
            eventSourceRef.current = null;
            connect();
          }
        }, 3000);
      };

      eventSourceRef.current = eventSource;
    } catch (error) {
      console.error(
        `[SSE Keyword Clearance] EventSource作成エラー:`,
        error
      );
      setIsConnected(false);
    }
  }, [threadId]);

  /**
   * SSE接続を切断
   */
  const disconnect = useCallback(() => {
    if (eventSourceRef.current) {
      console.log(`[SSE Keyword Clearance] 接続切断: ${threadId}`);
      eventSourceRef.current.close();
      eventSourceRef.current = null;
      setIsConnected(false);
    }
  }, [threadId]);

  /**
   * threadIdが変更されたとき、既存の接続を切断して再接続
   */
  useEffect(() => {
    if (!threadId) {
      disconnect();
      return;
    }

    // DB上のステータスがCOMPLETEDまたはERRORの場合は接続しない
    if (currentStatus === "COMPLETED" || currentStatus === "ERROR") {
      console.log(
        `[SSE Keyword Clearance] すでに完了/エラー状態のため接続しない: ${currentStatus}`
      );
      setHasCompleted(currentStatus === "COMPLETED");
      return;
    }

    // すでに完了している場合は再接続しない
    if (hasCompleted) {
      console.log(
        `[SSE Keyword Clearance] すでに完了しているため再接続しない`
      );
      return;
    }

    connect();

    return () => {
      disconnect();
    };
  }, [threadId, currentStatus, hasCompleted, connect, disconnect]);

  return {
    progress,
    progressHistory,
    isConnected,
    hasCompleted,
    connect,
    disconnect,
  };
};
