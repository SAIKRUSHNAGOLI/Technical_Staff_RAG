import { vi } from "vitest";

export const mockPrisma = {
  user: {
    findUnique: vi.fn(),
    findMany: vi.fn(),
    create: vi.fn(),
    update: vi.fn(),
    delete: vi.fn(),
  },
  $connect: vi.fn(),
  $disconnect: vi.fn(),
};

// Prismaクライアントのモック
vi.mock("@prisma/client", () => ({
  PrismaClient: vi.fn(() => mockPrisma),
}));
