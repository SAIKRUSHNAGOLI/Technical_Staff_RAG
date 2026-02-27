import { SERVER_URL } from "@/constants/env";
import { ThreadRes, ThreadListRes } from "@/types/res/thread/ThreadRes";
import { MessageResList } from "@/types/res/message/MessageRes";
import { BaseApiCaller } from "./common/baseApi";
import { toast } from "sonner";

/**
 * Thread APIクライアント
 */
export class ThreadApi extends BaseApiCaller {
  private constructor() {
    super();
  }

  /**
   * スレッド一覧を取得する
   * @param userId ユーザーID
   * @returns スレッド一覧
   */
  static async getThreads(userId: string): Promise<ThreadListRes> {
    try {
      const headers = await this.buildHeaders({
        "X-User-Id": userId,
      });

      const response = await fetch(`${SERVER_URL}/threads`, {
        method: "GET",
        headers,
        ...this.getFetchOptions(),
      });

      const resJson = await this.handleApiResponse<ThreadListRes>(response);

      return resJson;
    } catch (error) {
      const errorMessage =
        error instanceof Error
          ? error.message
          : "スレッド一覧の取得に失敗しました";
      toast.error(errorMessage);
      throw error;
    }
  }

  /**
   * 新しいスレッドを作成する
   * @param userId ユーザーID
   * @param mode AIエージェントモード（任意）
   * @param defaultAgentType デフォルトAIエージェント（任意）
   * @returns 作成されたスレッド
   */
  static async createThread(
    userId: string,
    mode?: string,
    defaultAgentType?: string
  ): Promise<ThreadRes> {
    try {
      const headers = await this.buildHeaders({
        "X-User-Id": userId,
      });

      const response = await fetch(`${SERVER_URL}/threads`, {
        method: "POST",
        headers,
        body: JSON.stringify({ mode, defaultAgentType }),
        ...this.getFetchOptions(),
      });

      const resJson = await this.handleApiResponse<ThreadRes>(response);

      return resJson;
    } catch (error) {
      const errorMessage =
        error instanceof Error ? error.message : "スレッドの作成に失敗しました";
      toast.error(errorMessage);
      throw error;
    }
  }

  /**
   * スレッド詳細を取得する
   * @param threadId スレッドID
   * @param userId ユーザーID
   * @returns スレッド詳細
   */
  static async getThread(threadId: string, userId: string): Promise<ThreadRes> {
    try {
      const headers = await this.buildHeaders({
        "X-User-Id": userId,
      });

      const response = await fetch(`${SERVER_URL}/threads/${threadId}`, {
        method: "GET",
        headers,
        ...this.getFetchOptions(),
      });

      const resJson = await this.handleApiResponse<ThreadRes>(response);

      return resJson;
    } catch (error) {
      const errorMessage =
        error instanceof Error ? error.message : "スレッドの取得に失敗しました";
      toast.error(errorMessage);
      throw error;
    }
  }

  /**
   * スレッド内のメッセージ一覧を取得する
   * @param threadId スレッドID
   * @param userId ユーザーID
   * @returns メッセージ一覧
   */
  static async getMessages(
    threadId: string,
    userId: string
  ): Promise<MessageResList> {
    try {
      const headers = await this.buildHeaders({
        "X-User-Id": userId,
      });

      const response = await fetch(
        `${SERVER_URL}/threads/${threadId}/messages`,
        {
          method: "GET",
          headers,
          ...this.getFetchOptions(),
        }
      );

      const resJson = await this.handleApiResponse<MessageResList>(response);

      return resJson;
    } catch (error) {
      const errorMessage =
        error instanceof Error
          ? error.message
          : "メッセージの取得に失敗しました";
      toast.error(errorMessage);
      throw error;
    }
  }

  /**
   * スレッドのタイトルを更新する
   * @param threadId スレッドID
   * @param userId ユーザーID
   * @param title 新しいタイトル
   * @returns 更新されたスレッド
   */
  static async updateThreadTitle(
    threadId: string,
    userId: string,
    title: string
  ): Promise<ThreadRes> {
    try {
      const headers = await this.buildHeaders({
        "X-User-Id": userId,
      });

      const response = await fetch(`${SERVER_URL}/threads/${threadId}`, {
        method: "PATCH",
        headers,
        body: JSON.stringify({ title }),
        ...this.getFetchOptions(),
      });

      const resJson = await this.handleApiResponse<ThreadRes>(response);

      return resJson;
    } catch (error) {
      const errorMessage =
        error instanceof Error
          ? error.message
          : "スレッドタイトルの更新に失敗しました";
      toast.error(errorMessage);
      throw error;
    }
  }

  /**
   * スレッドを削除する
   * @param threadId スレッドID
   * @param userId ユーザーID
   * @returns 削除結果
   */
  static async deleteThread(threadId: string, userId: string): Promise<void> {
    try {
      const headers = await this.buildHeaders({
        "X-User-Id": userId,
      });

      const response = await fetch(`${SERVER_URL}/threads/${threadId}`, {
        method: "DELETE",
        headers,
        ...this.getFetchOptions(),
      });

      const resJson = await this.handleApiResponse<void>(response);

      return resJson;
    } catch (error) {
      const errorMessage =
        error instanceof Error ? error.message : "スレッドの削除に失敗しました";
      toast.error(errorMessage);
      throw error;
    }
  }
}
