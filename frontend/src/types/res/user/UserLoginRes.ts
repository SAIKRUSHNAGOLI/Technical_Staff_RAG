import { User } from "@/types/entity/User";

/**
 * ユーザーログインレスポンスの型定義
 */
export type UserLoginRes = {
  success: boolean;
  user?: User;
  /** JWTトークン */
  token?: string;
  message?: string;
};
