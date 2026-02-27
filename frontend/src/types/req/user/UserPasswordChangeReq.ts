/**
 * パスワード変更リクエストの型定義
 */
export type UserPasswordChangeReq = {
  currentPassword: string;
  newPassword: string;
};
