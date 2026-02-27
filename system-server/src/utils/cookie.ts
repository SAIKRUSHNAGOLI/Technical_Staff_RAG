/**
 * Cookie設定のヘルパー関数
 */

/**
 * 認証トークン用のCookie文字列を生成
 * @param token JWTトークン
 * @returns Cookie設定文字列
 */
export const createAuthCookieString = (token: string): string => {
  const isProduction = process.env.NODE_ENV === "prod";
  const secureFlag = isProduction ? "; Secure" : "";
  const sameSiteFlag = isProduction ? "; SameSite=None" : "; SameSite=Lax";

  const cookieString = `authToken=${token}; HttpOnly${sameSiteFlag}; Max-Age=${
    7 * 24 * 60 * 60
  }; Path=/${secureFlag}`;

  // デバッグログ
  console.log(`🍪 Cookie設定 (環境: ${process.env.NODE_ENV}):`, cookieString);

  return cookieString;
};

/**
 * 認証トークンをクリアするCookie文字列を生成
 * @returns Cookieクリア設定文字列
 */
export const createClearAuthCookieString = (): string => {
  const isProduction = process.env.NODE_ENV === "prod";
  const secureFlag = isProduction ? "; Secure" : "";
  const sameSiteFlag = isProduction ? "; SameSite=None" : "; SameSite=Lax";

  const cookieString = `authToken=; HttpOnly${sameSiteFlag}; Max-Age=0; Path=/${secureFlag}`;

  // デバッグログ
  console.log(
    `🍪 Cookieクリア設定 (環境: ${process.env.NODE_ENV}):`,
    cookieString
  );

  return cookieString;
};
