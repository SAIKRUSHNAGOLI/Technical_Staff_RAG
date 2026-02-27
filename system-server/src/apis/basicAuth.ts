import { Hono } from "hono";
import type { BasicAuthRes } from "../types/res/basic-auth/BasicAuthRes.js";

// Basic認証用のルーター
export const basicAuthRouter = new Hono();

// Basic認証: /basic-auth/check
basicAuthRouter.post("/check", async (c) => {
  try {
    const { username, password } = await c.req.json();

    // ユーザー名とパスワードが一致しない場合は、403エラーを返す
    if (
      username !== process.env.BASIC_AUTH_USER_NAME ||
      password !== process.env.BASIC_AUTH_PASSWORD
    ) {
      return c.json({ success: false } as BasicAuthRes, 403);
    }

    return c.json({ success: true } as BasicAuthRes, 200);
  } catch (error) {
    console.error(error);
    return c.json(
      {
        success: false,
        message: error instanceof Error ? error.message : "Unknown error",
      } as BasicAuthRes,
      500
    );
  }
});
