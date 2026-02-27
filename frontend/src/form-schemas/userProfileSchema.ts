import { z } from "zod";

/** ユーザー情報更新 Form Schema */
export const userProfileSchema = z.object({
  name: z.string().min(1, { message: "名前は必須です" }),
  affiliation: z.string().optional(), // 所属/部署
  position: z.string().optional(), // 役職
});

/** ユーザー情報更新 Form Values 型定義 */
export type UserProfileFormValues = z.infer<typeof userProfileSchema>;
