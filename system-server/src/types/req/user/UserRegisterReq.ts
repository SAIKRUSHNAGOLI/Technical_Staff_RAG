import { z } from "zod";

/**
 * ユーザー登録リクエストのバリデーションスキーマ
 *
 * @remarks
 * - email: 有効なメールアドレス形式、最大320文字
 * - password: 8文字以上100文字以下、少なくとも1つの英字と1つの数字を含む
 * - name: 1文字以上100文字以下
 * - affiliation: 最大100文字（任意）
 * - position: 最大100文字（任意）
 */
export const userRegisterSchema = z.object({
  email: z.string().email().max(320),
  password: z
    .string()
    .min(8)
    .max(100)
    .regex(/^(?=.*[A-Za-z])(?=.*\d)/),
  name: z.string().min(1).max(100),
  affiliation: z.string().max(100).optional(),
  position: z.string().max(100).optional(),
});

/**
 * ユーザー登録リクエストの型定義
 */
export type UserRegisterReq = z.infer<typeof userRegisterSchema>;
