import { SERVER_URL } from "@/constants/env";
import { BaseApiCaller } from "@/apis/common/baseApi";
import type { GetKeywordClearanceDetailResponse } from "@/types/entity/KeywordClearanceTask";
import { toast } from "sonner";

/**
 * キーワード特許クリアランスAPIクライアント
 */
export class KeywordClearanceApi extends BaseApiCaller {
  private constructor() {
    super();
  }

  /**
   * キーワード特許クリアランスタスクの詳細情報を取得する（comparisonId指定）
   */
  static async getKeywordClearanceDetailByComparisonId(
    comparisonId: string,
    userId: string
  ): Promise<GetKeywordClearanceDetailResponse> {
    try {
      const headers = await this.buildHeaders({
        "X-User-Id": userId,
      });

      const response = await fetch(
        `${SERVER_URL}/keyword-clearance/details/comparison/${comparisonId}`,
        {
          method: "GET",
          headers,
          ...this.getFetchOptions(),
        }
      );

      const resJson =
        await this.handleApiResponse<GetKeywordClearanceDetailResponse>(
          response
        );

      return resJson;
    } catch (error) {
      const errorMessage =
        error instanceof Error
          ? error.message
          : "キーワード特許クリアランス詳細情報の取得に失敗しました";
      toast.error(errorMessage);
      throw error;
    }
  }
}
