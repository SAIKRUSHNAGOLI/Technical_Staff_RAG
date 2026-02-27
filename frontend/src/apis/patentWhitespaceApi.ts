import { SERVER_URL } from "@/constants/env";
import { BaseApiCaller } from "@/apis/common/baseApi";
import type {
  GetPatentWhitespaceTaskResponse,
  GetPatentWhitespaceTasksResponse,
  GetPatentWhitespaceDetailResponse,
} from "@/types/entity/PatentWhitespaceTask";
import { toast } from "sonner";

/**
 * 特許ホワイトスペース探索APIクライアント
 */
export class PatentWhitespaceApi extends BaseApiCaller {
  private constructor() {
    super();
  }

  /**
   * 特許ホワイトスペースタスクを取得する（タスクID指定）
   */
  static async getPatentWhitespaceTask(
    taskId: string,
    userId: string
  ): Promise<GetPatentWhitespaceTaskResponse> {
    try {
      const headers = await this.buildHeaders({
        "X-User-Id": userId,
      });

      const response = await fetch(
        `${SERVER_URL}/patent-whitespace/task/${taskId}`,
        {
          method: "GET",
          headers,
          ...this.getFetchOptions(),
        }
      );

      const resJson =
        await this.handleApiResponse<GetPatentWhitespaceTaskResponse>(
          response
        );

      return resJson;
    } catch (error) {
      const errorMessage =
        error instanceof Error
          ? error.message
          : "特許ホワイトスペースタスクの取得に失敗しました";
      toast.error(errorMessage);
      throw error;
    }
  }

  /**
   * スレッドの特許ホワイトスペースタスク一覧を取得する
   */
  static async getPatentWhitespaceTasks(
    threadId: string,
    userId: string
  ): Promise<GetPatentWhitespaceTasksResponse> {
    try {
      const headers = await this.buildHeaders({
        "X-User-Id": userId,
      });

      const response = await fetch(
        `${SERVER_URL}/patent-whitespace/${threadId}/tasks`,
        {
          method: "GET",
          headers,
          ...this.getFetchOptions(),
        }
      );

      const resJson =
        await this.handleApiResponse<GetPatentWhitespaceTasksResponse>(
          response
        );

      return resJson;
    } catch (error) {
      const errorMessage =
        error instanceof Error
          ? error.message
          : "特許ホワイトスペースタスクの取得に失敗しました";
      toast.error(errorMessage);
      throw error;
    }
  }

  /**
   * 特許ホワイトスペースタスクの詳細情報を取得する（comparisonId指定）
   */
  static async getPatentWhitespaceDetailByComparisonId(
    comparisonId: string,
    userId: string
  ): Promise<GetPatentWhitespaceDetailResponse> {
    try {
      const headers = await this.buildHeaders({
        "X-User-Id": userId,
      });

      const response = await fetch(
        `${SERVER_URL}/patent-whitespace/details/comparison/${comparisonId}`,
        {
          method: "GET",
          headers,
          ...this.getFetchOptions(),
        }
      );

      const resJson =
        await this.handleApiResponse<GetPatentWhitespaceDetailResponse>(
          response
        );

      return resJson;
    } catch (error) {
      const errorMessage =
        error instanceof Error
          ? error.message
          : "特許ホワイトスペース詳細情報の取得に失敗しました";
      toast.error(errorMessage);
      throw error;
    }
  }

  /**
   * Phase 2（新規性評価）を実行する
   */
  static async executePhase2(
    threadId: string,
    userId: string,
    relatedTaskId: string,
    targetPatentNumbers: string[],
    provisionalClaims: string[]
  ): Promise<void> {
    try {
      const headers = await this.buildHeaders({
        "X-User-Id": userId,
        "Content-Type": "application/json",
      });

      const response = await fetch(
        `${SERVER_URL}/threads/${threadId}/messages`,
        {
          method: "POST",
          headers,
          body: JSON.stringify({
            userId,
            content: "Phase 2（新規性評価）を実行します",
            agentType: "PATENT_WHITESPACE",
            agentOptions: {
              relatedTaskId,
              targetPatentNumbers,
              provisionalClaims,
            },
          }),
          ...this.getFetchOptions(),
        }
      );

      await this.handleApiResponse(response);

      toast.success("Phase 2（新規性評価）を開始しました");
    } catch (error) {
      const errorMessage =
        error instanceof Error
          ? error.message
          : "Phase 2の実行に失敗しました";
      toast.error(errorMessage);
      throw error;
    }
  }
}
