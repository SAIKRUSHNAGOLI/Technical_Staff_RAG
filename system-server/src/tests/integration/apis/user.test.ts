import { describe, it, expect, vi, beforeEach } from "vitest";

// 環境変数のモックをhoistedで設定
vi.hoisted(() => {
  process.env.JWT_SECRET = "test_secret";
});

import { Hono } from "hono";
import userRouter from "../../../apis/user.js";
import { mockUserData } from "../../fixtures/user.js";
import { TestAuthHelper } from "../../helpers/authHelper.js";

// サービス関数のモック
vi.mock("../../../services/user.js", () => ({
  registerUser: vi.fn(),
  loginUser: vi.fn(),
  updateUser: vi.fn(),
  changePassword: vi.fn(),
  getUserById: vi.fn(),
}));

// モジュールのインポート（モック後）
import {
  registerUser,
  loginUser,
  getUserById,
} from "../../../services/user.js";

describe("User API Integration Tests", () => {
  let app: Hono;

  beforeEach(async () => {
    app = new Hono();
    app.route("/users", userRouter);
    vi.clearAllMocks();
  });

  describe("POST /users/register", () => {
    it("正常にユーザー登録ができる", async () => {
      // Arrange
      const requestData = mockUserData.registerRequest;
      const expectedUser = {
        ...mockUserData.validUser,
        createdAt: mockUserData.validUser.createdAt.toISOString(),
        updatedAt: mockUserData.validUser.updatedAt.toISOString(),
      };

      vi.mocked(registerUser).mockResolvedValue(mockUserData.validUser);

      // Act
      const res = await app.request("/users/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(requestData),
      });

      // Assert
      expect(res.status).toBe(200);
      const responseData = await res.json();
      expect(responseData.success).toBe(true);
      expect(responseData.user).toEqual(expectedUser);
      expect(registerUser).toHaveBeenCalledWith(
        requestData.email,
        requestData.password,
        requestData.name,
        requestData.affiliation,
        requestData.position
      );
    });

    it("バリデーションエラーで400を返す", async () => {
      // Arrange
      const invalidData = {
        email: "invalid-email", // 無効なメール形式
        password: "123", // 短すぎるパスワード
      };

      // Act
      const res = await app.request("/users/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(invalidData),
      });

      // Assert
      expect(res.status).toBe(400);
    });

    it("サービスエラーで400を返す", async () => {
      // Arrange
      const requestData = mockUserData.registerRequest;
      vi.mocked(registerUser).mockRejectedValue(
        new Error("このメールアドレスは既に登録されています")
      );

      // Act
      const res = await app.request("/users/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(requestData),
      });

      // Assert
      expect(res.status).toBe(400);
      const responseData = await res.json();
      expect(responseData.success).toBe(false);
      expect(responseData.message).toBe(
        "このメールアドレスは既に登録されています"
      );
    });
  });

  describe("POST /users/login", () => {
    it("正常にログインでき、HTTPOnly Cookieが設定される", async () => {
      // Arrange
      const requestData = mockUserData.loginRequest;
      const expectedUser = {
        ...mockUserData.validUser,
        createdAt: mockUserData.validUser.createdAt.toISOString(),
        updatedAt: mockUserData.validUser.updatedAt.toISOString(),
      };

      vi.mocked(loginUser).mockResolvedValue(mockUserData.validUser);

      // Act
      const res = await app.request("/users/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(requestData),
      });

      // Assert
      expect(res.status).toBe(200);
      const responseData = await res.json();
      expect(responseData.success).toBe(true);
      expect(responseData.user).toEqual(expectedUser);
      expect(responseData.message).toBe("ログインに成功しました");

      // トークンはレスポンスに含まれない（セキュリティ向上）
      expect(responseData.token).toBeUndefined();

      // HTTPOnly Cookieが設定されていることを確認
      const setCookieHeader = res.headers.get("Set-Cookie");
      expect(setCookieHeader).toBeTruthy();
      expect(TestAuthHelper.isHttpOnlyCookie(setCookieHeader!)).toBe(true);
    });

    it("無効な認証情報で400を返す", async () => {
      // Arrange
      const requestData = mockUserData.loginRequest;
      vi.mocked(loginUser).mockRejectedValue(
        new Error("メールアドレスまたはパスワードが間違っています")
      );

      // Act
      const res = await app.request("/users/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(requestData),
      });

      // Assert
      expect(res.status).toBe(400);
      const responseData = await res.json();
      expect(responseData.success).toBe(false);
      expect(responseData.message).toBe(
        "メールアドレスまたはパスワードが間違っています"
      );
    });
  });

  describe("POST /users/logout", () => {
    it("正常にログアウトでき、Cookieがクリアされる", async () => {
      // Arrange
      const headers = await TestAuthHelper.generateBearerHeaders();
      vi.mocked(getUserById).mockResolvedValue(mockUserData.validUser);

      // Act
      const res = await app.request("/users/logout", {
        method: "POST",
        headers,
      });

      // Assert
      expect(res.status).toBe(200);
      const responseData = await res.json();
      expect(responseData.success).toBe(true);
      expect(responseData.message).toBe("ログアウトしました");

      // Cookieクリアのヘッダーが設定されていることを確認
      const setCookieHeader = res.headers.get("Set-Cookie");
      expect(setCookieHeader).toBeTruthy();
      expect(TestAuthHelper.isCookieClearHeader(setCookieHeader!)).toBe(true);
    });

    it("認証なしで401を返す", async () => {
      // Act
      const res = await app.request("/users/logout", {
        method: "POST",
      });

      // Assert
      expect(res.status).toBe(401);
      const responseData = await res.json();
      expect(responseData.success).toBe(false);
      expect(responseData.message).toBe("未認証です");
    });
  });

  describe("POST /users/refresh", () => {
    it("正常にトークンリフレッシュでき、新しいCookieが設定される", async () => {
      // Arrange
      const headers = await TestAuthHelper.generateBearerHeaders();
      vi.mocked(getUserById).mockResolvedValue(mockUserData.validUser);

      // Act
      const res = await app.request("/users/refresh", {
        method: "POST",
        headers,
      });

      // Assert
      expect(res.status).toBe(200);
      const responseData = await res.json();
      expect(responseData.success).toBe(true);
      expect(responseData.message).toBe("トークンを更新しました");

      // トークンはレスポンスに含まれない
      expect(responseData.token).toBeUndefined();

      // 新しいHTTPOnly Cookieが設定されていることを確認
      const setCookieHeader = res.headers.get("Set-Cookie");
      expect(setCookieHeader).toBeTruthy();
      expect(TestAuthHelper.isHttpOnlyCookie(setCookieHeader!)).toBe(true);
    });
  });

  describe("認証が必要なエンドポイント", () => {
    it("認証なしで401を返す", async () => {
      // Arrange
      const userId = "test-user-id-1";

      // Act
      const res = await app.request(`/users/${userId}`, {
        method: "GET",
      });

      // Assert
      expect(res.status).toBe(401);
      const responseData = await res.json();
      expect(responseData.success).toBe(false);
      expect(responseData.message).toBe("未認証です");
    });

    it("無効なトークンで401を返し、Cookieがクリアされる", async () => {
      // Arrange
      const userId = "test-user-id-1";

      // Act
      const res = await app.request(`/users/${userId}`, {
        method: "GET",
        headers: {
          Authorization: TestAuthHelper.generateInvalidAuthHeader(),
        },
      });

      // Assert
      expect(res.status).toBe(401);
      const responseData = await res.json();
      expect(responseData.success).toBe(false);
      expect(responseData.message).toBe("トークンが無効です");

      // 無効トークン時のCookieクリア確認
      const setCookieHeader = res.headers.get("Set-Cookie");
      expect(setCookieHeader).toBeTruthy();
      expect(TestAuthHelper.isCookieClearHeader(setCookieHeader!)).toBe(true);
    });

    it("Cookie認証で正常にアクセスできる", async () => {
      // Arrange
      const userId = "test-user-id-1";
      const headers = await TestAuthHelper.generateCookieHeaders();
      vi.mocked(getUserById).mockResolvedValue(mockUserData.validUser);

      // Act
      const res = await app.request(`/users/${userId}`, {
        method: "GET",
        headers,
      });

      // Assert
      expect(res.status).toBe(200);
      const responseData = await res.json();
      expect(responseData.success).toBe(true);
      expect(responseData.user).toBeDefined();
    });

    it("Authorization ヘッダー認証で正常にアクセスできる", async () => {
      // Arrange
      const userId = "test-user-id-1";
      const headers = await TestAuthHelper.generateBearerHeaders();
      vi.mocked(getUserById).mockResolvedValue(mockUserData.validUser);

      // Act
      const res = await app.request(`/users/${userId}`, {
        method: "GET",
        headers,
      });

      // Assert
      expect(res.status).toBe(200);
      const responseData = await res.json();
      expect(responseData.success).toBe(true);
      expect(responseData.user).toBeDefined();
    });
  });
});
