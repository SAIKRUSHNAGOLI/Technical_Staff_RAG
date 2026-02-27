import { PrismaClient } from "@prisma/client";
import { getAzureAccessTokenString, isTokenExpired } from "./azureAuth.js";
import { DbAuthMethod } from "../types/enum/DbAuthMethod.js";

/** Prismaクライアントのシングルトンインスタンス */
let prismaInstance: PrismaClient | null = null;

/** トークンリフレッシュタイマー */
let tokenRefreshTimer: NodeJS.Timeout | null = null;

/** トークン有効期限（ミリ秒） */
let tokenExpiresOn: number | null = null;

/**
 * 環境変数から認証方式を取得
 *
 * @returns 認証方式（デフォルト: password）
 */
function getAuthMethod(): DbAuthMethod {
  const authMethod = process.env.DB_AUTH_METHOD?.toLowerCase();

  if (authMethod === DbAuthMethod.ENTRA_ID) {
    return DbAuthMethod.ENTRA_ID;
  }

  return DbAuthMethod.PASSWORD;
}

/**
 * Azure Entra ID 認証用の DATABASE_URL を生成
 *
 * @returns トークン付き DATABASE_URL
 */
async function buildDatabaseUrlWithToken(): Promise<string> {
  const baseUrl = process.env.DATABASE_URL || "";

  // 既存のパスワードパラメータを削除
  const urlWithoutPassword = baseUrl.replace(/password=[^&]*&?/, "");

  // トークンを取得
  const tokenResponse = await getAzureAccessTokenString();

  // トークン有効期限を保存（現在時刻 + 55分）
  tokenExpiresOn = Date.now() + 55 * 60 * 1000;

  // トークンを追加
  const separator = urlWithoutPassword.includes("?") ? "&" : "?";
  return `${urlWithoutPassword}${separator}password=${tokenResponse}`;
}

/**
 * Prismaクライアントを初期化
 * アプリケーション起動時に1度だけ呼び出す必要があります
 *
 * @returns 初期化された Prisma Client
 */
export async function initializePrismaClient(): Promise<PrismaClient> {
  // 既に初期化済みの場合は何もしない
  if (prismaInstance) {
    console.log("[Prisma] Already initialized, skipping...");
    return prismaInstance;
  }

  const authMethod = getAuthMethod();

  console.log(`[Prisma] Initializing with auth method: ${authMethod}`);

  let databaseUrl = process.env.DATABASE_URL;

  // Entra ID 認証の場合、トークン付き URL を生成
  if (authMethod === DbAuthMethod.ENTRA_ID) {
    console.log("[Prisma] Using Azure Entra ID authentication");
    databaseUrl = await buildDatabaseUrlWithToken();
  } else {
    console.log("[Prisma] Using password authentication");
  }

  // Prisma Client を初期化
  const prisma = new PrismaClient({
    datasources: {
      db: {
        url: databaseUrl,
      },
    },
  });

  // Entra ID 認証の場合、トークンリフレッシュタイマーを設定
  if (authMethod === DbAuthMethod.ENTRA_ID) {
    // トークンリフレッシュタイマーを設定（50分ごと）
    if (tokenRefreshTimer) {
      clearInterval(tokenRefreshTimer);
    }

    tokenRefreshTimer = setInterval(
      async () => {
        try {
          console.log("[Prisma] Checking token expiration...");

          if (tokenExpiresOn && isTokenExpired(tokenExpiresOn, 10)) {
            console.log("[Prisma] Token is about to expire. Refreshing...");

            // トークンをリフレッシュ
            const newUrl = await buildDatabaseUrlWithToken();
            process.env.DATABASE_URL = newUrl;

            // 再接続
            await prisma.$disconnect();
            await prisma.$connect();

            console.log("[Prisma] Token refreshed and reconnected successfully");
          }
        } catch (error) {
          console.error("[Prisma] Token refresh failed:", error);
        }
      },
      50 * 60 * 1000,
    ); // 50分ごと
  }

  prismaInstance = prisma;
  return prisma;
}

/**
 * Prismaクライアントを取得する関数（同期）
 * initializePrismaClient() を事前に呼び出しておく必要があります
 * テスト環境では、モックされたクライアントを返すことができる
 *
 * @throws prismaInstance が初期化されていない場合
 */
export function getPrismaClient(): PrismaClient {
  if (!prismaInstance) {
    throw new Error(
      "[Prisma] Client is not initialized. Call initializePrismaClient() first.",
    );
  }
  return prismaInstance;
}

/**
 * Prismaクライアントを設定する関数（主にテスト用）
 */
export function setPrismaClient(client: PrismaClient): void {
  prismaInstance = client;
}

/**
 * Prismaクライアントをリセットする関数（主にテスト用）
 */
export function resetPrismaClient(): void {
  if (tokenRefreshTimer) {
    clearInterval(tokenRefreshTimer);
    tokenRefreshTimer = null;
  }
  tokenExpiresOn = null;
  prismaInstance = null;
}

/**
 * Prismaクライアントを切断する関数（アプリケーション終了時に使用）
 */
export async function disconnectPrismaClient(): Promise<void> {
  if (tokenRefreshTimer) {
    clearInterval(tokenRefreshTimer);
    tokenRefreshTimer = null;
  }
  tokenExpiresOn = null;
  if (prismaInstance) {
    await prismaInstance.$disconnect();
    prismaInstance = null;
    console.log("[Prisma] Client disconnected successfully");
  }
}
