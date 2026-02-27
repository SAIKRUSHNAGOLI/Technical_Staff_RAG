import { useUser } from "@/stores/user";
import { useEffect, useState, useRef } from "react";
import { useNavigate } from "react-router";
import { UserApi } from "@/apis/userApi";

/**
 * 認証状態を確認し、未ログイン時にリダイレクトするカスタムフック。
 * - NOTE: User情報を取得したい場合は、このHook経由で取得すること！
 *
 * @param redirectTo リダイレクト先のパス（デフォルトは/login）
 * @returns
 * - isLoggedIn: ユーザーがログインしているかどうか
 * - user: ユーザー情報
 * - isChecking: 認証状態をチェック中かどうか
 */
export const useAuthGuard = (redirectTo = "/login") => {
  const {
    isLoggedIn,
    user,
    restoreUserFromLocalStorage,
    setUserInLocalStorage,
  } = useUser();
  const [isChecking, setIsChecking] = useState(true);
  const navigate = useNavigate();
  const lastCheckTimeRef = useRef<number>(0);

  useEffect(() => {
    const checkAuthState = async (): Promise<void> => {
      // 短時間内の重複実行を防ぐ（5秒間隔）
      const now = Date.now();
      if (now - lastCheckTimeRef.current < 5000) {
        console.log("⏰ 認証チェックをスキップ - 短時間内の重複実行を防止");
        setIsChecking(false);
        return;
      }
      lastCheckTimeRef.current = now;

      console.group("🔐 useAuthGuard - 認証状態チェック開始");

      try {
        // Step 1: ローカルストレージからユーザー情報を復元
        const isRestored = restoreUserFromLocalStorage();
        console.log("📦 ローカルストレージからのユーザー情報復元:", isRestored);

        // Step 2: Cookie認証の有効性を実際にサーバーで確認
        console.log("🍪 サーバー側でCookie認証の有効性を確認中...");
        const authResult = await UserApi.verifyAuth();

        if (authResult.success && authResult.user) {
          console.log("✅ サーバー側認証成功");

          // サーバーから最新のユーザー情報を取得できた場合は、ローカルストレージを更新
          // 現在のuser stateではなく、ローカルストレージの値と比較する
          const localStorageUserStr = localStorage.getItem("user");
          const localStorageUser = localStorageUserStr
            ? JSON.parse(localStorageUserStr)
            : null;

          if (
            !isRestored ||
            JSON.stringify(localStorageUser) !== JSON.stringify(authResult.user)
          ) {
            console.log("🔄 ユーザー情報を最新に更新");
            setUserInLocalStorage(authResult.user);
          }
        } else {
          console.log("❌ サーバー側認証失敗:", authResult.message);

          // ローカルストレージの情報があってもサーバー側で認証失敗の場合はログアウト
          if (isRestored) {
            console.log("🗑️ 無効なローカル認証情報をクリア");
            localStorage.removeItem("user");
          }

          console.log("🔄 ログインページへリダイレクト");
          navigate(redirectTo);
          return;
        }

        console.log("✅ 認証チェック完了");
      } catch (error) {
        console.error("❌ 認証チェックエラー:", error);

        // エラーが発生した場合、ローカルストレージに情報があるかチェック
        const isRestored = restoreUserFromLocalStorage();
        if (!isRestored) {
          console.log(
            "🔄 認証エラー後、ローカル情報なし - ログインページへリダイレクト"
          );
          navigate(redirectTo);
        } else {
          console.log("⚠️ 認証エラーですが、ローカル情報で継続");
        }
      } finally {
        console.groupEnd();
        setIsChecking(false);
      }
    };

    checkAuthState();
  }, [
    navigate,
    redirectTo,
    restoreUserFromLocalStorage,
    setUserInLocalStorage,
    // userを依存配列から削除して無限ループを防ぐ
  ]);

  return { isLoggedIn, user, isChecking };
};
