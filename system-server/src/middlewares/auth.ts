import { jwtVerify } from "jose";
import type { Context, Next } from "hono";
import { createClearAuthCookieString } from "../utils/cookie.js";
import dotenv from "dotenv";

dotenv.config({ path: `.env` });

// JWT シークレットキー
const JWT_SECRET = new TextEncoder().encode(
  process.env.JWT_SECRET ?? "default_secret"
);

/**
 * 共通認証ミドルウェア
 *
 * - リクエストヘッダーから JWT を取得し、デコードして userId を取得する。
 * - 取得した userId をリクエストコンテキストに追加する。
 * - Bearer トークン と Cookie 認証の両方をサポート
 */
export const authMiddleware = async (
  c: Context<{
    Variables: {
      userId: string;
      userName?: string;
    };
  }>,
  next: Next
) => {
  // デバッグログ
  // console.log(
  //   `🔐 認証ミドルウェア開始 - URL: ${c.req.url}, Method: ${c.req.method}`
  // );

  // まずAuthorizationヘッダーをチェック（API用）
  const authHeader = c.req.header("Authorization");
  let token: string | null = null;

  if (authHeader && authHeader.startsWith("Bearer ")) {
    token = authHeader.split(" ")[1];
    console.log("🔐 Bearer認証を使用");
  } else {
    // Cookieからトークンを取得（ブラウザ用）
    const cookieHeader = c.req.header("Cookie");
    // console.log(
    //   `🍪 Cookie認証を確認 - Cookie: ${cookieHeader ? "あり" : "なし"}`
    // );

    if (cookieHeader) {
      const cookies = cookieHeader.split(";").reduce((acc, cookie) => {
        const [key, value] = cookie.trim().split("=");
        acc[key] = value;
        return acc;
      }, {} as Record<string, string>);

      token = cookies.authToken || null;
      // console.log(`🍪 authTokenの存在: ${token ? "あり" : "なし"}`);
    }
  }

  if (!token) {
    console.log("❌ 認証トークンが見つかりません");
    return c.json({ success: false, message: "未認証です" }, 401);
  }

  try {
    const { payload } = await jwtVerify(token, JWT_SECRET);
    // payload.userId をリクエストコンテキストに追加
    c.set("userId", payload.userId as string);
    c.set("userName", payload.userName as string);
    // console.log(`✅ 認証成功 - userId: ${payload.userId}`);
    await next();
  } catch (error) {
    console.log(`❌ 認証失敗 - エラー: ${error}`);
    // Cookieが無効な場合はクリア
    c.res.headers.set("Set-Cookie", createClearAuthCookieString());
    return c.json({ success: false, message: "トークンが無効です" }, 401);
  }
};
