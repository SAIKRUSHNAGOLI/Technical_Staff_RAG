export class BaseApiCaller {
  protected constructor() {}

  /** 初期化フラグ */
  private static isInitialized = false;

  /** 認証モード: 現在はCookieのみサポート */
  public static readonly authMode = "cookie";

  /** 初期化処理 */
  private static initialize() {
    if (this.isInitialized || typeof window === "undefined") {
      return;
    }

    console.log("🔧 BaseApiCaller初期化 (Cookie認証モード)");
    this.isInitialized = true;
  }

  /** JWT を削除 */
  static clearToken() {
    this.initialize();
    console.log("🍪 Cookie認証モード - サーバー側でクリア");
  }

  /**
   * トークンリフレッシュ処理（Cookie認証）
   */
  static async refreshToken(): Promise<string | null> {
    try {
      const { SERVER_URL } = await import("@/constants/env");
      const response = await fetch(`${SERVER_URL}/users/refresh`, {
        method: "POST",
        credentials: "include", // Cookieを含める
        headers: {
          "Content-Type": "application/json",
        },
      });

      if (response.ok) {
        console.log("🔄 Cookie認証のトークンリフレッシュ成功");
        return "refreshed"; // ダミー値
      } else {
        console.error("❌ Cookie認証のトークンリフレッシュ失敗");
        return null;
      }
    } catch (error) {
      console.error("❌ Cookie認証のトークンリフレッシュエラー:", error);
      return null;
    }
  }

  /**
   * 共通APIレスポンスハンドリング
   */
  protected static async handleApiResponse<T>(response: Response): Promise<T> {
    const responseData = await response.json();
    console.log("responseData", responseData);

    if (response.status === 401) {
      // 401エラーの場合は自動ログアウト処理
      await this.handleUnauthorizedError();
      const errorMessage =
        responseData.message ||
        "認証エラーが発生しました。再度ログインしてください。";
      throw new Error(errorMessage);
    }

    if (!response.ok) {
      const errorMessage =
        responseData.message ||
        responseData.error ||
        responseData.error?.issues?.[0]?.message || // Zodのエラーメッセージ
        `API request failed with status ${response.status}`;
      throw new Error(errorMessage);
    }

    return responseData;
  }

  /**
   * 共通APIレスポンスハンドリング（認証確認用）
   * 401エラーでも自動ログアウトしない版
   */
  protected static async handleApiResponseWithoutAutoLogout<T>(
    response: Response
  ): Promise<T> {
    const responseData = await response.json();

    if (!response.ok) {
      const errorMessage =
        responseData.message ||
        responseData.error ||
        responseData.error?.issues?.[0]?.message || // Zodのエラーメッセージ
        `API request failed with status ${response.status}`;
      throw new Error(errorMessage);
    }

    return responseData;
  }

  /**
   * 共通ヘッダーを返す（Cookie認証用）
   */
  protected static async buildHeaders(
    extra?: HeadersInit
  ): Promise<HeadersInit> {
    return {
      "Content-Type": "application/json",
      ...(extra || {}),
    };
  }

  /**
   * CookieからJWTトークンを取得する
   * 注意: HttpOnlyクッキーはJavaScriptからアクセスできないため、
   * このメソッドは通常のAPI呼び出しでのみ使用し、SSE接続では使用しない
   */
  static getAuthTokenFromCookie(): string | null {
    if (typeof document === "undefined") {
      return null;
    }

    const cookies = document.cookie.split(";").reduce((acc, cookie) => {
      const [key, value] = cookie.trim().split("=");
      if (key && value) {
        acc[key] = value;
      }
      return acc;
    }, {} as Record<string, string>);

    // HttpOnlyクッキーの場合、このメソッドではnullが返される
    return cookies.authToken || null;
  }

  /**
   * 同期版のbuildHeaders
   */
  protected static buildHeadersSync(extra?: HeadersInit): HeadersInit {
    return {
      "Content-Type": "application/json",
      ...(extra || {}),
    };
  }

  /**
   * Fetch設定を取得（Cookie認証用）
   */
  protected static getFetchOptions(options: RequestInit = {}): RequestInit {
    return {
      ...options,
      credentials: "include", // Cookie認証のため必須
    };
  }

  /**
   * API呼び出し時の401エラーハンドリング
   */
  static async handleUnauthorizedError(): Promise<void> {
    console.log("🚨 認証エラーを検出 - ログアウト処理を実行");

    // ユーザー情報をクリア
    if (typeof window !== "undefined") {
      localStorage.removeItem("user");

      // ログアウトAPIを呼び出してCookieをクリア
      try {
        const { SERVER_URL } = await import("@/constants/env");
        await fetch(`${SERVER_URL}/users/logout`, {
          method: "POST",
          credentials: "include",
          headers: {
            "Content-Type": "application/json",
          },
        });
        console.log("🍪 ログアウトAPI呼び出し完了");
      } catch (error) {
        console.error("❌ ログアウトAPIエラー:", error);
      }

      // ログインページにリダイレクト
      window.location.href = "/login";
    }
  }
}
