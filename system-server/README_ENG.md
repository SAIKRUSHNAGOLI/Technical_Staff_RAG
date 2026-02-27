# System Server - English Documentation

## Overview

**System Server** is the core backend service for the Acompany ODC AI Agent Application. It's built with **Hono**, a ultra-fast modern Node.js web framework, and handles authentication, database management, and AI Agent orchestration.

## 🚀 Tech Stack

| Component | Technology | Version |
|-----------|-----------|---------|
| **Framework** | Hono | 4.7+ |
| **Runtime** | Node.js | 20+ |
| **Language** | TypeScript | 5.8+ |
| **Database** | PostgreSQL | 13+ |
| **ORM** | Prisma | 6.5+ |
| **Validation** | Zod | 3.24+ |
| **Authentication** | JWT, OAuth2 | - |
| **API Docs** | Swagger UI | Auto-generated |
| **Testing** | Vitest | 3.1+ |

## 📁 Project Structure

```
system-server/
├── src/
│   ├── apis/                    # API route handlers
│   │   ├── basicAuth.ts        # Basic authentication
│   │   ├── user.ts             # User management
│   │   ├── thread.ts           # Thread management
│   │   ├── patentSearch.ts     # Patent search API
│   │   ├── patentWordSearch.ts # Patent word search
│   │   ├── patentStructureTable.ts # Patent structure analysis
│   │   ├── patentClearance.ts  # Patent clearance analysis
│   │   ├── keywordClearance.ts # Keyword/trademark clearance
│   │   ├── patentWhitespace.ts # Patent whitespace (V1)
│   │   └── patentWhitespaceV2.ts # Patent whitespace (V2)
│   ├── services/                # Business logic layer
│   │   ├── patentSearch.ts
│   │   ├── patentWordSearch.ts
│   │   ├── patentStructureTable.ts
│   │   ├── patentClearance.ts
│   │   ├── keywordClearance.ts
│   │   ├── patentWhitespace.ts
│   │   └── user.ts
│   ├── types/                   # TypeScript type definitions
│   │   ├── enum/               # Enumerations
│   │   ├── req/                # Request types
│   │   └── res/                # Response types
│   ├── validations/             # Zod validation schemas
│   ├── middlewares/             # Hono middlewares (auth, logging)
│   ├── logics/                  # Core business logic
│   ├── utils/                   # Utility functions
│   ├── libs/                    # Shared libraries
│   ├── vendors/
│   │   └── prisma/             # Prisma ORM config
│   ├── tests/                   # Test suites
│   │   ├── unit/               # Unit tests
│   │   └── integration/        # Integration tests
│   └── index.ts                # Application entry point
├── prisma/
│   └── schema.prisma           # Database schema
├── package.json
├── tsconfig.json
├── vitest.config.ts
└── README.md
```

## ⚡ Quick Start

### 1. Installation

```bash
cd system-server
pnpm install
```

### 2. Environment Setup

Create `.env` file in `system-server/` directory:

```env
# Database
DATABASE_URL="postgresql://user:password@localhost:5432/acompany_odc"

# API Keys
GOOGLE_CLIENT_ID=your_google_client_id
GOOGLE_CLIENT_SECRET=your_google_client_secret

# JWT
JWT_SECRET=your_jwt_secret_key

# MCP Server
MCP_SERVER_URL=http://localhost:8000
MCP_SERVER_API_KEY=your_mcp_api_key

# Environment
NODE_ENV=development
PORT=3755
```

### 3. Database Setup

```bash
# Run migrations
pnpm prisma migrate dev

# Generate Prisma client
pnpm prisma generate

# Seed data (optional)
pnpm prisma db seed
```

### 4. Development Server

```bash
# Start with hot reload
pnpm dev

# Watch mode
pnpm watch

# Build TypeScript
pnpm build

# Start production build
pnpm start
```

### 5. Access API Documentation

Once running, visit:
- **Swagger UI**: http://localhost:3755/ui
- **OpenAPI Spec**: http://localhost:3755/doc

## 📚 API Endpoints

### Authentication

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/basic-auth/login` | Login with email/password |
| `POST` | `/basic-auth/register` | Register new user |
| `GET` | `/auth/google` | Google OAuth redirect |
| `GET` | `/auth/google/callback` | OAuth callback handler |

### Users

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/users` | Get current user |
| `GET` | `/users/:userId` | Get user by ID |
| `PUT` | `/users/:userId` | Update user profile |
| `DELETE` | `/users/:userId` | Delete user |

### Threads

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/threads` | List user threads |
| `POST` | `/threads` | Create new thread |
| `GET` | `/threads/:threadId` | Get thread details |
| `PUT` | `/threads/:threadId` | Update thread |
| `DELETE` | `/threads/:threadId` | Delete thread |
| `POST` | `/threads/:threadId/messages` | Send message (unified) |

### Patent Search

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/patent-search` | Generate search query |

