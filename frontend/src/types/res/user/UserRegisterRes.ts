import { User } from "@/types/entity/User";

/**
 * ユーザー登録レスポンスの型定義
 */
export type UserRegisterRes = {
  success: boolean;
  user?: User;
  message?: string;
};
