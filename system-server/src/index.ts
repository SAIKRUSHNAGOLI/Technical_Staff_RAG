import { serve } from "@hono/node-server";
import { Hono } from "hono";
import { secureHeaders } from "hono/secure-headers";
import * as dotenv from "dotenv";
import { swaggerUI } from "@hono/swagger-ui";
import { openAPISpec } from "./open-api/index.js";
import { basicAuthRouter } from "./apis/basicAuth.js";
import userRouter from "./apis/user.js";
import threadRouter from "./apis/thread.js";
import { patentSearchRouter } from "./apis/patentSearch.js";
import patentWordSearchRouter from "./apis/patentWordSearch.js";
import { patentStructureTableRouter } from "./apis/patentStructureTable.js";
import { patentClearanceRouter } from "./apis/patentClearance.js";
import { keywordClearanceRouter } from "./apis/keywordClearance.js";
import { initializePrismaClient } from "./libs/prisma.js";
import { patentWhitespaceRouter } from "./apis/patentWhitespace.js";
import { patentWhitespaceV2Router } from "./apis/patentWhitespaceV2.js";

import { qaMasterRouter } from "./apis/qaMaster.js";
import { embeddingRouter } from "./apis/embedding.js";
import { enquiryRouter } from "./apis/enquiry.js";
import { initializeConfig } from "./config/index.js";
import { validateRequiredEnvVars } from "./config/validateEnv.js";
import { cors } from "hono/cors";


/** 環境変数を読み込む */
dotenv.config({ path: `.env` });

/** 必須環境変数の検証 */
validateRequiredEnvVars();

initializeConfig();

/** Prisma Client を初期化（DB認証方式に応じて初期化） */


await initializePrismaClient();

const app = new Hono();
app.use(
  "/*",
  cors({
    origin: ["http://localhost:3333"],
    credentials: true,
  })
);

app.use(
  "/*",
  secureHeaders({
    contentSecurityPolicy: {
      defaultSrc: ["'self'"],
      scriptSrc: ["'self'", "'unsafe-inline'", ...(process.env.NODE_ENV === 'dev' ? ["https://cdn.jsdelivr.net"] : [])],
      styleSrc: ["'self'", "'unsafe-inline'", ...(process.env.NODE_ENV === 'dev' ? ["https://cdn.jsdelivr.net"] : [])],
      imgSrc: ["'self'", "data:", "https:"],
      connectSrc: ["'self'"],
      fontSrc: ["'self'", ...(process.env.NODE_ENV === 'dev' ? ["https://cdn.jsdelivr.net"] : [])],
      objectSrc: ["'none'"],
      mediaSrc: ["'self'"],
      frameSrc: ["'self'"],
    },
    crossOriginEmbedderPolicy: false, // Swagger UI用に無効化
  })
);

// セキュリティヘッダーの設定
app.use(
  "/*",
  secureHeaders({
    contentSecurityPolicy: {
      defaultSrc: ["'self'"],
      scriptSrc: ["'self'", "'unsafe-inline'"],
      styleSrc: ["'self'", "'unsafe-inline'"],
      imgSrc: ["'self'", "data:", "https:"],
      connectSrc: ["'self'"],
      fontSrc: ["'self'"],
      objectSrc: ["'none'"],
      mediaSrc: ["'self'"],
      frameSrc: ["'self'"],
    },
    crossOriginEmbedderPolicy: false, // Swagger UI用に無効化
  })
);

// Note: CORS設定はnginxで管理しているため、ここでは設定しない
// nginx経由でのアクセスのみをサポートする構成

// ヘルスチェック用のルート
app.get("/", (c) => {
  return c.text("Hello Hono!");
});

// 環境変数のテスト
console.log("Hono Server環境", process.env.NODE_ENV);
console.log("Hono Serverポート", process.env.PORT);
console.log("Hono ServerデータベースURL", process.env.DATABASE_URL);
console.log("Hono ServerフロントエンドURL", process.env.FRONT_APP_URL);
console.log("Hono Server AI Agent URL", process.env.AI_AGENT_SERVER_URL);

// ----- Routes -----
app.route("/basic-auth", basicAuthRouter);
app.route("/users", userRouter);
app.route("/threads", threadRouter);
app.route("/patent-search", patentSearchRouter);
app.route("/patent-word-search", patentWordSearchRouter);
app.route("/patent-structure-table", patentStructureTableRouter);
app.route("/patent-clearance", patentClearanceRouter);
app.route("/keyword-clearance", keywordClearanceRouter);
app.route("/patent-whitespace", patentWhitespaceRouter);
app.route("/patent-whitespace-v2", patentWhitespaceV2Router);
app.route("/qa-masters", qaMasterRouter);
app.route("/embeddings", embeddingRouter);
app.route("/enquiries", enquiryRouter);

// OpenAPI 仕様書のエンドポイント
app.get("/doc", (c) => {
  return c.json(openAPISpec);
});

// Swagger UI のエンドポイント
app.get("/ui", swaggerUI({ url: "/doc" }));

// 環境変数PORTを使用するか、デフォルト値を設定
const port = 3755;

serve(
  {
    fetch: app.fetch,
    port: port,
  },
  (info) => {
    console.log(`Server is running on http://localhost:${info.port}`);
    console.log(`Swagger UI is available at http://localhost:${info.port}/ui`);
    console.log(
      `OpenAPI spec is available at http://localhost:${info.port}/doc`
    );
  }
);
