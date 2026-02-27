import { SERVER_URL } from "@/constants/env";
import { BasicAuthReq } from "@/types/req/basic-auth/BasicAuthReq";
import { BasicAuthRes } from "@/types/res/basic-auth/BasicAuthRes";

// NOTE: Basic認証の場合は、baseApiを継承しない。
// baseApiは、JWT認証のためのクラスであり、ログイン後のAPIを呼び出すためのクラスであるため。
export class BasicAuthApi {
  private constructor() {}

  /**
   * API呼び出し時の共通エラーハンドリング
   */
  private static async handleApiResponse<T>(response: Response): Promise<T> {
    const responseData = await response.json();

    if (!response.ok) {
      const errorMessage =
        responseData.message ||
        `API request failed with status ${response.status}`;
      throw new Error(errorMessage);
    }

    return responseData;
  }

  /**
   * Basic認証のチェックAPI
   * @param data ユーザー名とパスワード
   * @returns 認証結果
   */
  static async basicAuthCheck(data: BasicAuthReq): Promise<BasicAuthRes> {
    try {
      const response = await fetch(`${SERVER_URL}/basic-auth/check`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(data),
      });

      return await this.handleApiResponse<BasicAuthRes>(response);
    } catch (error) {
      console.error("Basic認証APIエラー:", error);
      // エラーの再投げ - より具体的なエラーメッセージが含まれる可能性がある
      throw error;
    }
  }
}
