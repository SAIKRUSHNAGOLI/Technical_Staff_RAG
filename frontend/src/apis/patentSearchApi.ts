import { SERVER_URL } from "@/constants/env";
import { BaseApiCaller } from "@/apis/common/baseApi";
import type { PatentSearchTask } from "@/types/entity/PatentSearchTask";
import { PatentSearchType } from "@/types/enum/PatentSearchType";
import { toast } from "sonner";

/** 特許検索式生成リクエスト */
export interface GenerateSearchQueryRequest {
  inventionDescription: string;
  searchType: PatentSearchType;
}

/** 特許検索式生成レスポンス */
export interface GenerateSearchQueryResponse {
  status: string;
  message: string;
  task: PatentSearchTask;
}

/** 特許検索タスク一覧レスポンス */
export interface GetPatentSearchTasksResponse {
  status: string;
  tasks: PatentSearchTask[];
}

/** 特許検索タスク取得レスポンス */
export interface GetPatentSearchTaskResponse {
  status: string;
  task: PatentSearchTask;
}

/**
 * 特許検索APIクライアント
 */
export class PatentSearchApi extends BaseApiCaller {
  private constructor() {
    super();
  }

  /**
   * 特許検索式を生成する
   */
  static async generateSearchQuery(
    threadId: string,
    userId: string,
    request: GenerateSearchQueryRequest
  ): Promise<GenerateSearchQueryResponse> {
    try {
      const headers = await this.buildHeaders({
        "X-User-Id": userId,
      });

      const response = await fetch(
        `${SERVER_URL}/patent-search/${threadId}/generate`,
        {
          method: "POST",
          headers,
          body: JSON.stringify(request),
          ...this.getFetchOptions(),
        }
      );

      const resJson = await this.handleApiResponse<GenerateSearchQueryResponse>(
        response
      );

      return resJson;
    } catch (error) {
      const errorMessage =
        error instanceof Error
          ? error.message
          : "特許検索式の生成に失敗しました";
      toast.error(errorMessage);
      throw error;
    }
  }

  /**
   * スレッドの特許検索タスク一覧を取得する
   */
  static async getPatentSearchTasks(
    threadId: string,
    userId: string
  ): Promise<GetPatentSearchTasksResponse> {
    try {
      const headers = await this.buildHeaders({
        "X-User-Id": userId,
      });

      const response = await fetch(
        `${SERVER_URL}/patent-search/${threadId}/tasks`,
        {
          method: "GET",
          headers,
          ...this.getFetchOptions(),
        }
      );

      const resJson =
        await this.handleApiResponse<GetPatentSearchTasksResponse>(response);

      return resJson;
    } catch (error) {
      const errorMessage =
        error instanceof Error
          ? error.message
          : "特許検索タスクの取得に失敗しました";
      toast.error(errorMessage);
      throw error;
    }
  }

  /**
   * 特許検索タスクを取得する（タスクID指定）
   */
  static async getPatentSearchTask(
    taskId: string,
    userId: string
  ): Promise<GetPatentSearchTaskResponse> {
    try {
      const headers = await this.buildHeaders({
        "X-User-Id": userId,
      });

      const response = await fetch(
        `${SERVER_URL}/patent-search/task/${taskId}`,
        {
          method: "GET",
          headers,
          ...this.getFetchOptions(),
        }
      );

      const resJson = await this.handleApiResponse<GetPatentSearchTaskResponse>(
        response
      );

      return resJson;
    } catch (error) {
      const errorMessage =
        error instanceof Error
          ? error.message
          : "特許検索タスクの取得に失敗しました";
      toast.error(errorMessage);
      throw error;
    }
  }
}
