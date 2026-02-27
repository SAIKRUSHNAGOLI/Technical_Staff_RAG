import { SERVER_URL } from "@/constants/env";
import { BaseApiCaller } from "@/apis/common/baseApi";
import type {
  GetPatentClearanceTaskResponse,
  GetPatentClearanceTasksResponse,
  GetPatentClearanceDetailResponse,
} from "@/types/entity/PatentClearanceTask";
import { toast } from "sonner";

/**
 * 特許クリアランスAPIクライアント
 */
export class PatentClearanceApi extends BaseApiCaller {
  private constructor() {
    super();
  }

  /**
   * 特許クリアランスタスクを取得する（タスクID指定）
   */
  static async getPatentClearanceTask(
    taskId: string,
    userId: string
  ): Promise<GetPatentClearanceTaskResponse> {
    try {
      const headers = await this.buildHeaders({
        "X-User-Id": userId,
      });

      const response = await fetch(
        `${SERVER_URL}/patent-clearance/task/${taskId}`,
        {
          method: "GET",
          headers,
          ...this.getFetchOptions(),
        }
      );

      const resJson =
        await this.handleApiResponse<GetPatentClearanceTaskResponse>(
          response
        );

      return resJson;
    } catch (error) {
      const errorMessage =
        error instanceof Error
          ? error.message
          : "特許クリアランスタスクの取得に失敗しました";
      toast.error(errorMessage);
      throw error;
    }
  }

  /**
   * スレッドの特許クリアランスタスク一覧を取得する
   */
  static async getPatentClearanceTasks(
    threadId: string,
    userId: string
  ): Promise<GetPatentClearanceTasksResponse> {
    try {
      const headers = await this.buildHeaders({
        "X-User-Id": userId,
      });

      const response = await fetch(
        `${SERVER_URL}/patent-clearance/${threadId}/tasks`,
        {
          method: "GET",
          headers,
          ...this.getFetchOptions(),
        }
      );

      const resJson =
        await this.handleApiResponse<GetPatentClearanceTasksResponse>(
          response
        );

      return resJson;
    } catch (error) {
      const errorMessage =
        error instanceof Error
          ? error.message
          : "特許クリアランスタスクの取得に失敗しました";
      toast.error(errorMessage);
      throw error;
    }
  }

  /**
   * 特許クリアランスタスクの詳細情報を取得する（comparisonId指定）
   */
  static async getPatentClearanceDetailByComparisonId(
    comparisonId: string,
    userId: string
  ): Promise<GetPatentClearanceDetailResponse> {
    try {
      const headers = await this.buildHeaders({
        "X-User-Id": userId,
      });

      const response = await fetch(
        `${SERVER_URL}/patent-clearance/details/comparison/${comparisonId}`,
        {
          method: "GET",
          headers,
          ...this.getFetchOptions(),
        }
      );

      const resJson =
        await this.handleApiResponse<GetPatentClearanceDetailResponse>(
          response
        );

      return resJson;
    } catch (error) {
      const errorMessage =
        error instanceof Error
          ? error.message
          : "特許クリアランス詳細情報の取得に失敗しました";
      toast.error(errorMessage);
      throw error;
    }
  }
}
