/**
 * パスワード変更APIのレスポンス型定義
 *
 * @property success - 処理の成功/失敗を示すフラグ
 * @property message - 処理結果メッセージ
 */
export type UserPasswordChangeRes = {
  success: boolean;
  message: string;
};
