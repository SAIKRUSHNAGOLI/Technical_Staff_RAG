import { useState, useEffect } from "react";
import { BasicAuthApi } from "@/apis/basicAuthApi";
import { BasicAuthReq } from "@/types/req/basic-auth/BasicAuthReq";

/** ローカルストレージのキー */
const BASIC_AUTH_STORAGE_KEY = "isBasicAuth";

/** MVP向けのBasic認証Guardのフック */
export const useBasicAuthGuard = () => {
  const [isBasicAuth, setIsBasicAuth] = useState<boolean>(false);
  const [showAuthDialog, setShowAuthDialog] = useState<boolean>(false);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [errorMessage, setErrorMessage] = useState<string>("");

  // 初期化時にlocalStorageから認証状態を確認
  useEffect(() => {
    const checkBasicAuthStatus = () => {
      try {
        const storedAuth = localStorage.getItem(BASIC_AUTH_STORAGE_KEY);
        const isAuthenticated = storedAuth === "true";

        setIsBasicAuth(isAuthenticated);

        // 認証されていない場合はダイアログを表示
        if (!isAuthenticated) {
          setShowAuthDialog(true);
        }
      } catch (error) {
        console.error("Basic認証状態の確認に失敗:", error);
        setIsBasicAuth(false);
        setShowAuthDialog(true);
      }
    };

    checkBasicAuthStatus();
  }, []);

  // Basic認証の実行
  const performBasicAuth = async (credentials: BasicAuthReq): Promise<void> => {
    setIsLoading(true);
    setErrorMessage("");

    try {
      const response = await BasicAuthApi.basicAuthCheck(credentials);

      if (response.success) {
        // 認証成功：localStorageにフラグを保存
        localStorage.setItem(BASIC_AUTH_STORAGE_KEY, "true");
        setIsBasicAuth(true);
        setShowAuthDialog(false);
        setErrorMessage("");
      } else {
        // 認証失敗
        setErrorMessage(
          response.message ||
            "認証に失敗しました。ユーザー名とパスワードを確認してください。"
        );
        setIsBasicAuth(false);
      }
    } catch (error) {
      console.error("Basic認証エラー:", error);
      setErrorMessage("認証中にエラーが発生しました。再度お試しください。");
      setIsBasicAuth(false);
    } finally {
      setIsLoading(false);
    }
  };

  // Basic認証をリセット（ログアウト的な機能）
  const resetBasicAuth = () => {
    try {
      localStorage.removeItem(BASIC_AUTH_STORAGE_KEY);
      setIsBasicAuth(false);
      setShowAuthDialog(true);
      setErrorMessage("");
    } catch (error) {
      console.error("Basic認証のリセットに失敗:", error);
    }
  };

  // UserにBasic認証のためのDialogを表示する。
  const showBasicAuthDialog = () => {
    setShowAuthDialog(true);
  };

  return {
    isBasicAuth,
    showAuthDialog,
    isLoading,
    errorMessage,
    performBasicAuth,
    resetBasicAuth,
    showBasicAuthDialog,
  };
};
