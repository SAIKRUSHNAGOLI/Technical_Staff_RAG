import { z } from "zod";

/**
 * パスワード変更リクエストのバリデーションスキーマ
 *
 * @remarks
 * - currentPassword: 1文字以上（現在のパスワード）
 * - newPassword: 8文字以上100文字以下、少なくとも1つの英字と1つの数字を含む
 */
export const userPasswordChangeSchema = z.object({
  currentPassword: z.string().min(1),
  newPassword: z
    .string()
    .min(8)
    .max(100)
    .regex(/^(?=.*[A-Za-z])(?=.*\d)/),
});

/**
 * パスワード変更リクエストの型定義
 */
export type UserPasswordChangeReq = z.infer<typeof userPasswordChangeSchema>;
