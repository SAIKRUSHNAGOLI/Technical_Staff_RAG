import { Atom, atom, useAtom } from "jotai";
import { User } from "@/types/entity/User";
import { useNavigate } from "react-router";
import { UserApi } from "@/apis/userApi";

/** ユーザー情報を保持するAtom */
export const userAtom = atom<User | null>(null);

/** ユーザーがログインしているかどうかを判定するAtom */
export const isLoggedInAtom: Atom<boolean> = atom((get) => {
  return get(userAtom) !== null;
});

/**
 * ユーザー情報を操作するカスタムフック
 *
 * - NOTE: User情報を取得したい場合は、useAuthGuard 経由で取得すること！
 * @ref frontend/src/hooks/useAuthGuard.ts
 *
 * @returns
 * - user: ユーザー情報
 * - isLoggedIn: ユーザーがログインしているかどうか
 * - setUserInLocalStorage: ユーザー情報をローカルストレージに保存する。
 * - removeUserInLocalStorage: ローカルストレージからユーザー情報を削除する。
 * - restoreUserFromLocalStorage: ローカルストレージからユーザー情報を復元する。
 * - handleLogout: ログアウト処理
 */
export const useUser = () => {
  const [user, setUser] = useAtom<User | null>(userAtom);
  const [isLoggedIn] = useAtom<boolean>(isLoggedInAtom);
  const navigate = useNavigate();

  /** ユーザー情報をローカルストレージにユーザー情報を保存する。 */
  const setUserInLocalStorage = (userData: User) => {
    console.group("💾 ユーザー情報をローカルストレージに保存");
    console.log("👤 保存するユーザー情報:", userData);

    // Jotai stateを更新
    setUser(userData);

    // ローカルストレージに保存
    const userDataString = JSON.stringify(userData);
    localStorage.setItem("user", userDataString);

    // 保存確認
    const savedData = localStorage.getItem("user");
    console.log("🔍 保存確認 - 保存されたデータ:", savedData);
    console.log("✅ データ保存成功:", savedData === userDataString);
    console.log("✅ ローカルストレージ保存完了");
    console.groupEnd();
  };

  /** ローカルストレージからユーザー情報を削除する */
  const removeUserInLocalStorage = () => {
    console.log("🗑️ ローカルストレージからユーザー情報を削除");
    setUser(null);
    localStorage.removeItem("user");
  };

  /** ローカルストレージからユーザー情報を復元する */
  const restoreUserFromLocalStorage = (): boolean => {
    console.group("📦 ローカルストレージからユーザー情報を復元");
    const storedUser: string | null = localStorage.getItem("user");
    console.log(
      "🔍 ローカルストレージの内容:",
      storedUser ? "存在します" : "存在しません"
    );

    if (storedUser) {
      try {
        const userData: User = JSON.parse(storedUser);
        console.log("👤 復元したユーザー情報:", userData);
        setUser(userData);
        console.log("✅ ユーザー情報復元成功");
        console.groupEnd();
        return true;
      } catch (error) {
        console.error("❌ Failed to parse stored user data", error);
        localStorage.removeItem("user");
        console.log("🗑️ 破損したユーザー情報を削除");
        console.groupEnd();
      }
    } else {
      console.log("📭 ローカルストレージにユーザー情報が存在しません");
      console.groupEnd();
    }
    return false;
  };

  /** ログアウト処理 */
  const handleLogout = async (): Promise<void> => {
    console.group("🚪 ログアウト処理開始");

    try {
      // サーバー側のログアウトAPIを呼び出し（Cookie削除）
      await UserApi.logout();
      console.log("✅ サーバー側ログアウト完了");
    } catch (error) {
      console.error("❌ サーバー側ログアウトエラー:", error);
      // サーバー側でエラーが発生してもクライアント側はクリアする
    }

    // ローカルのトークンを完全に削除する。
    // NOTE: [セキュリティ対策] トークンを残さないことで XSS 等で盗まれるリスクを低減。
    UserApi.clearToken();
    console.log("🗑️ ローカルトークンクリア完了");

    // Storage上のユーザー情報もクリア
    removeUserInLocalStorage();
    console.log("🗑️ ユーザー情報クリア完了");

    console.log("🔄 ログインページへリダイレクト");
    console.groupEnd();

    navigate("/login");
  };

  return {
    user,
    isLoggedIn,
    setUserInLocalStorage,
    removeUserInLocalStorage,
    restoreUserFromLocalStorage,
    handleLogout,
  };
};
