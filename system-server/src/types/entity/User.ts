/**
 * ユーザーエンティティの型定義
 */
export type User = {
  userId: string;
  email: string;
  password: string;
  name: string;
  affiliation?: string | null;
  position?: string | null;
  createdAt: Date;
  updatedAt: Date;
};

/**
 * パスワードを除いたユーザー情報の型定義
 * クライアントに返すユーザー情報に使用
 */
export type UserWithoutPassword = Omit<User, "password">;
