import { z } from "zod";
import { AiAgentMode } from "../types/enum/AiAgentMode.js";

// スレッド作成のバリデーションスキーマ
export const createThreadSchema = z
  .object({
    title: z
      .string()
      .max(100, "タイトルは100文字以下である必要があります")
      .optional()
      .describe("スレッドのタイトル（任意）"),
    mode: z
      .nativeEnum(AiAgentMode)
      .optional()
      .describe("AIエージェントモード（任意、デフォルト: NORMAL）"),
  })
  .describe("スレッド作成リクエスト");

// スレッドタイトル更新のバリデーションスキーマ
export const updateThreadTitleSchema = z
  .object({
    title: z
      .string({
        required_error: "タイトルは必須です",
        invalid_type_error: "タイトルは文字列である必要があります",
      })
      .min(1, "タイトルは必須です")
      .max(100, "タイトルは100文字以下である必要があります")
      .describe("新しいスレッドタイトル"),
  })
  .describe("スレッドタイトル更新リクエスト");
