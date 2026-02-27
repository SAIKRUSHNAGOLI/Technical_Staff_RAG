import { z } from "zod";

/**
 * ユーザー情報更新リクエストのバリデーションスキーマ
 *
 * @remarks
 * - name: 1文字以上100文字以下（任意）
 * - affiliation: 最大100文字（任意）
 * - position: 最大100文字（任意）
 */
export const userUpdateSchema = z.object({
  name: z.string().min(1).max(100).optional(),
  affiliation: z.string().max(100).optional(),
  position: z.string().max(100).optional(),
});

/**
 * ユーザー情報更新リクエストの型定義
 */
export type UserUpdateReq = {
  name?: string;
  affiliation?: string;
  position?: string;
};