### Patent Word Search

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/patent-word-search` | Search patents by keywords |

### Patent Structure Table

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/patent-structure-table` | Extract patent claims/structure |

### Patent Clearance

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/patent-clearance` | Analyze freedom-to-operate |

### Keyword Clearance

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/keyword-clearance` | Check trademark availability |

### Patent Whitespace

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/patent-whitespace` | Analyze innovation opportunities (V1) |
| `POST` | `/patent-whitespace-v2` | Enhanced whitespace analysis (V2) |

## 🔐 Authentication

### JWT Authentication

Protected endpoints require a Bearer token:

```bash
curl -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  http://localhost:3755/users
```

### Google OAuth

1. User clicks "Login with Google"
2. Redirected to `/auth/google`
3. After OAuth confirmation, redirected to callback
4. System creates JWT token and returns it

### Basic Auth

```bash
curl -u email:password http://localhost:3755/basic-auth/login
```

## 📝 Adding New APIs

Follow the 4-step pattern documented in [ADDING_API_SYSTEM_SERVER.md](../ADDING_API_SYSTEM_SERVER.md):

### Step 1: Create Service (`src/services/yourFeature.ts`)

```typescript
import { prisma } from "../libs/prisma.js";

export async function createYourFeature(data) {
  return await prisma.yourFeature.create({ data });
}

export async function getYourFeature(id) {
  return await prisma.yourFeature.findUnique({ where: { id } });
}
```

### Step 2: Create Validators (`src/validations/yourFeature.ts`)

```typescript
import { z } from "zod";

export const createYourFeatureSchema = z.object({
  name: z.string().min(1),
  description: z.string().min(1),
});
```

### Step 3: Create Routes (`src/apis/yourFeature.ts`)

```typescript
import { Hono } from "hono";
import { zValidator } from "@hono/zod-validator";
import { authMiddleware } from "../middlewares/auth.js";

const router = new Hono<{ Variables: { userId: string } }>();

router.post(
  "/",
  authMiddleware,
  zValidator("json", createYourFeatureSchema),
  async (c) => {
    const { name, description } = c.req.valid("json");
    const feature = await createYourFeature(name, description);
    return c.json({ status: "success", data: feature }, 201);
  }
);

export default router;
```

### Step 4: Register in `src/index.ts`

```typescript
import yourFeatureRouter from "./apis/yourFeature.js";

app.route("/your-feature", yourFeatureRouter);
```

## 🧪 Testing

### Run All Tests

```bash
pnpm test
```

### Run Unit Tests Only

```bash
pnpm test:unit
```

### Run Integration Tests Only

```bash
pnpm test:integration
```

### Generate Coverage Report

```bash
pnpm test:coverage
```

**Coverage Threshold**: 80% (enforced)

### Test Examples

```typescript
// Unit test example
describe("PatentSearchService", () => {
  it("should generate search query", async () => {
    const result = await generateSearchQuery("invention description");
    expect(result).toHaveProperty("searchQuery");
  });
});

// Integration test example
describe("Patent Search API", () => {
  it("should return search results", async () => {
    const response = await request(app)
      .post("/patent-search")
      .set("Authorization", "Bearer token")
      .send({ invention_content: "test" });
    
    expect(response.status).toBe(200);
    expect(response.body).toHaveProperty("data");
  });
});
```

## 🗄️ Database Schema

### Key Tables

- **users** - User accounts and profiles
- **threads** - Conversation threads
- **messages** - Messages within threads
- **patents** - Patent information
- **patent_claims** - Patent claims/requests

### Prisma Migrations

```bash
# Create migration
pnpm prisma migrate dev --name add_new_table

# Reset database (development only!)
pnpm prisma migrate reset

# View schema
pnpm prisma studio
```

## 🔧 Configuration

### Environment Variables

| Variable | Type | Required | Description |
|----------|------|----------|-------------|
| `DATABASE_URL` | string | ✅ | PostgreSQL connection string |
| `NODE_ENV` | string | ✅ | development, staging, production |
| `PORT` | number | | API server port (default: 3755) |
| `JWT_SECRET` | string | ✅ | Secret key for JWT signing |
| `GOOGLE_CLIENT_ID` | string | | Google OAuth client ID |
| `GOOGLE_CLIENT_SECRET` | string | | Google OAuth secret |
| `MCP_SERVER_URL` | string | ✅ | MCP server endpoint |
| `MCP_SERVER_API_KEY` | string | ✅ | MCP server API key |

## 📊 Data Flow

```
User Request
    ↓
