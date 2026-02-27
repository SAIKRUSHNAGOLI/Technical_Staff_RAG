import { User } from "@/types/entity/User";

/**
 * ユーザー情報取得レスポンスの型定義
 */
export type UserGetRes = {
  success: boolean;
  user?: User;
  message?: string;
};
