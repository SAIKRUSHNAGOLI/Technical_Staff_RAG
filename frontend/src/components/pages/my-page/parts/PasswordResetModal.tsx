import type React from "react";
import { useState } from "react";
import { Eye, EyeOff } from "lucide-react";
import { Button } from "@/components/shared/ui-elements/button";
import { Input } from "@/components/shared/ui-elements/input";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/shared/ui-elements/dialog";
import { usePasswordReset } from "../hooks/usePasswordReset";

interface PasswordResetModalProps {
  userId: string;
}

export const PasswordResetModal = ({ userId }: PasswordResetModalProps) => {
  const [isOpen, setIsOpen] = useState(false);
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showCurrentPassword, setShowCurrentPassword] = useState(false);
  const [showNewPassword, setShowNewPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);

  const { resetPassword, isLoading, validationErrors } =
    usePasswordReset(userId);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const success = await resetPassword(
      currentPassword,
      newPassword,
      confirmPassword
    );
    if (success) {
      // 成功時はモーダルを閉じて、フォームをリセット
      setIsOpen(false);
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
      setShowCurrentPassword(false);
      setShowNewPassword(false);
      setShowConfirmPassword(false);
    }
  };

  const handleCancel = () => {
    setIsOpen(false);
    setCurrentPassword("");
    setNewPassword("");
    setConfirmPassword("");
    setShowCurrentPassword(false);
    setShowNewPassword(false);
    setShowConfirmPassword(false);
  };

  const toggleCurrentPasswordVisibility = () =>
    setShowCurrentPassword(!showCurrentPassword);
  const toggleNewPasswordVisibility = () =>
    setShowNewPassword(!showNewPassword);
  const toggleConfirmPasswordVisibility = () =>
    setShowConfirmPassword(!showConfirmPassword);

  return (
    <Dialog open={isOpen} onOpenChange={setIsOpen}>
      <DialogTrigger asChild>
        <Button
          variant="outline"
          className="text-blue-600 border-blue-600 hover:bg-blue-50"
        >
          パスワード再設定はこちら
        </Button>
      </DialogTrigger>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>パスワード再設定</DialogTitle>
        </DialogHeader>

        {/* パスワード再設定 Form */}
        <form onSubmit={handleSubmit} className="space-y-6">
          {/* 現在のパスワード Area */}
          <div className="space-y-2">
            <div className="flex items-center">
              <label htmlFor="currentPassword" className="text-sm">
                現在のパスワード
              </label>
              <span className="ml-1 text-xs text-red-500">必須</span>
            </div>
            <div className="relative">
              <Input
                id="currentPassword"
                type={showCurrentPassword ? "text" : "password"}
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
                className="w-full bg-gray-50 border-gray-200 focus:ring-0 pr-20"
                placeholder="••••••••"
              />
              <div className="absolute right-2 top-1/2 -translate-y-1/2 flex items-center space-x-1">
                <button
                  type="button"
                  onClick={toggleCurrentPasswordVisibility}
                  className="text-gray-500 hover:text-gray-700"
                  aria-label={
                    showCurrentPassword
                      ? "パスワードを隠す"
                      : "パスワードを表示"
                  }
                >
                  {showCurrentPassword ? (
                    <Eye className="h-5 w-5" />
                  ) : (
                    <EyeOff className="h-5 w-5" />
                  )}
                </button>
              </div>
            </div>
            {validationErrors.currentPassword && (
              <p className="text-xs text-red-500">
                {validationErrors.currentPassword}
              </p>
            )}
          </div>

          {/* 新しいパスワード Area */}
          <div className="space-y-2">
            <div className="flex items-center">
              <label htmlFor="newPassword" className="text-sm">
                新しいパスワード
              </label>
              <span className="ml-1 text-xs text-red-500">必須</span>
            </div>
            <div className="relative">
              <Input
                id="newPassword"
                type={showNewPassword ? "text" : "password"}
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                className="w-full bg-gray-50 border-gray-200 focus:ring-0 pr-20"
                placeholder="••••••••"
              />
              <div className="absolute right-2 top-1/2 -translate-y-1/2 flex items-center space-x-1">
                <button
                  type="button"
                  onClick={toggleNewPasswordVisibility}
                  className="text-gray-500 hover:text-gray-700"
                  aria-label={
                    showNewPassword ? "パスワードを隠す" : "パスワードを表示"
                  }
                >
                  {showNewPassword ? (
                    <Eye className="h-5 w-5" />
                  ) : (
                    <EyeOff className="h-5 w-5" />
                  )}
                </button>
              </div>
            </div>
            {validationErrors.newPassword && (
              <p className="text-xs text-red-500">
                {validationErrors.newPassword}
              </p>
            )}
          </div>

          {/* 新しいパスワード（再確認） Area */}
          <div className="space-y-2">
            <div className="flex items-center">
              <label htmlFor="confirmPassword" className="text-sm">
                新しいパスワード（再確認）
              </label>
              <span className="ml-1 text-xs text-red-500">必須</span>
            </div>
            <div className="relative">
              <Input
                id="confirmPassword"
                type={showConfirmPassword ? "text" : "password"}
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                className="w-full bg-gray-50 border-gray-200 focus:ring-0 pr-20"
                placeholder="••••••••"
              />
              <div className="absolute right-2 top-1/2 -translate-y-1/2 flex items-center space-x-1">
                <button
                  type="button"
                  onClick={toggleConfirmPasswordVisibility}
                  className="text-gray-500 hover:text-gray-700"
                  aria-label={
                    showConfirmPassword
                      ? "パスワードを隠す"
                      : "パスワードを表示"
                  }
                >
                  {showConfirmPassword ? (
                    <Eye className="h-5 w-5" />
                  ) : (
                    <EyeOff className="h-5 w-5" />
                  )}
                </button>
              </div>
            </div>
            {validationErrors.confirmPassword && (
              <p className="text-xs text-red-500">
                {validationErrors.confirmPassword}
              </p>
            )}
          </div>

          {/* エラーメッセージ */}
          {validationErrors.general && (
            <p className="text-xs text-red-500">{validationErrors.general}</p>
          )}

          {/* ボタン Area */}
          <div className="flex justify-end space-x-4 pt-4">
            <Button
              type="button"
              variant="outline"
              className="px-6"
              onClick={handleCancel}
            >
              キャンセル
            </Button>
            <Button
              type="submit"
              className="bg-blue-600 hover:bg-blue-700 text-white px-6"
              disabled={isLoading}
            >
              {isLoading ? "処理中..." : "再設定する"}
            </Button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
};
