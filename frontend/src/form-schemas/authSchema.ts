import { z } from "zod";

/** 新規登録 Form Schema */
export const registerSchema = z
  .object({
    name: z.string().min(1, { message: "名前を入力してください" }),
    email: z
      .string()
      .min(1, { message: "メールアドレスを入力してください" })
      .email({ message: "有効なメールアドレスを入力してください" }),
    password: z
      .string()
      .min(8, { message: "パスワードは8文字以上で入力してください" }),
    confirmPassword: z
      .string()
      .min(1, { message: "確認用パスワードを入力してください" }),
    organization: z.string().optional(),
    position: z.string().optional(),
  })
  .refine((data) => data.password === data.confirmPassword, {
    message: "パスワードが一致しません",
    path: ["confirmPassword"],
  });

/** 新規登録 Form Values 型定義 */
export type RegisterFormValues = z.infer<typeof registerSchema>;

/** ログイン Form Schema */
export const loginSchema = z.object({
  email: z
    .string()
    .min(1, { message: "メールアドレスを入力してください" })
    .email({ message: "有効なメールアドレスを入力してください" }),
  password: z
    .string()
    .min(1, { message: "パスワードを入力してください" })
    .min(8, { message: "パスワードは8文字以上である必要があります" }),
});

/** ログイン Form Values 型定義 */
export type LoginFormValues = z.infer<typeof loginSchema>;
