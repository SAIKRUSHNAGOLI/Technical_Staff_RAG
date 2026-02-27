import { SERVER_URL } from "@/constants/env";
import { UserRegisterReq } from "@/types/req/user/UserRegisterReq";
import { UserRegisterRes } from "@/types/res/user/UserRegisterRes";
import { UserLoginReq } from "@/types/req/user/UserLoginReq";
import { UserLoginRes } from "@/types/res/user/UserLoginRes";
import { UserGetRes } from "@/types/res/user/UserGetRes";
import { UserUpdateReq } from "@/types/req/user/UserUpdateReq";
import { UserUpdateRes } from "@/types/res/user/UserUpdateRes";
import { UserPasswordChangeReq } from "@/types/req/user/UserPasswordChangeReq";
import { UserPasswordChangeRes } from "@/types/res/user/UserPasswordChangeRes";
import { UserTokenRefreshRes } from "@/types/res/user/UserTokenRefreshRes";
import { User } from "@/types/entity/User";
import { BaseApiCaller } from "./common/baseApi";
import { toast } from "sonner";

export class UserApi extends BaseApiCaller {
  private constructor() {
    super();
  }

  /**
   * ユーザー登録API
   * @param data 登録情報
   * @returns 登録結果
   */
  static async register(data: UserRegisterReq): Promise<UserRegisterRes> {
    const response = await fetch(`${SERVER_URL}/users/register`, {
      method: "POST",
      headers: this.buildHeadersSync(),
      body: JSON.stringify(data),
      ...this.getFetchOptions(),
    });

    const resJson = await this.handleApiResponse<UserRegisterRes>(response);
    return resJson;
  }

  /**
   * ユーザーログインAPI
   * @param data ログイン情報
   * @returns ログイン結果
   */
  static async login(data: UserLoginReq): Promise<UserLoginRes> {
    try {
      const response = await fetch(`${SERVER_URL}/users/login`, {
        method: "POST",
        headers: this.buildHeadersSync(),
        body: JSON.stringify(data),
        ...this.getFetchOptions(),
      });

      const resJson: UserLoginRes = await this.handleApiResponse<UserLoginRes>(
        response
      );

      if (resJson.success) {
        // Cookie認証では、サーバー側でCookieが設定される
        toast.success("ログインに成功しました");
      } else {
        toast.error(resJson.message ?? "ログインに失敗しました");
      }

      return resJson;
    } catch (error) {
      // エラーメッセージをtoastで表示
      const errorMessage =
        error instanceof Error ? error.message : "ログインに失敗しました";
      toast.error(errorMessage);
      throw error;
    }
  }

  /**
   * トークンリフレッシュAPI
   * @returns リフレッシュ結果
   */
  static async refreshTokenApi(): Promise<UserTokenRefreshRes> {
    const response = await fetch(`${SERVER_URL}/users/refresh`, {
      method: "POST",
      headers: this.buildHeadersSync(),
      ...this.getFetchOptions(),
    });

    if (response.status === 401) {
      // リフレッシュが401で失敗した場合は、トークンをクリアして失敗を返す
      this.clearToken();
      return { success: false, message: "トークンリフレッシュに失敗しました" };
    }

    return this.handleApiResponse<UserTokenRefreshRes>(response);
  }

  /**
   * ユーザー情報を取得する
   * @param userId ユーザーID
   * @returns ユーザー情報
   */
  static async getUser(userId: string): Promise<UserGetRes> {
    const headers = await this.buildHeaders();
    const response = await fetch(`${SERVER_URL}/users/${userId}`, {
      headers,
      ...this.getFetchOptions(),
    });

    return this.handleApiResponse<UserGetRes>(response);
  }

  /**
   * ユーザー情報を更新する
   * @param userId ユーザーID
   * @param data 更新データ
   * @returns 更新結果
   */
  static async updateUser(
    userId: string,
    data: UserUpdateReq
  ): Promise<UserUpdateRes> {
    try {
      const headers = await this.buildHeaders();
      const response = await fetch(`${SERVER_URL}/users/${userId}`, {
        method: "PUT",
        headers,
        body: JSON.stringify(data),
        ...this.getFetchOptions(),
      });

      const resJson = await this.handleApiResponse<UserUpdateRes>(response);

      if (resJson.success) {
        toast.success("ユーザー情報を更新しました");
      } else {
        toast.error(resJson.message ?? "更新に失敗しました");
      }

      return resJson;
    } catch (error) {
      const errorMessage =
        error instanceof Error ? error.message : "更新に失敗しました";
      toast.error(errorMessage);
      throw error;
    }
  }

  /**
   * ユーザーのパスワードを変更する
   * @param userId ユーザーID
   * @param data パスワード変更データ
   * @returns 変更結果
   */
  static async changePassword(
    userId: string,
    data: UserPasswordChangeReq
  ): Promise<UserPasswordChangeRes> {
    try {
      const headers = await this.buildHeaders();
      const response = await fetch(`${SERVER_URL}/users/${userId}/password`, {
        method: "PUT",
        headers,
        body: JSON.stringify(data),
        ...this.getFetchOptions(),
      });

      const resJson = await this.handleApiResponse<UserPasswordChangeRes>(
        response
      );

      if (resJson.success) {
        toast.success("パスワードを変更しました");
      } else {
        toast.error(resJson.message ?? "パスワード変更に失敗しました");
      }

      return resJson;
    } catch (error) {
      const errorMessage =
        error instanceof Error ? error.message : "パスワード変更に失敗しました";
      toast.error(errorMessage);
      throw error;
    }
  }

  /**
   * ログアウトAPI
   * @returns ログアウト結果
   */
  static async logout(): Promise<{ success: boolean; message?: string }> {
    try {
      const response = await fetch(`${SERVER_URL}/users/logout`, {
        method: "POST",
        headers: this.buildHeadersSync(),
        ...this.getFetchOptions(),
      });

      const resJson = await this.handleApiResponse<{
        success: boolean;
        message?: string;
      }>(response);

      if (resJson.success) {
        // ローカルのトークンもクリア
        this.clearToken();
        toast.success("ログアウトしました");
      }

      return resJson;
    } catch (error) {
      const errorMessage =
        error instanceof Error ? error.message : "ログアウトに失敗しました";
      toast.error(errorMessage);
      throw error;
    }
  }

  /**
   * 認証状態確認API（Cookie認証用）
   * サーバー側のCookieが有効かどうかを確認する
   * @returns 認証状態確認結果
   */
  static async verifyAuth(): Promise<{
    success: boolean;
    user?: User;
    message?: string;
  }> {
    try {
      const response = await fetch(`${SERVER_URL}/users/me`, {
        method: "GET",
        headers: this.buildHeadersSync(),
        ...this.getFetchOptions(),
      });

      if (response.status === 401) {
        // 401の場合は認証失敗として扱う（自動ログアウト処理は行わない）
        return { success: false, message: "認証が無効です" };
      }

      const resJson = await this.handleApiResponseWithoutAutoLogout<{
        success: boolean;
        user?: User;
        message?: string;
      }>(response);

      return resJson;
    } catch (error) {
      console.error("認証状態確認エラー:", error);
      return { success: false, message: "認証状態の確認に失敗しました" };
    }
  }
}
