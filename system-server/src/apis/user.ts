import { Hono } from "hono";
import { zValidator } from "@hono/zod-validator";
import { authMiddleware } from "../middlewares/auth.js";
import {
  registerUser,
  loginUser,
  updateUser,
  changePassword,
  getUserById,
} from "../services/user.js";
import {
  registerUserSchema,
  loginUserSchema,
  updateUserSchema,
  changePasswordSchema,
} from "../validations/user.js";
import { SignJWT } from "jose";
import {
  createAuthCookieString,
  createClearAuthCookieString,
} from "../utils/cookie.js";
import dotenv from "dotenv";

dotenv.config({ path: `.env` });

// JWT シークレットキー
const JWT_SECRET = new TextEncoder().encode(
  process.env.JWT_SECRET ?? "default_secret"
);

// User API Base Path: /users
const userRouter = new Hono<{
  Variables: {
    userId: string;
  };
}>();

// ユーザー登録API: /users/register
userRouter.post(
  "/register",
  zValidator("json", registerUserSchema),
  async (c) => {
    try {
      const { email, password, name, affiliation, position } =
        c.req.valid("json");

      const user = await registerUser(
        email,
        password,
        name,
        affiliation,
        position
      );

      return c.json({ success: true, user });
    } catch (error) {
      if (error instanceof Error) {
        return c.json({ success: false, message: error.message }, 400);
      }
      return c.json(
        { success: false, message: "ユーザー登録中にエラーが発生しました" },
        500
      );
    }
  }
);

// ログインAPI: /users/login
userRouter.post("/login", zValidator("json", loginUserSchema), async (c) => {
  try {
    const { email, password } = c.req.valid("json");

    const user = await loginUser(email, password);

    // JWTトークンを発行する
    const token = await new SignJWT({ userId: user.userId, userName: user.name })
      .setProtectedHeader({ alg: "HS256" })
      .setIssuedAt()
      .setExpirationTime("7d")
      .sign(JWT_SECRET);

    // HTTPOnly Cookieにトークンを設定（セキュリティ向上）
    c.res.headers.set("Set-Cookie", createAuthCookieString(token));

    return c.json({
      success: true,
      user,
      // セキュリティのためトークンはレスポンスに含めない
      message: "ログインに成功しました",
    });
  } catch (error) {
    if (error instanceof Error) {
      return c.json({ success: false, message: error.message }, 400);
    }
    return c.json(
      { success: false, message: "ログイン中にエラーが発生しました" },
      500
    );
  }
});

// トークンリフレッシュAPI: /users/refresh
userRouter.post("/refresh", authMiddleware, async (c) => {
  try {
    const userId = c.get("userId") as string;

    // 現在のユーザーが存在するかチェック
    const user = await getUserById(userId);
    if (!user) {
      return c.json(
        { success: false, message: "ユーザーが見つかりません" },
        404
      );
    }

    // 新しいJWTトークンを発行する
    const newToken = await new SignJWT({ userId: user.userId, userName: user.name })
      .setProtectedHeader({ alg: "HS256" })
      .setIssuedAt()
      .setExpirationTime("7d")
      .sign(JWT_SECRET);

    // HTTPOnly Cookieに新しいトークンを設定
    c.res.headers.set("Set-Cookie", createAuthCookieString(newToken));

    // セキュリティログ記録
    console.log(
      `🔄 Token refreshed for user: ${userId} at ${new Date().toISOString()}`
    );

    return c.json({
      success: true,
      message: "トークンを更新しました",
    });
  } catch (error) {
    // セキュリティログ記録
    console.error("🚨 Token refresh failed:", error);

    if (error instanceof Error) {
      return c.json({ success: false, message: error.message }, 400);
    }
    return c.json(
      { success: false, message: "トークン更新中にエラーが発生しました" },
      500
    );
  }
});

// 認証状態確認API: /users/me (より具体的なルートなので先に定義)
userRouter.get("/me", authMiddleware, async (c) => {
  try {
    const userId = c.get("userId") as string;

    const user = await getUserById(userId);

    if (!user) {
      return c.json(
        { success: false, message: "ユーザーが見つかりません" },
        404
      );
    }

    return c.json({
      success: true,
      user,
      message: "認証状態が有効です",
    });
  } catch (error) {
    console.error("認証状態確認エラー:", error);
    return c.json(
      { success: false, message: "認証状態確認中にエラーが発生しました" },
      500
    );
  }
});

// ユーザー情報取得API (認証必須): /users/:userId
userRouter.get("/:userId", authMiddleware, async (c) => {
  try {
    const userId = c.req.param("userId");

    const user = await getUserById(userId);

    if (!user) {
      return c.json(
        { success: false, message: "ユーザーが見つかりません" },
        404
      );
    }

    return c.json({ success: true, user });
  } catch {
    return c.json(
      { success: false, message: "ユーザー情報取得中にエラーが発生しました" },
      500
    );
  }
});

// ユーザー情報更新API (認証必須): /users/:userId
userRouter.put(
  "/:userId",
  authMiddleware,
  zValidator("json", updateUserSchema),
  async (c) => {
    try {
      const userId = c.req.param("userId");
      const updateData = c.req.valid("json");
      const updatedUser = await updateUser(userId, updateData);

      return c.json({ success: true, user: updatedUser });
    } catch (error) {
      if (error instanceof Error) {
        return c.json({ success: false, message: error.message }, 400);
      }
      return c.json(
        { success: false, message: "ユーザー情報更新中にエラーが発生しました" },
        500
      );
    }
  }
);

// パスワード変更API (認証必須): /users/:userId/password
userRouter.put(
  "/:userId/password",
  authMiddleware,
  zValidator("json", changePasswordSchema),
  async (c) => {
    try {
      const userId = c.req.param("userId");
      const { currentPassword, newPassword } = c.req.valid("json");

      await changePassword(userId, currentPassword, newPassword);

      return c.json({ success: true, message: "パスワードを変更しました" });
    } catch (error) {
      if (error instanceof Error) {
        return c.json({ success: false, message: error.message }, 400);
      }
      return c.json(
        { success: false, message: "パスワード変更中にエラーが発生しました" },
        500
      );
    }
  }
);

// ログアウトAPI: /users/logout
userRouter.post("/logout", authMiddleware, async (c) => {
  try {
    // Cookieをクリア
    c.res.headers.set("Set-Cookie", createClearAuthCookieString());

    return c.json({
      success: true,
      message: "ログアウトしました",
    });
  } catch {
    return c.json(
      { success: false, message: "ログアウト中にエラーが発生しました" },
      500
    );
  }
});

// TODO: Test後、削除予定
// ユーザー一覧取得API: /users
userRouter.get("/", async (c) => {
  return c.json({
    success: true,
    message: "このエンドポイントは管理者向けに制限されています",
  });
});

export default userRouter;
