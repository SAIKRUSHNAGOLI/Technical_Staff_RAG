import { describe, it, expect } from "vitest";
import {
  registerUserSchema,
  loginUserSchema,
  updateUserSchema,
  changePasswordSchema,
} from "../../../validations/user.js";
import { mockUserData } from "../../fixtures/user.js";

describe("User Validations", () => {
  describe("registerUserSchema", () => {
    it("有効なユーザー登録データである場合は、受け入れる", () => {
      // Arrange
      const validData = mockUserData.registerRequest;

      // Act & Assert
      expect(() => registerUserSchema.parse(validData)).not.toThrow();
    });

    it("必須フィールドが不足している場合は、エラーを発生させる", () => {
      // Arrange
      const invalidData = {
        email: "test@example.com",
        // password, name が不足
      };

      // Act & Assert
      expect(() => registerUserSchema.parse(invalidData)).toThrow();
    });

    it("無効なメールアドレス形式である場合は、エラーを発生させる", () => {
      // Arrange
      const invalidData = {
        ...mockUserData.registerRequest,
        email: "invalid-email",
      };

      // Act & Assert
      expect(() => registerUserSchema.parse(invalidData)).toThrow();
    });

    it("パスワードが8文字未満の場合は、エラーを発生させる", () => {
      // Arrange
      const invalidData = {
        ...mockUserData.registerRequest,
        password: "123", // 3文字（最小8文字）
      };

      // Act & Assert
      expect(() => registerUserSchema.parse(invalidData)).toThrow();
    });

    it("オプションフィールドは空でも、受け入れる", () => {
      // Arrange
      const validData = {
        email: "test@example.com",
        password: "password123",
        name: "テストユーザー",
        // affiliation, position は省略
      };

      // Act & Assert
      expect(() => registerUserSchema.parse(validData)).not.toThrow();
    });
  });

  describe("loginUserSchema", () => {
    it("有効なログインデータである場合は、受け入れる", () => {
      // Arrange
      const validData = mockUserData.loginRequest;

      // Act & Assert
      expect(() => loginUserSchema.parse(validData)).not.toThrow();
    });

    it("メールアドレスが不足している場合は、エラーを発生させる", () => {
      // Arrange
      const invalidData = {
        password: "password123",
        // email が不足
      };

      // Act & Assert
      expect(() => loginUserSchema.parse(invalidData)).toThrow();
    });

    it("パスワードが不足している場合は、エラーを発生させる", () => {
      // Arrange
      const invalidData = {
        email: "test@example.com",
        // password が不足
      };

      // Act & Assert
      expect(() => loginUserSchema.parse(invalidData)).toThrow();
    });
  });

  describe("updateUserSchema", () => {
    it("有効な更新データである場合は、受け入れる", () => {
      // Arrange
      const validData = mockUserData.updateRequest;

      // Act & Assert
      expect(() => updateUserSchema.parse(validData)).not.toThrow();
    });

    it("部分的な更新データである場合は、受け入れる", () => {
      // Arrange
      const partialData = {
        name: "新しい名前",
        // 他のフィールドは省略
      };

      // Act & Assert
      expect(() => updateUserSchema.parse(partialData)).not.toThrow();
    });

    it("空のオブジェクトである場合は、受け入れる", () => {
      // Arrange
      const emptyData = {};

      // Act & Assert
      expect(() => updateUserSchema.parse(emptyData)).not.toThrow();
    });
  });

  describe("changePasswordSchema", () => {
    it("有効なパスワード変更データである場合は、受け入れる", () => {
      // Arrange
      const validData = mockUserData.changePasswordRequest;

      // Act & Assert
      expect(() => changePasswordSchema.parse(validData)).not.toThrow();
    });

    it("現在のパスワードが不足している場合は、エラーを発生させる", () => {
      // Arrange
      const invalidData = {
        newPassword: "newpassword456",
        // currentPassword が不足
      };

      // Act & Assert
      expect(() => changePasswordSchema.parse(invalidData)).toThrow();
    });

    it("新しいパスワードが不足している場合エラーを発生させる", () => {
      // Arrange
      const invalidData = {
        currentPassword: "password123",
        // newPassword が不足
      };

      // Act & Assert
      expect(() => changePasswordSchema.parse(invalidData)).toThrow();
    });

    it("新しいパスワードが8文字未満の場合は、エラーを発生させる", () => {
      // Arrange
      const invalidData = {
        currentPassword: "password123",
        newPassword: "123", // 3文字（最小8文字）
      };

      // Act & Assert
      expect(() => changePasswordSchema.parse(invalidData)).toThrow();
    });
  });
});
