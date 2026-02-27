import { DefaultAzureCredential } from "@azure/identity";
import type { AccessToken } from "@azure/identity";

/**
 * Azure PostgreSQL 認証用スコープ
 */
const AZURE_POSTGRESQL_SCOPE =
  "https://ossrdbms-aad.database.windows.net/.default";

/**
 * Azure Managed Identity を使用してアクセストークンを取得
 *
 * @param scope - トークンのスコープ（デフォルト: Azure PostgreSQL）
 * @returns アクセストークン
 * @throws トークン取得に失敗した場合
 */
export async function getAzureAccessToken(
  scope: string = AZURE_POSTGRESQL_SCOPE,
): Promise<AccessToken> {
  try {
    const credential = new DefaultAzureCredential();
    const tokenResponse = await credential.getToken(scope);

    if (!tokenResponse || !tokenResponse.token) {
      throw new Error("Failed to obtain access token from Azure");
    }

    console.log(
      `[Azure Auth] Access token obtained successfully. Expires at: ${new Date(tokenResponse.expiresOnTimestamp).toISOString()}`,
    );

    return tokenResponse;
  } catch (error) {
    console.error("[Azure Auth] Failed to obtain access token:", error);
    throw new Error(
      `Azure authentication failed: ${error instanceof Error ? error.message : String(error)}`,
    );
  }
}

/**
 * アクセストークンの文字列を取得
 *
 * @param scope - トークンのスコープ（デフォルト: Azure PostgreSQL）
 * @returns アクセストークン文字列
 */
export async function getAzureAccessTokenString(
  scope: string = AZURE_POSTGRESQL_SCOPE,
): Promise<string> {
  const tokenResponse = await getAzureAccessToken(scope);
  return tokenResponse.token;
}

/**
 * トークンの有効期限が切れているかチェック
 *
 * @param tokenExpiresOn - トークンの有効期限（ミリ秒）
 * @param bufferMinutes - バッファ時間（分）。有効期限の何分前に更新するか
 * @returns 有効期限が切れている場合は true
 */
export function isTokenExpired(
  tokenExpiresOn: number,
  bufferMinutes: number = 10,
): boolean {
  const now = Date.now();
  const bufferMs = bufferMinutes * 60 * 1000;
  const expiresWithBuffer = tokenExpiresOn - bufferMs;

  return now >= expiresWithBuffer;
}
