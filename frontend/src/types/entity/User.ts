/**
 * ユーザーエンティティの型定義
 */
export type User = {
  userId: string;
  email: string;
  name: string;
  affiliation?: string | null;
  position?: string | null;
  createdAt: string;
  updatedAt: string;
};
