import { Eye, EyeOff } from "lucide-react";
import { useLoginForm } from "../hooks/useLoginForm";
import { Button } from "@/components/shared/ui-elements/button";
import { Input } from "@/components/shared/ui-elements/input";
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormMessage,
} from "@/components/shared/ui-elements/form";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "@/components/shared/ui-elements/dialog";

interface LoginModalProps {
  isOpen: boolean;
  onOpenChange: (isOpen: boolean) => void;
}

export function LoginModal({ isOpen, onOpenChange }: LoginModalProps) {
  const { form, isLoading, showPassword, togglePasswordVisibility, onSubmit } =
    useLoginForm();

  return (
    <Dialog open={isOpen} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle className="text-lg font-bold text-center text-[#005BAC]">
            ログイン
          </DialogTitle>
        </DialogHeader>
        <div className="flex flex-col items-center space-y-6 py-4">
          {/* Logo */}
          <div className="flex justify-center mb-6">
            <img
              src="/logo.png"
              alt="AI Agent"
              width={150}
              height={150}
            />
          </div>

          {/* ログイン Form */}
          <Form {...form}>
            <form onSubmit={onSubmit} className="w-full space-y-6">
              <FormField
                control={form.control}
                name="email"
                render={({ field }) => (
                  <FormItem>
                    <FormControl>
                      <div className="space-y-2">
                        <label htmlFor="email" className="text-sm">
                          メールアドレス
                        </label>
                        <Input
                          id="email"
                          type="email"
                          disabled={isLoading}
                          {...field}
                        />
                      </div>
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="password"
                render={({ field }) => (
                  <FormItem>
                    <FormControl>
                      <div className="space-y-2">
                        <label htmlFor="password" className="text-sm">
                          パスワード
                        </label>
                        <div className="relative">
                          <Input
                            id="password"
                            type={showPassword ? "text" : "password"}
                            disabled={isLoading}
                            {...field}
                          />
                          <button
                            type="button"
                            onClick={togglePasswordVisibility}
                            className="absolute right-3 top-1/2 transform -translate-y-1/2 text-gray-500"
                            aria-label={
                              showPassword
                                ? "パスワードを隠す"
                                : "パスワードを表示"
                            }
                          >
                            {showPassword ? (
                              <EyeOff className="h-5 w-5" />
                            ) : (
                              <Eye className="h-5 w-5" />
                            )}
                          </button>
                        </div>
                      </div>
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              {/* TODO: パスワード再設定ページ */}
              {/* <div>
                <a
                  href="/forgot-password"
                  className="text-sm text-[#4fd1c5] hover:underline"
                >
                  パスワードを忘れた場合
                </a>
              </div> */}

              <Button
                type="submit"
                disabled={isLoading}
                className="w-full bg-[#005BAC] hover:bg-[#0072D9] text-white"
              >
                {isLoading ? "処理中..." : "ログイン"}
              </Button>
            </form>
          </Form>
        </div>
      </DialogContent>
    </Dialog>
  );
}
