import type { UserWithoutPassword } from "../../entity/User.js";

/**
 * ユーザー情報更新APIのレスポンス型定義
 *
 * @property success - 処理の成功/失敗を示すフラグ
 * @property user - 更新後のユーザー情報（パスワード除く）
 * @property message - エラーメッセージ（失敗時のみ）
 */
export type UserUpdateRes = {
  success: boolean;
  user?: UserWithoutPassword;
  message?: string;
};