Hono Router (API Layer)
    ↓
Zod Validation (Type Safety)
    ↓
Auth Middleware (Security)
    ↓
Service Layer (Business Logic)
    ↓
Prisma ORM (Database Access)
    ↓
PostgreSQL Database
    ↓
JSON Response (Swagger Auto-docs)
```

## 🚦 Error Handling

All endpoints follow consistent error response format:

```json
{
  "status": "error",
  "message": "Human-readable error message",
  "code": "ERROR_CODE",
  "details": {}
}
```

### Common HTTP Status Codes

- `200 OK` - Successful request
- `201 Created` - Resource created
- `400 Bad Request` - Invalid input
- `401 Unauthorized` - Missing/invalid token
- `403 Forbidden` - Insufficient permissions
- `404 Not Found` - Resource not found
- `500 Internal Server Error` - Server error

## 🔗 Integration with Other Services

### AI Agent Server

System Server calls AI Agent Server for:
- Patent search query generation
- Keyword/whitespace analysis
- Deep research execution

**Connection**: via `MCP_SERVER_URL` environment variable

### MCP Server (Tool Host)

System Server also integrates with MCP Server for:
- Patent data retrieval
- Analysis tools
- External API calls

## 📦 Build & Deployment

### Build Production Bundle

```bash
pnpm build
```

### Docker Build

```bash
docker build -f Dockerfile -t system-server:latest .
```

### Start with Docker

```bash
docker run -p 3755:3755 \
  -e DATABASE_URL="postgresql://..." \
  -e JWT_SECRET="..." \
  system-server:latest
```

## 🔍 Debugging

### Enable Debug Logs

```bash
export DEBUG=app:*
pnpm dev
```

### View Database with Prisma Studio

```bash
pnpm prisma studio
```

Opens http://localhost:5555 with visual DB browser

### API Testing with curl

```bash
# Create user
curl -X POST http://localhost:3755/basic-auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"password123"}'

# Get user profile
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:3755/users

# Create thread
curl -X POST http://localhost:3755/threads \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title":"My Thread"}'
```

## 📋 Development Checklist

When adding new features:

- [ ] Create service in `src/services/`
- [ ] Create validators in `src/validations/`
- [ ] Create routes in `src/apis/`
- [ ] Register routes in `src/index.ts`
- [ ] Add TypeScript types in `src/types/`
- [ ] Write unit & integration tests
- [ ] Update database schema if needed
- [ ] Run `pnpm lint` to check code style
- [ ] Run `pnpm test` to verify tests pass
- [ ] Document endpoint in README

## 🎯 Best Practices

1. **Always Validate Input** - Use Zod schemas for all requests
2. **Type Everything** - Leverage TypeScript for type safety
3. **Error Handling** - Use try-catch and proper HTTP status codes
4. **Authentication** - Apply `authMiddleware` to protected routes
5. **Testing** - Aim for 80%+ code coverage
6. **Documentation** - Keep endpoint docs up-to-date
7. **Performance** - Use indexing on frequently queried columns
8. **Logging** - Log important operations for debugging

## 🐛 Troubleshooting

### Issue: "Cannot find module"

```bash
# Clear node_modules and reinstall
rm -rf node_modules pnpm-lock.yaml
pnpm install
```

### Issue: Database connection error

```bash
# Check DATABASE_URL in .env
# Verify PostgreSQL is running
# Test connection: psql $DATABASE_URL
```

### Issue: Port already in use

```bash
# Change PORT in .env or use different port
PORT=3756 pnpm dev
```

### Issue: Prisma schema out of sync

```bash
# Regenerate Prisma client
pnpm prisma generate

# Run pending migrations
pnpm prisma migrate deploy
```

## 📚 Related Documentation

- [ADDING_API_SYSTEM_SERVER.md](../ADDING_API_SYSTEM_SERVER.md) - How to add new APIs
- [QUICK_START.md](../QUICK_START.md) - Quick setup guide
- [Hono Documentation](https://hono.dev) - Official Hono docs
- [Prisma Documentation](https://www.prisma.io/docs) - ORM guide
- [Zod Documentation](https://zod.dev) - Validation library

## 🤝 Contributing

1. Create a new branch: `git checkout -b feature/your-feature`
2. Make changes and test: `pnpm test`
3. Lint code: `pnpm lint`
4. Commit with conventional message: `git commit -m "add: your feature"`
5. Push and create PR

## 📄 License

Part of Acompany ODC AI Agent Application

## 💬 Support

For issues and questions:
- Check existing documentation
- Review related code examples
- Create an issue in the repository

---

**Last Updated**: January 2026
**Framework Version**: Hono 4.7+
**Database**: PostgreSQL 13+
