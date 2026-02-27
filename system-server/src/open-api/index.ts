/** OpenAPI 仕様書を定義する */
export const openAPISpec = {
  openapi: "3.0.0",
  info: {
    title: "AI Agent System Server API",
    version: "1.0.0",
    description: "AI Agent System ServerのAPI仕様書",
  },
  servers: [
    {
      url: "http://localhost:3755",
      description: "開発環境",
    },
  ],
  components: {
    securitySchemes: {
      Bearer: {
        type: "http",
        scheme: "bearer",
        bearerFormat: "JWT",
      },
    },
    schemas: {
      User: {
        type: "object",
        properties: {
          userId: { type: "string" },
          email: { type: "string", format: "email" },
          name: { type: "string" },
          affiliation: { type: "string", nullable: true },
          position: { type: "string", nullable: true },
          createdAt: { type: "string", format: "date-time" },
          updatedAt: { type: "string", format: "date-time" },
        },
      },
      PatentSearchThread: {
        type: "object",
        properties: {
          patentSearchThreadId: { type: "string", format: "uuid" },
          userId: { type: "string", format: "uuid" },
          title: { type: "string" },
          query: { type: "string" },
          compareNumber: { type: "integer" },
          searchStatus: {
            type: "string",
            enum: ["PENDING", "COMPLETED", "FAILED"],
          },
          maxScore: { type: "number", format: "decimal" },
          judgmentSummary: { type: "string" },
          createdAt: { type: "string", format: "date-time" },
          updatedAt: { type: "string", format: "date-time" },
        },
      },
      PatentClearance: {
        type: "object",
        properties: {
          patentClearanceId: { type: "string", format: "uuid" },
          userId: { type: "string", format: "uuid" },
          patentSearchThreadId: { type: "string", format: "uuid" },
          patentId: { type: "string" },
          similarity: { type: "number", format: "decimal" },
          patentClearanceLevel: {
            type: "string",
            enum: ["HIGH", "MEDIUM", "LOW", "NONE"],
          },
          judgmentReason: { type: "string" },
          createdAt: { type: "string", format: "date-time" },
          updatedAt: { type: "string", format: "date-time" },
        },
      },
      SuccessResponse: {
        type: "object",
        properties: {
          success: { type: "boolean" },
          message: { type: "string" },
        },
      },
      ErrorResponse: {
        type: "object",
        properties: {
          success: { type: "boolean" },
          message: { type: "string" },
        },
      },
      Thread: {
        type: "object",
        properties: {
          threadId: { type: "string", format: "uuid" },
          userId: { type: "string", format: "uuid" },
          title: { type: "string" },
          createdAt: { type: "string", format: "date-time" },
          updatedAt: { type: "string", format: "date-time" },
        },
      },
      ThreadRes: {
        type: "object",
        properties: {
          threadId: { type: "string", format: "uuid" },
          title: { type: "string" },
          createdAt: { type: "string", format: "date-time" },
          updatedAt: { type: "string", format: "date-time" },
        },
      },
      ThreadListRes: {
        type: "object",
        properties: {
          threads: {
            type: "array",
            items: { $ref: "#/components/schemas/ThreadRes" },
          },
        },
      },
      Message: {
        type: "object",
        properties: {
          messageId: { type: "string", format: "uuid" },
          userId: { type: "string", format: "uuid" },
          threadId: { type: "string", format: "uuid" },
          sender: {
            type: "string",
            enum: ["USER", "AI"],
          },
          content: { type: "string" },
          createdAt: { type: "string", format: "date-time" },
          updatedAt: { type: "string", format: "date-time" },
        },
      },
      MessageRes: {
        type: "object",
        properties: {
          messageId: { type: "string", format: "uuid" },
          content: { type: "string" },
          sender: {
            type: "string",
            enum: ["USER", "AI"],
          },
          createdAt: { type: "string", format: "date-time" },
        },
      },
      MessageResList: {
        type: "object",
        properties: {
          messages: {
            type: "array",
            items: { $ref: "#/components/schemas/MessageRes" },
          },
        },
      },
      QA: {
        type: "object",
        properties: {
          id: { type: "string", format: "uuid" },
          question: { type: "string" },
          answer: { type: "string" },
          source: { type: "string" },
          category: { type: "string", nullable: true },
          assumption: { type: "string", nullable: true },
          targetMaterial: { type: "string", nullable: true },
          indexing_status: { type: "string", enum: ["PENDING", "PROCESSING", "COMPLETED", "FAILED"] },
          retry_count: { type: "integer" },
          indexed: { type: "boolean" },
          created_at: { type: "string", format: "date-time" },
          updated_at: { type: "string", format: "date-time" },
        },
      },
      Enquiry: {
        type: "object",
        properties: {
          question: { type: "string" },
          answer: { type: "string" },
          sources: {
            type: "array",
            items: {
              type: "object",
              properties: {
                question: { type: "string" },
                answer: { type: "string" },
                similarity: { type: "number" },
              },
            },
          },
        },
      },
    },
  },
  paths: {
    "/users/register": {
      post: {
        tags: ["Users"],
        summary: "ユーザー登録",
        description: "新しいユーザーを登録します",
        requestBody: {
          required: true,
          content: {
            "application/json": {
              schema: {
                type: "object",
                required: ["email", "password", "name"],
                properties: {
                  email: { type: "string", format: "email" },
                  password: { type: "string", minLength: 8 },
                  name: { type: "string" },
                  affiliation: { type: "string" },
                  position: { type: "string" },
                },
              },
            },
          },
        },
        responses: {
          200: {
            description: "ユーザー登録成功",
            content: {
              "application/json": {
                schema: {
                  type: "object",
                  properties: {
                    success: { type: "boolean" },
                    user: { $ref: "#/components/schemas/User" },
                  },
                },
              },
            },
          },
          400: {
            description: "バリデーションエラーまたは登録失敗",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ErrorResponse" },
              },
            },
          },
          500: {
            description: "サーバーエラー",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ErrorResponse" },
              },
            },
          },
        },
      },
    },
    "/users/login": {
      post: {
        tags: ["Users"],
        summary: "ユーザーログイン",
        description: "ユーザーがログインしてHTTPOnly Cookieで認証を設定します",
        requestBody: {
          required: true,
          content: {
            "application/json": {
              schema: {
                type: "object",
                required: ["email", "password"],
                properties: {
                  email: { type: "string", format: "email" },
                  password: { type: "string" },
                },
              },
            },
          },
        },
        responses: {
          200: {
            description: "ログイン成功",
            headers: {
              "Set-Cookie": {
                description: "HTTPOnly認証Cookie",
                schema: {
                  type: "string",
                  example:
                    "authToken=jwt.token.here; HttpOnly; Secure; SameSite=Strict; Max-Age=604800; Path=/",
                },
              },
            },
            content: {
              "application/json": {
                schema: {
                  type: "object",
                  properties: {
                    success: { type: "boolean" },
                    user: { $ref: "#/components/schemas/User" },
                    message: { type: "string" },
                  },
                },
              },
            },
          },
          400: {
            description: "認証失敗",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ErrorResponse" },
              },
            },
          },
          500: {
            description: "サーバーエラー",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ErrorResponse" },
              },
            },
          },
        },
      },
    },
    "/users/logout": {
      post: {
        tags: ["Users"],
        summary: "ユーザーログアウト",
        description:
          "ユーザーをログアウトし、認証Cookieをクリアします（認証必須）",
        security: [{ Bearer: [] }],
        responses: {
          200: {
            description: "ログアウト成功",
            headers: {
              "Set-Cookie": {
                description: "認証Cookieクリア",
                schema: {
                  type: "string",
                  example:
                    "authToken=; HttpOnly; Secure; SameSite=Strict; Max-Age=0; Path=/",
                },
              },
            },
            content: {
              "application/json": {
                schema: {
                  type: "object",
                  properties: {
                    success: { type: "boolean" },
                    message: { type: "string" },
                  },
                },
              },
            },
          },
          401: {
            description: "認証エラー",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ErrorResponse" },
              },
            },
          },
          500: {
            description: "サーバーエラー",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ErrorResponse" },
              },
            },
          },
        },
      },
    },
    "/users/refresh": {
      post: {
        tags: ["Users"],
        summary: "トークンリフレッシュ",
        description:
          "認証トークンをリフレッシュして新しいHTTPOnly Cookieを設定します（認証必須）",
        security: [{ Bearer: [] }],
        responses: {
          200: {
            description: "トークンリフレッシュ成功",
            headers: {
              "Set-Cookie": {
                description: "新しいHTTPOnly認証Cookie",
                schema: {
                  type: "string",
                  example:
                    "authToken=new.jwt.token.here; HttpOnly; Secure; SameSite=Strict; Max-Age=604800; Path=/",
                },
              },
            },
            content: {
              "application/json": {
                schema: {
                  type: "object",
                  properties: {
                    success: { type: "boolean" },
                    message: { type: "string" },
                  },
                },
              },
            },
          },
          401: {
            description: "認証エラー",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ErrorResponse" },
              },
            },
          },
          404: {
            description: "ユーザーが見つかりません",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ErrorResponse" },
              },
            },
          },
          500: {
            description: "サーバーエラー",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ErrorResponse" },
              },
            },
          },
        },
      },
    },
    "/users/{userId}": {
      get: {
        tags: ["Users"],
        summary: "ユーザー情報取得",
        description:
          "指定されたユーザーIDのユーザー情報を取得します（認証必須）",
        security: [{ Bearer: [] }],
        parameters: [
          {
            name: "userId",
            in: "path",
            required: true,
            schema: { type: "string" },
            description: "ユーザーID",
          },
        ],
        responses: {
          200: {
            description: "ユーザー情報取得成功",
            content: {
              "application/json": {
                schema: {
                  type: "object",
                  properties: {
                    success: { type: "boolean" },
                    user: { $ref: "#/components/schemas/User" },
                  },
                },
              },
            },
          },
          401: {
            description: "認証エラー",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ErrorResponse" },
              },
            },
          },
          404: {
            description: "ユーザーが見つかりません",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ErrorResponse" },
              },
            },
          },
          500: {
            description: "サーバーエラー",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ErrorResponse" },
              },
            },
          },
        },
      },
      put: {
        tags: ["Users"],
        summary: "ユーザー情報更新",
        description:
          "指定されたユーザーIDのユーザー情報を更新します（認証必須）",
        security: [{ Bearer: [] }],
        parameters: [
          {
            name: "userId",
            in: "path",
            required: true,
            schema: { type: "string" },
            description: "ユーザーID",
          },
        ],
        requestBody: {
          required: true,
          content: {
            "application/json": {
              schema: {
                type: "object",
                properties: {
                  name: { type: "string" },
                  affiliation: { type: "string" },
                  position: { type: "string" },
                },
              },
            },
          },
        },
        responses: {
          200: {
            description: "ユーザー情報更新成功",
            content: {
              "application/json": {
                schema: {
                  type: "object",
                  properties: {
                    success: { type: "boolean" },
                    user: { $ref: "#/components/schemas/User" },
                  },
                },
              },
            },
          },
          400: {
            description: "バリデーションエラーまたは更新失敗",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ErrorResponse" },
              },
            },
          },
          401: {
            description: "認証エラー",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ErrorResponse" },
              },
            },
          },
          500: {
            description: "サーバーエラー",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ErrorResponse" },
              },
            },
          },
        },
      },
    },
    "/users/{userId}/password": {
      put: {
        tags: ["Users"],
        summary: "パスワード変更",
        description: "指定されたユーザーIDのパスワードを変更します（認証必須）",
        security: [{ Bearer: [] }],
        parameters: [
          {
            name: "userId",
            in: "path",
            required: true,
            schema: { type: "string" },
            description: "ユーザーID",
          },
        ],
        requestBody: {
          required: true,
          content: {
            "application/json": {
              schema: {
                type: "object",
                required: ["currentPassword", "newPassword"],
                properties: {
                  currentPassword: { type: "string" },
                  newPassword: { type: "string", minLength: 8 },
                },
              },
            },
          },
        },
        responses: {
          200: {
            description: "パスワード変更成功",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/SuccessResponse" },
              },
            },
          },
          400: {
            description: "バリデーションエラーまたは変更失敗",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ErrorResponse" },
              },
            },
          },
          401: {
            description: "認証エラー",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ErrorResponse" },
              },
            },
          },
          500: {
            description: "サーバーエラー",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ErrorResponse" },
              },
            },
          },
        },
      },
    },
    "/threads": {
      get: {
        tags: ["Threads"],
        summary: "スレッド一覧取得",
        description: "認証されたユーザーのスレッド一覧を取得します（認証必須）",
        security: [{ Bearer: [] }],
        responses: {
          200: {
            description: "スレッド一覧取得成功",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ThreadListRes" },
              },
            },
          },
          401: {
            description: "認証エラー",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ErrorResponse" },
              },
            },
          },
          500: {
            description: "サーバーエラー",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ErrorResponse" },
              },
            },
          },
        },
      },
      post: {
        tags: ["Threads"],
        summary: "新規スレッド作成",
        description: "新しいスレッドを作成します（認証必須）",
        security: [{ Bearer: [] }],
        requestBody: {
          required: true,
          content: {
            "application/json": {
              schema: {
                type: "object",
                properties: {
                  title: { type: "string" },
                },
              },
            },
          },
        },
        responses: {
          200: {
            description: "スレッド作成成功",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ThreadRes" },
              },
            },
          },
          400: {
            description: "バリデーションエラー",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ErrorResponse" },
              },
            },
          },
          401: {
            description: "認証エラー",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ErrorResponse" },
              },
            },
          },
          500: {
            description: "サーバーエラー",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ErrorResponse" },
              },
            },
          },
        },
      },
    },
    "/threads/{threadId}": {
      get: {
        tags: ["Threads"],
        summary: "スレッド詳細取得",
        description:
          "指定されたスレッドIDのスレッド詳細を取得します（認証必須）",
        security: [{ Bearer: [] }],
        parameters: [
          {
            name: "threadId",
            in: "path",
            required: true,
            schema: { type: "string", format: "uuid" },
            description: "スレッドID",
          },
        ],
        responses: {
          200: {
            description: "スレッド詳細取得成功",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ThreadRes" },
              },
            },
          },
          401: {
            description: "認証エラー",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ErrorResponse" },
              },
            },
          },
          404: {
            description: "スレッドが見つかりません",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ErrorResponse" },
              },
            },
          },
          500: {
            description: "サーバーエラー",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ErrorResponse" },
              },
            },
          },
        },
      },
      patch: {
        tags: ["Threads"],
        summary: "スレッドタイトル更新",
        description: "指定されたスレッドIDのタイトルを更新します（認証必須）",
        security: [{ Bearer: [] }],
        parameters: [
          {
            name: "threadId",
            in: "path",
            required: true,
            schema: { type: "string", format: "uuid" },
            description: "スレッドID",
          },
        ],
        requestBody: {
          required: true,
          content: {
            "application/json": {
              schema: {
                type: "object",
                required: ["title"],
                properties: {
                  title: { type: "string" },
                },
              },
            },
          },
        },
        responses: {
          200: {
            description: "スレッドタイトル更新成功",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ThreadRes" },
              },
            },
          },
          400: {
            description: "バリデーションエラー",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ErrorResponse" },
              },
            },
          },
          401: {
            description: "認証エラー",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ErrorResponse" },
              },
            },
          },
          404: {
            description: "スレッドが見つかりません",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ErrorResponse" },
              },
            },
          },
          500: {
            description: "サーバーエラー",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ErrorResponse" },
              },
            },
          },
        },
      },
    },
    "/threads/{threadId}/messages": {
      get: {
        tags: ["Messages"],
        summary: "スレッド内のメッセージ一覧取得",
        description:
          "指定されたスレッドIDのメッセージ一覧を取得します（認証必須）",
        security: [{ Bearer: [] }],
        parameters: [
          {
            name: "threadId",
            in: "path",
            required: true,
            schema: { type: "string", format: "uuid" },
            description: "スレッドID",
          },
        ],
        responses: {
          200: {
            description: "メッセージ一覧取得成功",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/MessageResList" },
              },
            },
          },
          401: {
            description: "認証エラー",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ErrorResponse" },
              },
            },
          },
          404: {
            description: "スレッドが見つかりません",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ErrorResponse" },
              },
            },
          },
          500: {
            description: "サーバーエラー",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ErrorResponse" },
              },
            },
          },
        },
      },
      post: {
        tags: ["Messages"],
        summary: "メッセージ作成（AI応答も生成）",
        description:
          "指定されたスレッドにメッセージを作成し、AI応答も生成します（認証必須）",
        security: [{ Bearer: [] }],
        parameters: [
          {
            name: "threadId",
            in: "path",
            required: true,
            schema: { type: "string", format: "uuid" },
            description: "スレッドID",
          },
        ],
        requestBody: {
          required: true,
          content: {
            "application/json": {
              schema: {
                type: "object",
                required: ["content"],
                properties: {
                  content: { type: "string" },
                  agentType: {
                    type: "string",
                    enum: [
                      "CHAT_AI",
                      "PATENT_SEARCH",
                      "PATENT_WORD_SEARCH",
                      "PATENT_STRUCTURE_TABLE",
                      "PATENT_CLEARANCE",
                      "PATENT_WHITESPACE",
                      "PATENT_WHITESPACE_V2",
                      "KEYWORD_CLEARANCE",
                      "TS_AGENT",
                    ],
                    description: "AI Agent Type",
                  },
                  agentOptions: {
                    type: "object",
                    description: "Optional parameters for specific agents",
                  },
                },
              },
              example: {
                content: "what is ai",
                agentType: "TS_AGENT"
              },
            },
          },
        },
        responses: {
          200: {
            description:
              "メッセージ作成成功（ユーザーメッセージとAI応答の配列）",
            content: {
              "application/json": {
                schema: {
                  type: "array",
                  items: { $ref: "#/components/schemas/MessageRes" },
                },
              },
            },
          },
          400: {
            description: "バリデーションエラー",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ErrorResponse" },
              },
            },
          },
          401: {
            description: "認証エラー",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ErrorResponse" },
              },
            },
          },
          404: {
            description: "スレッドが見つかりません",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ErrorResponse" },
              },
            },
          },
          500: {
            description: "サーバーエラー",
            content: {
              "application/json": {
                schema: { $ref: "#/components/schemas/ErrorResponse" },
              },
            },
          },
        },
      },
    },
    "/qa-masters": {
      get: {
        tags: ["QA"],
        summary: "QA一覧取得",
        description: "Q&Aレコード一覧を取得します（認証必須）",
        security: [{ Bearer: [] }],
        parameters: [
          { name: "page", in: "query", schema: { type: "integer", default: 1 } },
          { name: "page_size", in: "query", schema: { type: "integer", default: 20, maximum: 100 } },
          { name: "search", in: "query", schema: { type: "string" } },
          { name: "userId", in: "query", schema: { type: "string" } },
        ],
        responses: {
          200: {
            description: "QA一覧取得成功",
            content: {
              "application/json": {
                schema: {
                  type: "object",
                  properties: {
                    status: { type: "string" },
                    data: { type: "array", items: { $ref: "#/components/schemas/QA" } },
                    total: { type: "integer" },
                    page: { type: "integer" },
                    page_size: { type: "integer" },
                  },
                },
              },
            },
          },
          401: { description: "認証エラー", content: { "application/json": { schema: { $ref: "#/components/schemas/ErrorResponse" } } } },
          500: { description: "サーバーエラー", content: { "application/json": { schema: { $ref: "#/components/schemas/ErrorResponse" } } } },
        },
      },
      post: {
        tags: ["QA"],
        summary: "QA作成",
        description: "新しいQ&Aレコードを作成します（認証必須）",
        security: [{ Bearer: [] }],
        requestBody: {
          required: true,
          content: {
            "application/json": {
              schema: {
                type: "object",
                required: ["question", "answer"],
                properties: {
                  question: { type: "string", minLength: 10, maxLength: 1000 },
                  answer: { type: "string", minLength: 20, maxLength: 4000 },
                  source: { type: "string", default: "MANUAL" },
                  category: { type: "string" },
                  assumption: { type: "string" },
                  targetMaterial: { type: "string" },
                },
              },
              example: {
                question: "What is the melting point of aluminum?",
                answer: "The melting point of aluminum is approximately 660.3°C (1220.5°F). This relatively low melting point makes aluminum easy to cast and work with in various manufacturing processes.",
                source: "MANUAL",
                category: "Material Properties",
                assumption: "Pure aluminum at standard atmospheric pressure",
                targetMaterial: "Aluminum (Al)"
              },
            },
          },
        },
        responses: {
          201: {
            description: "QA作成成功",
            content: { "application/json": { schema: { type: "object", properties: { status: { type: "string" }, data: { $ref: "#/components/schemas/QA" } } } } },
          },
          400: { description: "バリデーションエラー", content: { "application/json": { schema: { $ref: "#/components/schemas/ErrorResponse" } } } },
          401: { description: "認証エラー", content: { "application/json": { schema: { $ref: "#/components/schemas/ErrorResponse" } } } },
          500: { description: "サーバーエラー", content: { "application/json": { schema: { $ref: "#/components/schemas/ErrorResponse" } } } },
        },
      },
    },
    "/qa-masters/{id}": {
      get: {
        tags: ["QA"],
        summary: "QA取得",
        description: "指定されたIDのQ&Aレコードを取得します（認証必須）",
        security: [{ Bearer: [] }],
        parameters: [{ name: "id", in: "path", required: true, schema: { type: "string", format: "uuid" } }],
        responses: {
          200: { description: "QA取得成功", content: { "application/json": { schema: { type: "object", properties: { status: { type: "string" }, data: { $ref: "#/components/schemas/QA" } } } } } },
          401: { description: "認証エラー", content: { "application/json": { schema: { $ref: "#/components/schemas/ErrorResponse" } } } },
          404: { description: "QAが見つかりません", content: { "application/json": { schema: { $ref: "#/components/schemas/ErrorResponse" } } } },
          500: { description: "サーバーエラー", content: { "application/json": { schema: { $ref: "#/components/schemas/ErrorResponse" } } } },
        },
      },
      patch: {
        tags: ["QA"],
        summary: "QA更新",
        description: "指定されたIDのQ&Aレコードを更新します（認証必須）",
        security: [{ Bearer: [] }],
        parameters: [{ name: "id", in: "path", required: true, schema: { type: "string", format: "uuid" } }],
        requestBody: {
          required: true,
          content: {
            "application/json": {
              schema: {
                type: "object",
                properties: {
                  question: { type: "string", minLength: 10, maxLength: 1000 },
                  answer: { type: "string", minLength: 20, maxLength: 4000 },
                  category: { type: "string" },
                  assumption: { type: "string" },
                  targetMaterial: { type: "string" },
                },
              },
              example: {
                question: "What is the melting point of pure aluminum?",
                answer: "The melting point of pure aluminum is approximately 660.3°C (1220.5°F) at standard atmospheric pressure. This property makes it suitable for various industrial applications.",
                category: "Material Properties",
                assumption: "99.99% pure aluminum at 1 atm pressure",
                targetMaterial: "Aluminum (Al) - 99.99% purity"
              },
            },
          },
        },
        responses: {
          200: { description: "QA更新成功", content: { "application/json": { schema: { type: "object", properties: { status: { type: "string" }, data: { $ref: "#/components/schemas/QA" } } } } } },
          400: { description: "バリデーションエラー", content: { "application/json": { schema: { $ref: "#/components/schemas/ErrorResponse" } } } },
          401: { description: "認証エラー", content: { "application/json": { schema: { $ref: "#/components/schemas/ErrorResponse" } } } },
          404: { description: "QAが見つかりません", content: { "application/json": { schema: { $ref: "#/components/schemas/ErrorResponse" } } } },
          500: { description: "サーバーエラー", content: { "application/json": { schema: { $ref: "#/components/schemas/ErrorResponse" } } } },
        },
      },
      delete: {
        tags: ["QA"],
        summary: "QA削除",
        description: "指定されたIDのQ&Aレコードを削除します（認証必須）",
        security: [{ Bearer: [] }],
        parameters: [{ name: "id", in: "path", required: true, schema: { type: "string", format: "uuid" } }],
        responses: {
          200: { description: "QA削除成功", content: { "application/json": { schema: { type: "object", properties: { status: { type: "string" }, message: { type: "string" } } } } } },
          401: { description: "認証エラー", content: { "application/json": { schema: { $ref: "#/components/schemas/ErrorResponse" } } } },
          404: { description: "QAが見つかりません", content: { "application/json": { schema: { $ref: "#/components/schemas/ErrorResponse" } } } },
          500: { description: "サーバーエラー", content: { "application/json": { schema: { $ref: "#/components/schemas/ErrorResponse" } } } },
        },
      },
    },
    "/embeddings/write": {
      post: {
        tags: ["Embeddings"],
        summary: "Write Embedding Vector",
        description: "Write Q&A data to vector database (authentication required)",
        security: [{ Bearer: [] }],
        requestBody: {
          required: true,
          content: {
            "application/json": {
              schema: {
                type: "object",
                required: ["question", "answer"],
                properties: {
                  question: { type: "string", minLength: 1 },
                  answer: { type: "string", minLength: 1 },
                  source: { type: "string" },
                  category: { type: "string" },
                },
              },
            },
          },
        },
        responses: {
          201: { description: "Write successful", content: { "application/json": { schema: { type: "object", properties: { status: { type: "string" }, data: { type: "object", properties: { chunkId: { type: "string" } } } } } } } },
          400: { description: "Validation error", content: { "application/json": { schema: { $ref: "#/components/schemas/ErrorResponse" } } } },
          401: { description: "Authentication error", content: { "application/json": { schema: { $ref: "#/components/schemas/ErrorResponse" } } } },
          500: { description: "Server error", content: { "application/json": { schema: { $ref: "#/components/schemas/ErrorResponse" } } } },
        },
      },
    },
    "/embeddings/read/{chunkId}": {
      get: {
        tags: ["Embeddings"],
        summary: "Read Embedding Vector",
        description: "Read data from vector database (authentication required)",
        security: [{ Bearer: [] }],
        parameters: [{ name: "chunkId", in: "path", required: true, schema: { type: "string" } }],
        responses: {
          200: { description: "Read successful", content: { "application/json": { schema: { type: "object", properties: { status: { type: "string" }, data: { type: "object" } } } } } },
          401: { description: "Authentication error", content: { "application/json": { schema: { $ref: "#/components/schemas/ErrorResponse" } } } },
          404: { description: "Data not found", content: { "application/json": { schema: { $ref: "#/components/schemas/ErrorResponse" } } } },
          500: { description: "Server error", content: { "application/json": { schema: { $ref: "#/components/schemas/ErrorResponse" } } } },
        },
      },
    },
    "/enquiries": {
      post: {
        tags: ["Enquiries"],
        summary: "FAQ Enquiry",
        description: "Ask a question and get AI-generated answer from knowledge base (authentication required)",
        security: [{ Bearer: [] }],
        requestBody: {
          required: true,
          content: {
            "application/json": {
              schema: {
                type: "object",
                required: ["question"],
                properties: {
                  question: { type: "string", minLength: 10, maxLength: 1000 },
                },
              },
              example: {
                question: "What is the melting point of aluminum?",
              },
            },
          },
        },
        responses: {
          201: {
            description: "Enquiry processed successfully",
            content: {
              "application/json": {
                schema: {
                  type: "object",
                  properties: {
                    success: { type: "boolean" },
                    message: { type: "string" },
                    data: { $ref: "#/components/schemas/Enquiry" },
                  },
                },
              },
            },
          },
          400: { description: "Validation error", content: { "application/json": { schema: { $ref: "#/components/schemas/ErrorResponse" } } } },
          401: { description: "Authentication error", content: { "application/json": { schema: { $ref: "#/components/schemas/ErrorResponse" } } } },
          503: { description: "AI Agent Server unavailable", content: { "application/json": { schema: { $ref: "#/components/schemas/ErrorResponse" } } } },
          500: { description: "Server error", content: { "application/json": { schema: { $ref: "#/components/schemas/ErrorResponse" } } } },
        },
      },
    },
  },
  tags: [
    { name: "Users", description: "User management" },
    { name: "Threads", description: "Thread management" },
    { name: "Messages", description: "Message management" },
    { name: "QA", description: "Q&A management" },
    { name: "Embeddings", description: "Vector embedding operations" },
    { name: "Enquiries", description: "FAQ enquiry system" },
  ],
};
