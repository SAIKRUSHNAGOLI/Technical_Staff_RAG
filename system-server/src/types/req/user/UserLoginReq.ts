import { z } from "zod";

/**
 * ユーザーログインリクエストのバリデーションスキーマ
 *
 * @remarks
 * - email: 有効なメールアドレス形式、最大320文字
 * - password: 1文字以上
 */
export const userLoginSchema = z.object({
  email: z.string().email().max(320),
  password: z.string().min(1),
});

/**
 * ユーザーログインリクエストの型定義
 */
export type UserLoginReq = z.infer<typeof userLoginSchema>;
