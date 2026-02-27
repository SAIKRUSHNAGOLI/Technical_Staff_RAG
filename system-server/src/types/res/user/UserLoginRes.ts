import type { UserWithoutPassword } from "../../entity/User.js";

/**
 * ユーザーログインAPIのレスポンス型定義
 *
 * @property success - 処理の成功/失敗を示すフラグ
 * @property user - ログインユーザー情報（パスワード除く）
 * @property token - JWTトークン（成功時のみ）
 * @property message - エラーメッセージ（失敗時のみ）
 */
export type UserLoginRes = {
  success: boolean;
  user?: UserWithoutPassword;
  token?: string;
  message?: string;
};
