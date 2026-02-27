import type { UserWithoutPassword } from "../../entity/User.js";

/**
 * ユーザー登録APIのレスポンス型定義
 *
 * @property success - 処理の成功/失敗を示すフラグ
 * @property user - 登録されたユーザー情報（パスワード除く）
 * @property message - エラーメッセージ（失敗時のみ）
 */
export type UserRegisterRes = {
  success: boolean;
  user?: UserWithoutPassword;
  message?: string;
};
