import { SERVER_URL } from "@/constants/env";
import { BaseApiCaller } from "@/apis/common/baseApi";
import type {
  GetPatentStructureTableTaskResponse,
  GetPatentStructureTableTasksResponse,
} from "@/types/entity/PatentStructureTableTask";
import { toast } from "sonner";

/**
 * 特許構成表APIクライアント
 */
export class PatentStructureTableApi extends BaseApiCaller {
  private constructor() {
    super();
  }

  /**
   * 特許構成表タスクを取得する（タスクID指定）
   */
  static async getPatentStructureTableTask(
    taskId: string,
    userId: string
  ): Promise<GetPatentStructureTableTaskResponse> {
    try {
      const headers = await this.buildHeaders({
        "X-User-Id": userId,
      });

      const response = await fetch(
        `${SERVER_URL}/patent-structure-table/task/${taskId}`,
        {
          method: "GET",
          headers,
          ...this.getFetchOptions(),
        }
      );

      const resJson =
        await this.handleApiResponse<GetPatentStructureTableTaskResponse>(
          response
        );

      return resJson;
    } catch (error) {
      const errorMessage =
        error instanceof Error
          ? error.message
          : "特許構成表タスクの取得に失敗しました";
      toast.error(errorMessage);
      throw error;
    }
  }

  /**
   * スレッドの特許構成表タスク一覧を取得する
   */
  static async getPatentStructureTableTasks(
    threadId: string,
    userId: string
  ): Promise<GetPatentStructureTableTasksResponse> {
    try {
      const headers = await this.buildHeaders({
        "X-User-Id": userId,
      });

      const response = await fetch(
        `${SERVER_URL}/patent-structure-table/${threadId}/tasks`,
        {
          method: "GET",
          headers,
          ...this.getFetchOptions(),
        }
      );

      const resJson =
        await this.handleApiResponse<GetPatentStructureTableTasksResponse>(
          response
        );

      return resJson;
    } catch (error) {
      const errorMessage =
        error instanceof Error
          ? error.message
          : "特許構成表タスクの取得に失敗しました";
      toast.error(errorMessage);
      throw error;
    }
  }
}
