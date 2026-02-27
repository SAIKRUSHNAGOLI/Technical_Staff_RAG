/**
 * ユーザー登録リクエストの型定義
 */
export type UserRegisterReq = {
  email: string;
  password: string;
  name: string;
  affiliation?: string;
  position?: string;
};
