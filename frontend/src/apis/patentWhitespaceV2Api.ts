import { SERVER_URL } from "@/constants/env";
import { BaseApiCaller } from "@/apis/common/baseApi";
import type {
  GetPatentWhitespaceV2TaskResponse,
  GetPatentWhitespaceV2TasksResponse,
  Step1ComparisonTable,
} from "@/types/entity/PatentWhitespaceV2Task";
import { toast } from "sonner";

/**
 * 特許ホワイトスペース探索 Ver.2 APIクライアント
 */
export class PatentWhitespaceV2Api extends BaseApiCaller {
  private constructor() {
    super();
  }

  /**
   * 特許ホワイトスペース Ver.2 タスクを取得する（タスクID指定）
   */
  static async getPatentWhitespaceV2Task(
    taskId: string,
    userId: string
  ): Promise<GetPatentWhitespaceV2TaskResponse> {
    try {
      const headers = await this.buildHeaders({
        "X-User-Id": userId,
      });

      const response = await fetch(
        `${SERVER_URL}/patent-whitespace-v2/task/${taskId}`,
        {
          method: "GET",
          headers,
          ...this.getFetchOptions(),
        }
      );

      const resJson =
        await this.handleApiResponse<GetPatentWhitespaceV2TaskResponse>(
          response
        );

      return resJson;
    } catch (error) {
      const errorMessage =
        error instanceof Error
          ? error.message
          : "特許ホワイトスペース Ver.2 タスクの取得に失敗しました";
      toast.error(errorMessage);
      throw error;
    }
  }

  /**
   * スレッドの特許ホワイトスペース Ver.2 タスク一覧を取得する
   */
  static async getPatentWhitespaceV2Tasks(
    threadId: string,
    userId: string
  ): Promise<GetPatentWhitespaceV2TasksResponse> {
    try {
      const headers = await this.buildHeaders({
        "X-User-Id": userId,
      });

      const response = await fetch(
        `${SERVER_URL}/patent-whitespace-v2/${threadId}/tasks`,
        {
          method: "GET",
          headers,
          ...this.getFetchOptions(),
        }
      );

      const resJson =
        await this.handleApiResponse<GetPatentWhitespaceV2TasksResponse>(
          response
        );

      return resJson;
    } catch (error) {
      const errorMessage =
        error instanceof Error
          ? error.message
          : "特許ホワイトスペース Ver.2 タスクの取得に失敗しました";
      toast.error(errorMessage);
      throw error;
    }
  }

  /**
   * Step2（詳細リスト生成）を実行する
   */
  static async executeStep2(
    threadId: string,
    userId: string,
    relatedTaskId: string,
    targetPatentNumbers: string[],
    provisionalClaims: string[],
    step1ComparisonTable: Step1ComparisonTable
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
            content: "Step2（詳細リスト生成）を実行します",
            agentType: "PATENT_WHITESPACE_V2",
            agentOptions: {
              relatedTaskId,
              targetPatentNumbers,
              provisionalClaims,
              step1ComparisonTable,
            },
          }),
          ...this.getFetchOptions(),
        }
      );

      await this.handleApiResponse(response);

      toast.success("Step2（詳細リスト生成）を開始しました");
    } catch (error) {
      const errorMessage =
        error instanceof Error ? error.message : "Step2の実行に失敗しました";
      toast.error(errorMessage);
      throw error;
    }
  }
}
