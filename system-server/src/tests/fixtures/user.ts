export const mockUserData = {
  validUser: {
    userId: "test-user-id-1",
    email: "test@example.com",
    name: "テストユーザー",
    affiliation: "テスト部門",
    position: "エンジニア",
    createdAt: new Date("2024-01-01T00:00:00Z"),
    updatedAt: new Date("2024-01-01T00:00:00Z"),
  },

  validUserWithPassword: {
    userId: "test-user-id-1",
    email: "test@example.com",
    password: "$argon2id$v=19$m=65536,t=3,p=4$hash", // ハッシュ化されたパスワード
    name: "テストユーザー",
    affiliation: "テスト部門",
    position: "エンジニア",
    createdAt: new Date("2024-01-01T00:00:00Z"),
    updatedAt: new Date("2024-01-01T00:00:00Z"),
  },

  registerRequest: {
    email: "newuser@example.com",
    password: "password123", // 英数字混合、8文字以上
    name: "新規ユーザー",
    affiliation: "開発部",
    position: "シニアエンジニア",
  },

  loginRequest: {
    email: "test@example.com",
    password: "password123", // 英数字混合、8文字以上
  },

  updateRequest: {
    name: "更新されたユーザー",
    affiliation: "更新された部門",
    position: "リードエンジニア",
  },

  changePasswordRequest: {
    currentPassword: "password123", // 英数字混合、8文字以上
    newPassword: "newpassword456", // 英数字混合、8文字以上
  },
};
