/**
 * ユーザートークンリフレッシュAPIのレスポンス型定義
 *
 * @property success - 処理の成功/失敗を示すフラグ
 * @property token - 新しいJWTトークン（成功時のみ）
 * @property message - メッセージ
 */
export type UserTokenRefreshRes = {
  success: boolean;
  token?: string;
  message?: string;
};
