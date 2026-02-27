/**
 * データベース認証方式の列挙型
 */
export const DbAuthMethod = {
  /**
   * パスワード認証（従来方式）
   * ローカル開発環境、Cloud Build で使用
   */
  PASSWORD: "password",

  /**
   * Azure Managed Identity / Entra ID 認証
   * 本番環境（Azure PostgreSQL）で使用
   */
  ENTRA_ID: "entra_id",
} as const;

export type DbAuthMethod = (typeof DbAuthMethod)[keyof typeof DbAuthMethod];
