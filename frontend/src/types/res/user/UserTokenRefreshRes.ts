/**
 * ユーザートークンリフレッシュレスポンスの型定義
 */
export type UserTokenRefreshRes = {
  success: boolean;
  /** 新しいJWTトークン */
  token?: string;
  message?: string;
};
