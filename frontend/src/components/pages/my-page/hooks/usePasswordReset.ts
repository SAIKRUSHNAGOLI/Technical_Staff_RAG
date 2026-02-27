import { useState } from "react";
import { UserApi } from "@/apis/userApi";
import { toast } from "sonner";

type ValidationErrors = {
  currentPassword?: string;
  newPassword?: string;
  confirmPassword?: string;
  general?: string;
};

export function usePasswordReset(userId: string) {
  const [isLoading, setIsLoading] = useState(false);
  const [isSuccess, setIsSuccess] = useState(false);
  const [validationErrors, setValidationErrors] = useState<ValidationErrors>(
    {}
  );

  /**
   * パスワード再設定のバリデーション
   * @param currentPassword 現在のパスワード
   * @param newPassword 新しいパスワード
   * @param confirmPassword 確認用パスワード
   * @returns バリデーション結果
   */
  const validatePasswords = (
    currentPassword: string,
    newPassword: string,
    confirmPassword: string
  ): boolean => {
    const errors: ValidationErrors = {};

    if (!currentPassword) {
      errors.currentPassword = "現在のパスワードは必須です";
    }

    if (!newPassword) {
      errors.newPassword = "パスワードは必須です";
    } else if (newPassword.length < 8) {
      errors.newPassword = "パスワードは8文字以上である必要があります";
    } else if (newPassword.length > 100) {
      errors.newPassword = "パスワードは100文字以下である必要があります";
    } else if (
      !/^(?=.*[A-Za-z])(?=.*\d)[A-Za-z\d@$!%*#?&]{8,}$/.test(newPassword)
    ) {
      errors.newPassword =
        "パスワードは少なくとも1つの英字と1つの数字を含む必要があります";
    }

    if (!confirmPassword) {
      errors.confirmPassword = "確認用パスワードを入力してください";
    } else if (newPassword !== confirmPassword) {
      errors.confirmPassword = "パスワードが一致しません";
    }

    setValidationErrors(errors);
    return Object.keys(errors).length === 0;
  };

  /**
   * パスワード再設定
   * @param currentPassword 現在のパスワード
   * @param newPassword 新しいパスワード
   * @param confirmPassword 確認用パスワード
   *
   * @returns UserPasswordChangeRes
   */
  const resetPassword = async (
    currentPassword: string,
    newPassword: string,
    confirmPassword: string
  ) => {
    if (!validatePasswords(currentPassword, newPassword, confirmPassword)) {
      return false;
    }

    setIsLoading(true);
    setValidationErrors({});

    try {
      await UserApi.changePassword(userId, {
        currentPassword: currentPassword,
        newPassword: newPassword,
      });
      setIsSuccess(true);

      toast.success("パスワードを更新しました");
      return true;
    } catch {
      setValidationErrors({
        general: "更新に失敗しました。もう一度お試しください。",
      });

      toast.error("更新に失敗しました。もう一度お試しください。");
      return false;
    } finally {
      setIsLoading(false);
    }
  };

  return {
    resetPassword,
    isLoading,
    isSuccess,
    validationErrors,
  };
}
