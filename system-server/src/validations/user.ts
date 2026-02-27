import { z } from "zod";
import type { UserRegisterReq } from "../types/req/user/UserRegisterReq.js";
import type { UserLoginReq } from "../types/req/user/UserLoginReq.js";
import type { UserUpdateReq } from "../types/req/user/UserUpdateReq.js";
import type { UserPasswordChangeReq } from "../types/req/user/UserPasswordChangeReq.js";

// メールアドレスのバリデーション
const emailSchema = z
  .string({
    required_error: "メールアドレスは必須です",
    invalid_type_error: "メールアドレスは文字列である必要があります",
  })
  .email("有効なメールアドレスを入力してください")
  .max(320, "メールアドレスは最大320文字までです")
  .describe("ユーザーのメールアドレス");

// パスワードのバリデーション (最低8文字、英数字混合)
const passwordSchema = z
  .string({
    required_error: "パスワードは必須です",
    invalid_type_error: "パスワードは文字列である必要があります",
  })
  .min(8, "パスワードは8文字以上である必要があります")
  .max(100, "パスワードは100文字以下である必要があります")
  .regex(
    /^(?=.*[A-Za-z])(?=.*\d)[A-Za-z\d@$!%*#?&]{8,}$/,
    "パスワードは少なくとも1つの英字と1つの数字を含む必要があります"
  )
  .describe("ユーザーのパスワード（8文字以上、英数字混合）");

// ユーザー登録スキーマ
export const registerUserSchema = z
  .object({
    email: emailSchema,
    password: passwordSchema,
    name: z
      .string({
        required_error: "名前は必須です",
        invalid_type_error: "名前は文字列である必要があります",
      })
      .min(1, "名前は必須です")
      .max(100, "名前は100文字以下である必要があります")
      .describe("ユーザーの氏名"),
    affiliation: z
      .string()
      .max(100, "所属は100文字以下である必要があります")
      .optional()
      .describe("ユーザーの所属部署（任意）"),
    position: z
      .string()
      .max(100, "役職は100文字以下である必要があります")
      .optional()
      .describe("ユーザーの役職（任意）"),
  })
  .describe("ユーザー登録リクエスト");

// ログインスキーマ
export const loginUserSchema = z
  .object({
    email: emailSchema,
    password: z
      .string({
        required_error: "パスワードは必須です",
        invalid_type_error: "パスワードは文字列である必要があります",
      })
      .min(1, "パスワードは必須です")
      .describe("ユーザーのパスワード"),
  })
  .describe("ユーザーログインリクエスト");

// ユーザー情報更新スキーマ
export const updateUserSchema = z
  .object({
    name: z
      .string()
      .min(1, "名前は必須です")
      .max(100, "名前は100文字以下である必要があります")
      .optional()
      .describe("ユーザーの氏名"),
    affiliation: z
      .string()
      .max(100, "所属は100文字以下である必要があります")
      .optional()
      .describe("ユーザーの所属部署"),
    position: z
      .string()
      .max(100, "役職は100文字以下である必要があります")
      .optional()
      .describe("ユーザーの役職"),
  })
  .describe("ユーザー情報更新リクエスト");

// パスワード変更スキーマ
export const changePasswordSchema = z
  .object({
    currentPassword: z
      .string({
        required_error: "現在のパスワードは必須です",
        invalid_type_error: "現在のパスワードは文字列である必要があります",
      })
      .min(1, "現在のパスワードは必須です")
      .describe("現在のパスワード"),
    newPassword: passwordSchema.describe("新しいパスワード"),
  })
  .describe("パスワード変更リクエスト");

export type { UserRegisterReq as RegisterUserInput };
export type { UserLoginReq as LoginUserInput };
export type { UserUpdateReq as UpdateUserInput };
export type { UserPasswordChangeReq as ChangePasswordInput };
