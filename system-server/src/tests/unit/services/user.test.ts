import { describe, it, expect, vi, beforeEach } from "vitest";
import * as argon2 from "argon2";

// argon2のモック
vi.mock("argon2", () => ({
  hash: vi.fn(),
  verify: vi.fn(),
}));

// Prismaクライアントファクトリーのモック
const mockPrismaClient = {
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

vi.mock("../../../libs/prisma.js", () => ({
  getPrismaClient: vi.fn(() => mockPrismaClient),
  setPrismaClient: vi.fn(),
  resetPrismaClient: vi.fn(),
}));

// モジュールのインポート（モック後）
import {
  registerUser,
  loginUser,
  updateUser,
  changePassword,
  getUserById,
} from "../../../services/user.js";
import { mockUserData } from "../../fixtures/user.js";

describe("User Service", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe("registerUser", () => {
    it("正常にユーザーを登録できる", async () => {
      // Arrange
      const { email, password, name, affiliation, position } =
        mockUserData.registerRequest;
      const hashedPassword = "hashed_password";

      mockPrismaClient.user.findUnique.mockResolvedValue(null); // 既存ユーザーなし
      vi.mocked(argon2.hash).mockResolvedValue(hashedPassword);
      mockPrismaClient.user.create.mockResolvedValue({
        ...mockUserData.validUser,
        password: hashedPassword,
      });

      // Act
      const result = await registerUser(
        email,
        password,
        name,
        affiliation,
        position
      );

      // Assert
      expect(mockPrismaClient.user.findUnique).toHaveBeenCalledWith({
        where: { email },
      });
      expect(argon2.hash).toHaveBeenCalledWith(password);
      expect(mockPrismaClient.user.create).toHaveBeenCalledWith({
        data: {
          email,
          password: hashedPassword,
          name,
          affiliation,
          position,
        },
      });
      expect(result).toEqual(mockUserData.validUser); // パスワードが除外されている
    });

    it("既存のメールアドレスでエラーが発生する", async () => {
      // Arrange
      const { email, password, name } = mockUserData.registerRequest;
      mockPrismaClient.user.findUnique.mockResolvedValue(
        mockUserData.validUserWithPassword
      );

      // Act & Assert
      await expect(registerUser(email, password, name)).rejects.toThrow(
        "このメールアドレスは既に登録されています"
      );
    });
  });

  describe("loginUser", () => {
    it("正常にログインできる", async () => {
      // Arrange
      const { email, password } = mockUserData.loginRequest;
      mockPrismaClient.user.findUnique.mockResolvedValue(
        mockUserData.validUserWithPassword
      );
      vi.mocked(argon2.verify).mockResolvedValue(true);

      // Act
      const result = await loginUser(email, password);

      // Assert
      expect(mockPrismaClient.user.findUnique).toHaveBeenCalledWith({
        where: { email },
      });
      expect(argon2.verify).toHaveBeenCalledWith(
        mockUserData.validUserWithPassword.password,
        password
      );
      expect(result).toEqual(mockUserData.validUser); // パスワードが除外されている
    });

    it("存在しないユーザーでエラーが発生する", async () => {
      // Arrange
      const { email, password } = mockUserData.loginRequest;
      mockPrismaClient.user.findUnique.mockResolvedValue(null);

      // Act & Assert
      await expect(loginUser(email, password)).rejects.toThrow(
        "メールアドレスまたはパスワードが間違っています"
      );
    });

    it("無効なパスワードでエラーが発生する", async () => {
      // Arrange
      const { email, password } = mockUserData.loginRequest;
      mockPrismaClient.user.findUnique.mockResolvedValue(
        mockUserData.validUserWithPassword
      );
      vi.mocked(argon2.verify).mockResolvedValue(false);

      // Act & Assert
      await expect(loginUser(email, password)).rejects.toThrow(
        "メールアドレスまたはパスワードが間違っています"
      );
    });
  });

  describe("updateUser", () => {
    it("正常にユーザー情報を更新できる", async () => {
      // Arrange
      const userId = "test-user-id-1";
      const updateData = mockUserData.updateRequest;
      const updatedUser = { ...mockUserData.validUser, ...updateData };

      mockPrismaClient.user.update.mockResolvedValue({
        ...updatedUser,
        password: "hashed_password",
      });

      // Act
      const result = await updateUser(userId, updateData);

      // Assert
      expect(mockPrismaClient.user.update).toHaveBeenCalledWith({
        where: { userId },
        data: updateData,
      });
      expect(result).toEqual(updatedUser); // パスワードが除外されている
    });
  });

  describe("changePassword", () => {
    it("正常にパスワードを変更できる", async () => {
      // Arrange
      const userId = "test-user-id-1";
      const { currentPassword, newPassword } =
        mockUserData.changePasswordRequest;
      const newHashedPassword = "new_hashed_password";

      mockPrismaClient.user.findUnique.mockResolvedValue(
        mockUserData.validUserWithPassword
      );
      vi.mocked(argon2.verify).mockResolvedValue(true);
      vi.mocked(argon2.hash).mockResolvedValue(newHashedPassword);
      mockPrismaClient.user.update.mockResolvedValue({
        ...mockUserData.validUser,
        password: newHashedPassword,
      });

      // Act
      const result = await changePassword(userId, currentPassword, newPassword);

      // Assert
      expect(mockPrismaClient.user.findUnique).toHaveBeenCalledWith({
        where: { userId },
      });
      expect(argon2.verify).toHaveBeenCalledWith(
        mockUserData.validUserWithPassword.password,
        currentPassword
      );
      expect(argon2.hash).toHaveBeenCalledWith(newPassword);
      expect(mockPrismaClient.user.update).toHaveBeenCalledWith({
        where: { userId },
        data: { password: newHashedPassword },
      });
      expect(result).toEqual(mockUserData.validUser); // パスワードが除外されている
    });

    it("存在しないユーザーでエラーが発生する", async () => {
      // Arrange
      const userId = "non-existent-user";
      const { currentPassword, newPassword } =
        mockUserData.changePasswordRequest;
      mockPrismaClient.user.findUnique.mockResolvedValue(null);

      // Act & Assert
      await expect(
        changePassword(userId, currentPassword, newPassword)
      ).rejects.toThrow("ユーザーが見つかりません");
    });

    it("現在のパスワードが間違っている場合エラーが発生する", async () => {
      // Arrange
      const userId = "test-user-id-1";
      const { currentPassword, newPassword } =
        mockUserData.changePasswordRequest;

      mockPrismaClient.user.findUnique.mockResolvedValue(
        mockUserData.validUserWithPassword
      );
      vi.mocked(argon2.verify).mockResolvedValue(false);

      // Act & Assert
      await expect(
        changePassword(userId, currentPassword, newPassword)
      ).rejects.toThrow("現在のパスワードが間違っています");
    });
  });

  describe("getUserById", () => {
    it("正常にユーザーを取得できる", async () => {
      // Arrange
      const userId = "test-user-id-1";
      mockPrismaClient.user.findUnique.mockResolvedValue(
        mockUserData.validUserWithPassword
      );

      // Act
      const result = await getUserById(userId);

      // Assert
      expect(mockPrismaClient.user.findUnique).toHaveBeenCalledWith({
        where: { userId },
      });
      expect(result).toEqual(mockUserData.validUser); // パスワードが除外されている
    });

    it("存在しないユーザーの場合nullを返す", async () => {
      // Arrange
      const userId = "non-existent-user";
      mockPrismaClient.user.findUnique.mockResolvedValue(null);

      // Act
      const result = await getUserById(userId);

      // Assert
      expect(result).toBeNull();
    });
  });
});
