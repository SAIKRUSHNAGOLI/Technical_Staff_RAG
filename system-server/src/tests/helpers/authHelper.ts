import { SignJWT } from "jose";

/**
 * テスト用認証ヘルパー
 */
export class TestAuthHelper {
  private static JWT_SECRET = new TextEncoder().encode(
    process.env.JWT_SECRET ?? "test_secret"
  );

  /**
   * テスト用の有効なJWTトークンを生成
   * @param userId ユーザーID
   * @param expirationTime 有効期限（デフォルト: 1時間）
   * @returns JWTトークン
   */
  static async generateValidToken(
    userId: string = "test-user-id-1",
    expirationTime: string = "1h"
  ): Promise<string> {
    return await new SignJWT({ userId })
      .setProtectedHeader({ alg: "HS256" })
      .setIssuedAt()
      .setExpirationTime(expirationTime)
      .sign(this.JWT_SECRET);
  }

  /**
   * Authorization ヘッダー形式の認証ヘッダーを生成
   * @param userId ユーザーID
   * @returns Authorizationヘッダー値
   */
  static async generateAuthHeader(
    userId: string = "test-user-id-1"
  ): Promise<string> {
    const token = await this.generateValidToken(userId);
    return `Bearer ${token}`;
  }

  /**
   * Cookie形式の認証ヘッダーを生成
   * @param userId ユーザーID
   * @returns Cookieヘッダー値
   */
  static async generateCookieHeader(
    userId: string = "test-user-id-1"
  ): Promise<string> {
    const token = await this.generateValidToken(userId);
    return `authToken=${token}`;
  }

  /**
   * 認証付きリクエストヘッダーを生成（Bearer認証）
   * @param userId ユーザーID
   * @param additionalHeaders 追加ヘッダー
   * @returns リクエストヘッダー
   */
  static async generateBearerHeaders(
    userId: string = "test-user-id-1",
    additionalHeaders: Record<string, string> = {}
  ): Promise<Record<string, string>> {
    const authHeader = await this.generateAuthHeader(userId);
    return {
      "Content-Type": "application/json",
      Authorization: authHeader,
      ...additionalHeaders,
    };
  }

  /**
   * 認証付きリクエストヘッダーを生成（Cookie認証）
   * @param userId ユーザーID
   * @param additionalHeaders 追加ヘッダー
   * @returns リクエストヘッダー
   */
  static async generateCookieHeaders(
    userId: string = "test-user-id-1",
    additionalHeaders: Record<string, string> = {}
  ): Promise<Record<string, string>> {
    const cookieHeader = await this.generateCookieHeader(userId);
    return {
      "Content-Type": "application/json",
      Cookie: cookieHeader,
      ...additionalHeaders,
    };
  }

  /**
   * 無効なトークンを含むAuthorizationヘッダーを生成
   * @returns 無効なAuthorizationヘッダー値
   */
  static generateInvalidAuthHeader(): string {
    return "Bearer invalid.jwt.token";
  }

  /**
   * 無効なトークンを含むCookieヘッダーを生成
   * @returns 無効なCookieヘッダー値
   */
  static generateInvalidCookieHeader(): string {
    return "authToken=invalid.jwt.token";
  }

  /**
   * Set-CookieヘッダーからトークンCookieの値を抽出
   * @param setCookieHeader Set-Cookieヘッダーの値
   * @returns 抽出されたトークン値
   */
  static extractTokenFromSetCookie(setCookieHeader: string): string | null {
    const match = setCookieHeader.match(/authToken=([^;]+)/);
    return match ? match[1] : null;
  }

  /**
   * Set-CookieヘッダーがCookieクリア用かどうかチェック
   * @param setCookieHeader Set-Cookieヘッダーの値
   * @returns Cookieクリア用の場合true
   */
  static isCookieClearHeader(setCookieHeader: string): boolean {
    return (
      setCookieHeader.includes("authToken=;") &&
      setCookieHeader.includes("Max-Age=0")
    );
  }

  /**
   * Set-CookieヘッダーがHTTPOnly設定を含むかチェック
   * @param setCookieHeader Set-Cookieヘッダーの値
   * @returns HTTPOnly設定を含む場合true
   */
  static isHttpOnlyCookie(setCookieHeader: string): boolean {
    return setCookieHeader.includes("HttpOnly");
  }

  /**
   * Set-CookieヘッダーがSecure設定を含むかチェック
   * @param setCookieHeader Set-Cookieヘッダーの値
   * @returns Secure設定を含む場合true
   */
  static isSecureCookie(setCookieHeader: string): boolean {
    return setCookieHeader.includes("Secure");
  }

  /**
   * Set-CookieヘッダーがSameSite=Strict設定を含むかチェック
   * @param setCookieHeader Set-Cookieヘッダーの値
   * @returns SameSite=Strict設定を含む場合true
   */
  static isSameSiteStrictCookie(setCookieHeader: string): boolean {
    return setCookieHeader.includes("SameSite=Strict");
  }
}
