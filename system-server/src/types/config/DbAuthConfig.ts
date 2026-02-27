import { DbAuthMethod } from "../enum/DbAuthMethod.js";

/**
 * データベース認証設定
 */
export interface DbAuthConfig {
  /**
   * 認証方式
   *
   * - 環境変数 DB_AUTH_METHOD で設定
   * - デフォルト: "password"
   * - 本番環境では "entra_id" を使用
   */
  authMethod: DbAuthMethod;

  /**
   * データベース接続URL
   * - 環境変数 DATABASE_URL で設定
   */
  databaseUrl: string;

  /**
   * Azure Entra ID 認証用スコープ
   * デフォルト: "https://ossrdbms-aad.database.windows.net/.default"
   */
  azureScope?: string;

  /**
   * トークンリフレッシュ間隔（ミリ秒）
   * デフォルト: 50分（3000000ms）
   */
  tokenRefreshInterval?: number;
}
