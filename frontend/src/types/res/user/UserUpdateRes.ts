import { User } from "@/types/entity/User";

/**
 * ユーザー情報更新レスポンスの型定義
 */
export type UserUpdateRes = {
  success: boolean;
  user?: User;
  message?: string;
};
