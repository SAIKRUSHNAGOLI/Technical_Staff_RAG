import { useEffect, useState, useRef } from "react";
import { SERVER_URL } from "@/constants/env";

/**
 * Patent Whitespace V2進捗情報の型
 */
export interface PatentWhitespaceV2Progress {
  taskId: string;
  phase:
    | "STEP1_SEARCHING"
    | "STEP1_COMPLETED"
    | "STEP2_PROCESSING"
    | "STEP2_COMPLETED"
    | "ERROR";
  message: string;
  progress?: number;
  batch_info?: {
    total_patents: number;
    batch_size: number;
    batch_count: number;
    current_batch: number;
    processed_patents?: number;
    error?: string;
  };
  result?: unknown;
  error?: string;
  timestamp?: string;
}

/**
 * 特許ホワイトスペース探索 Ver.2 の進捗管理フック
 */
export const usePatentWhitespaceV2Progress = (
  threadId?: string,
  onMessageUpdate?: () => void
) => {
  const [progress, setProgress] = useState<PatentWhitespaceV2Progress | null>(
    null
  );
  const [progressHistory, setProgressHistory] = useState<
    PatentWhitespaceV2Progress[]
  >([]);
  const [isConnected, setIsConnected] = useState(false);
  const eventSourceRef = useRef<EventSource | null>(null);
  const onMessageUpdateRef = useRef(onMessageUpdate);

  // onMessageUpdateRefを常に最新値に保つ
  useEffect(() => {
    onMessageUpdateRef.current = onMessageUpdate;
  }, [onMessageUpdate]);

  useEffect(() => {
    if (!threadId) {
      return;
    }

    if (eventSourceRef.current) {
      return; // 既に接続されている
    }

    try {
      const eventSource = new EventSource(
        `${SERVER_URL}/patent-whitespace-v2/${threadId}/progress/stream`
      );

      eventSource.onopen = () => {
        console.log(`[SSE V2] 接続確立: ${threadId}`);
        setIsConnected(true);
      };

      eventSource.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);

          if (data.type === "connected") {
            console.log(`[SSE V2] 接続メッセージ受信:`, data);
          } else if (data.type === "progress") {
            console.log(`[SSE V2] 進捗受信:`, data.data);
            const progressData = data.data as PatentWhitespaceV2Progress;
            setProgress(progressData);
            setProgressHistory((prev) => [...prev, progressData]);

            // Step2完了時にメッセージリストを更新
            if (
              progressData.phase === "STEP2_COMPLETED" &&
              onMessageUpdateRef.current
            ) {
              console.log("[SSE V2] Step2完了を検知、メッセージリストを更新");
              // DBへの保存完了を待つため、メッセージ作成完了まで待機（2秒）
              setTimeout(() => {
                onMessageUpdateRef.current?.();
              }, 2000);
            }
          }
        } catch (error) {
          console.error("[SSE V2] メッセージパースエラー:", error);
        }
      };

      eventSource.onerror = (error) => {
        console.error("[SSE V2] 接続エラー:", error);
        setIsConnected(false);
        eventSource.close();
        eventSourceRef.current = null;
      };

      eventSourceRef.current = eventSource;
    } catch (error) {
      console.error("[SSE V2] 接続失敗:", error);
      setIsConnected(false);
    }

    return () => {
      if (eventSourceRef.current) {
        console.log(`[SSE V2] 接続切断: ${threadId}`);
        eventSourceRef.current.close();
        eventSourceRef.current = null;
        setIsConnected(false);
      }
    };
  }, [threadId]);

  return {
    progress,
    progressHistory,
    isConnected,
  };
};
