import { useState } from "react";
import { Eye, EyeOff } from "lucide-react";
import { Button } from "@/components/shared/ui-elements/button";
import { Input } from "@/components/shared/ui-elements/input";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from "@/components/shared/ui-elements/dialog";
import { BasicAuthReq } from "@/types/req/basic-auth/BasicAuthReq";

interface BasicAuthDialogProps {
  isOpen: boolean;
  onSubmit: (credentials: BasicAuthReq) => Promise<void>;
  isLoading: boolean;
  errorMessage?: string;
}

export function BasicAuthDialog({
  isOpen,
  onSubmit,
  isLoading,
  errorMessage,
}: BasicAuthDialogProps) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!username.trim() || !password.trim()) {
      return;
    }

    await onSubmit({ username: username.trim(), password });
  };

  const togglePasswordVisibility = () => {
    setShowPassword(!showPassword);
  };

  const isFormValid = username.trim() && password.trim();

  return (
    <Dialog open={isOpen} onOpenChange={() => {}}>
      <DialogContent
        className="sm:max-w-md"
        onPointerDownOutside={(e) => e.preventDefault()}
      >
        <DialogHeader>
          <DialogTitle className="text-lg font-bold text-center">
            サイトアクセス認証
          </DialogTitle>
          <DialogDescription className="text-center text-sm text-gray-600">
            このサイトにアクセスするには認証が必要です。
          </DialogDescription>
        </DialogHeader>

        <div className="py-4">
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label htmlFor="username" className="text-sm font-medium">
                ユーザー名
              </label>
              <Input
                id="username"
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="ユーザー名を入力"
                disabled={isLoading}
                required
              />
            </div>

            <div>
              <label htmlFor="password" className="text-sm font-medium">
                パスワード
              </label>
              <div className="relative">
                <Input
                  id="password"
                  type={showPassword ? "text" : "password"}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="パスワードを入力"
                  disabled={isLoading}
                  required
                />
                <button
                  type="button"
                  onClick={togglePasswordVisibility}
                  className="absolute inset-y-0 right-0 flex items-center pr-3"
                  disabled={isLoading}
                >
                  {showPassword ? (
                    <EyeOff className="h-4 w-4 text-gray-400" />
                  ) : (
                    <Eye className="h-4 w-4 text-gray-400" />
                  )}
                </button>
              </div>
            </div>

            {errorMessage && (
              <div className="text-red-500 text-sm text-center">
                {errorMessage}
              </div>
            )}

            <Button
              type="submit"
              disabled={isLoading || !isFormValid}
              className="w-full bg-[#0CC2A3] hover:bg-[#38b2ac] text-white"
            >
              {isLoading ? "認証中..." : "認証"}
            </Button>
          </form>
        </div>
      </DialogContent>
    </Dialog>
  );
}
