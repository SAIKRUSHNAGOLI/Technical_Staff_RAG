import { SERVER_URL } from "@/constants/env";
import { BaseApiCaller } from "./common/baseApi";
import { toast } from "sonner";
import { PatentSearchResult, SearchParameters } from "@/types/entity/PatentWordSearchTask";

/**
 * Patent Word Search進捗情報の型定義
 */
export interface PatentWordSearchProgress {
  threadId: string;
  taskId: string;
  phase: string;
  message: string;
  progressPercentage: number;
  result?: {
    result_count: number;
    results: PatentSearchResult[];
    search_parameters: SearchParameters;
  };
  error?: string;
  timestamp: string;
}

/**
 * SSEメッセージの型定義
 */
export interface PatentWordSearchSSEMessage {
  type: "connected" | "progress" | "error";
  threadId?: string;
  message?: string;
  timestamp?: string;
  data?: PatentWordSearchProgress;
}

/**
 * Patent Word Search APIクライアント
 */
export class PatentWordSearchApi extends BaseApiCaller {
  private constructor() {
    super();
  }

  /**
   * SSE接続を開始して進捗を受信する
   * @param threadId スレッドID
   * @param userId ユーザーID
   * @param onProgress 進捗受信時のコールバック
   * @param onError エラー時のコールバック
   * @param onConnect 接続時のコールバック
   * @returns EventSource
   */
  static async connectSSE(
    threadId: string,
    userId: string,
    onProgress: (progress: PatentWordSearchProgress) => void,
    onError: (error: string) => void,
    onConnect?: () => void
  ): Promise<EventSource> {
    try {
      console.log(`🔌 Patent Word Search SSE接続開始: threadId=${threadId}, userId=${userId}`);

      // まず通常のAPI呼び出しで認証状態を確認
      try {
        const headers = await this.buildHeaders({
          "X-User-Id": userId,
        });

        const testResponse = await fetch(
          `${SERVER_URL}/patent-word-search/${threadId}/progress/history`,
          {
            method: "GET",
            headers,
            ...this.getFetchOptions(),
          }
        );

        console.log(`🔍 認証テスト結果: ${testResponse.status}`);
        if (testResponse.status === 401) {
          throw new Error("認証が失敗しました。再ログインが必要です。");
        }
      } catch (authTestError) {
        console.error("❌ 認証テスト失敗:", authTestError);
        throw authTestError;
      }

      // Fetch APIを使ったSSE接続（Cookieを確実に送信）
      const headers = await this.buildHeaders();

      const response = await fetch(
        `${SERVER_URL}/patent-word-search/${threadId}/progress/stream`,
        {
          method: "GET",
          headers,
          ...this.getFetchOptions(),
        }
      );

      if (!response.ok) {
        throw new Error(
          `SSE接続失敗: ${response.status} ${response.statusText}`
        );
      }

      if (!response.body) {
        throw new Error("SSE接続失敗: レスポンスボディが空です");
      }

      console.log("✅ Fetch APIでSSE接続成功");
      onConnect?.();

      // ReadableStreamを読み取ってSSEメッセージを処理
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      const processStream = async () => {
        try {
          while (true) {
            const { done, value } = await reader.read();

            if (done) {
              console.log("SSE接続が終了しました");
              break;
            }

            buffer += decoder.decode(value, { stream: true });
            const lines = buffer.split("\n");
            buffer = lines.pop() || ""; // 最後の不完全な行をバッファに保持

            for (const line of lines) {
              if (line.startsWith("data: ")) {
                try {
                  const data = line.slice(6); // "data: "を除去
                  const message: PatentWordSearchSSEMessage = JSON.parse(data);

                  if (message.type === "connected") {
                    console.log("SSE接続確認:", message.message);
                  } else if (message.type === "progress" && message.data) {
                    onProgress(message.data);
                  } else if (message.type === "error") {
                    onError(message.message || "不明なエラーが発生しました");
                  }
                } catch (parseError) {
                  console.error("SSEメッセージ解析エラー:", parseError);
                }
              }
            }
          }
        } catch (streamError) {
          console.error("❌ SSEストリーム読み取りエラー:", streamError);
          onError("SSE接続でエラーが発生しました");
        }
      };

      processStream();

      // EventSourceインターフェースに合わせるためのダミーオブジェクト
      const dummyEventSource = {
        close: () => {
          reader.cancel();
          console.log("SSE接続を閉じました");
        },
        readyState: 1, // OPEN状態
        addEventListener: () => {},
        removeEventListener: () => {},
        dispatchEvent: () => false,
        onopen: null,
        onmessage: null,
        onerror: null,
        url: `${SERVER_URL}/patent-word-search/${threadId}/progress/stream`,
        withCredentials: false,
        CONNECTING: 0,
        OPEN: 1,
        CLOSED: 2,
      } as EventSource;

      return dummyEventSource;
    } catch (error) {
      const errorMessage =
        error instanceof Error ? error.message : "SSE接続に失敗しました";
      console.error("❌ SSE接続例外:", error);
      toast.error(errorMessage);
      throw error;
    }
  }

  /**
   * 進捗履歴を取得する
   * @param threadId スレッドID
   * @param userId ユーザーID
   * @returns 進捗履歴
   */
  static async getProgressHistory(
    threadId: string,
    userId: string
  ): Promise<PatentWordSearchProgress[]> {
    try {
      const headers = await this.buildHeaders({
        "X-User-Id": userId,
      });

      const response = await fetch(
        `${SERVER_URL}/patent-word-search/${threadId}/progress/history`,
        {
          method: "GET",
          headers,
          ...this.getFetchOptions(),
        }
      );

      const resJson = await this.handleApiResponse<{
        history: PatentWordSearchProgress[];
      }>(response);

      return resJson.history;
    } catch (error) {
      const errorMessage =
        error instanceof Error ? error.message : "進捗履歴取得に失敗しました";
      toast.error(errorMessage);
      throw error;
    }
  }

  /**
   * 進捗をクリアする
   * @param threadId スレッドID
   * @param userId ユーザーID
   */
  static async clearProgress(threadId: string, userId: string): Promise<void> {
    try {
      const headers = await this.buildHeaders({
        "X-User-Id": userId,
      });

      const response = await fetch(
        `${SERVER_URL}/patent-word-search/${threadId}/progress`,
        {
          method: "DELETE",
          headers,
          ...this.getFetchOptions(),
        }
      );

      await this.handleApiResponse<{ status: string }>(response);
    } catch (error) {
      const errorMessage =
        error instanceof Error ? error.message : "進捗クリアに失敗しました";
      toast.error(errorMessage);
      throw error;
    }
  }

  /**
   * 特許ワード検索タスク一覧を取得する
   * @param threadId スレッドID
   * @param userId ユーザーID
   * @returns タスク一覧
   */
  static async getPatentWordSearchTasks(
    threadId: string,
    userId: string
  ): Promise<{
    threadId: string;
    tasks: unknown[];
  }> {
    try {
      const headers = await this.buildHeaders({
        "X-User-Id": userId,
      });

      const response = await fetch(
        `${SERVER_URL}/patent-word-search/${threadId}/tasks`,
        {
          method: "GET",
          headers,
          ...this.getFetchOptions(),
        }
      );

      return await this.handleApiResponse<{
        threadId: string;
        tasks: unknown[];
      }>(response);
    } catch (error) {
      console.error("特許ワード検索タスク取得エラー:", error);
      throw error;
    }
  }
}
