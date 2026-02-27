import * as argon2 from "argon2";
import type { UserRegisterReq } from "../types/req/user/UserRegisterReq.js";
import type { UserUpdateReq } from "../types/req/user/UserUpdateReq.js";
import { getPrismaClient } from "../libs/prisma.js";

// 新規ユーザー登録関数
export async function registerUser(
  email: UserRegisterReq["email"],
  password: UserRegisterReq["password"],
  name: UserRegisterReq["name"],
  affiliation?: UserRegisterReq["affiliation"],
  position?: UserRegisterReq["position"]
) {
  const prisma = getPrismaClient();

  // メールアドレスが既に存在するかチェック
  const existingUser = await prisma.user.findUnique({
    where: { email },
  });

  if (existingUser) {
    throw new Error("このメールアドレスは既に登録されています", {
      cause: {
        statusCode: 400,
      },
    });
  }

  // パスワードをハッシュ化
  const hashedPassword = await argon2.hash(password);

  // ユーザーを作成
  const newUser = await prisma.user.create({
    data: {
      email,
      password: hashedPassword,
      name,
      affiliation,
      position,
    },
  });

  // パスワードを除外した安全なユーザー情報を返す
  const { password: _, ...safeUser } = newUser;
  return safeUser;
}

// ユーザーログイン関数
export async function loginUser(email: string, password: string) {
  const prisma = getPrismaClient();

  // メールアドレスでユーザーを検索
  const user = await prisma.user.findUnique({
    where: { email },
  });

  if (!user) {
    throw new Error("メールアドレスまたはパスワードが間違っています");
  }

  // パスワードを検証
  const isPasswordValid = await argon2.verify(user.password, password);

  if (!isPasswordValid) {
    throw new Error("メールアドレスまたはパスワードが間違っています");
  }

  // パスワードを除外した安全なユーザー情報を返す
  const { password: _, ...safeUser } = user;
  return safeUser;
}

// ユーザー情報更新関数
export async function updateUser(userId: string, data: UserUpdateReq) {
  const prisma = getPrismaClient();

  const updatedUser = await prisma.user.update({
    where: { userId },
    data,
  });

  // パスワードを除外した安全なユーザー情報を返す
  const { password: _, ...safeUser } = updatedUser;
  return safeUser;
}

/** パスワード変更関数 */
export async function changePassword(
  userId: string,
  currentPassword: string,
  newPassword: string
) {
  const prisma = getPrismaClient();

  // ユーザーを取得
  const user = await prisma.user.findUnique({
    where: { userId },
  });

  if (!user) {
    throw new Error("ユーザーが見つかりません");
  }

  // 現在のパスワードを検証
  const isPasswordValid = await argon2.verify(user.password, currentPassword);

  if (!isPasswordValid) {
    throw new Error("現在のパスワードが間違っています");
  }

  // 新しいパスワードをハッシュ化
  const hashedPassword = await argon2.hash(newPassword);

  // パスワードを更新
  const updatedUser = await prisma.user.update({
    where: { userId },
    data: { password: hashedPassword },
  });

  // パスワードを除外した安全なユーザー情報を返す
  const { password: _, ...safeUser } = updatedUser;
  return safeUser;
}

// ユーザーID検索関数
export async function getUserById(userId: string) {
  const prisma = getPrismaClient();

  const user = await prisma.user.findUnique({
    where: { userId },
  });

  if (!user) {
    return null;
  }

  // パスワードを除外した安全なユーザー情報を返す
  const { password: _, ...safeUser } = user;
  return safeUser;
}
