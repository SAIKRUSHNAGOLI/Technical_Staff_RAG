import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { type LoginFormValues, loginSchema } from "@/form-schemas/authSchema";
import { UserApi } from "@/apis/userApi";
import { toast } from "sonner";
import { useNavigate } from "react-router";
import { UserLoginRes } from "@/types/res/user/UserLoginRes";
import { useUser } from "@/stores/user";

export function useLoginForm() {
  const [isLoading, setIsLoading] = useState(false);
  const [showPassword, setShowPassword] = useState(false);

  const { setUserInLocalStorage } = useUser();

  const navigate = useNavigate();

  const form = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: {
      email: "",
      password: "",
    },
  });

  const onSubmit = async (values: LoginFormValues): Promise<void> => {
    setIsLoading(true);

    try {
      console.group("🔐 ログイン処理開始");
      const res: UserLoginRes = await UserApi.login(values);
      if (res.success && res.user) {
        // ユーザー情報をローカルストレージに保存（端末で永続化）
        setUserInLocalStorage(res.user);

        // Topページへリダイレクト（少し遅延を入れてLocalStorageの保存を確実にする）
        setTimeout(() => {
          navigate("/");
        }, 100);
      } else {
        console.log("❌ ログイン失敗:", res.message);
        console.groupEnd();
        toast.error(res.message ?? "ログインに失敗しました");
      }
    } catch (error) {
      console.error("💥 ログインエラー:", error);
      console.groupEnd();

      const errorMessage =
        error instanceof Error
          ? error.message
          : "ログイン中にエラーが発生しました";
      toast.error(errorMessage);
    } finally {
      setIsLoading(false);
    }
  };

  const togglePasswordVisibility = (): void => {
    setShowPassword((prev) => !prev);
  };

  return {
    form,
    isLoading,
    showPassword,
    togglePasswordVisibility,
    onSubmit: form.handleSubmit(onSubmit),
  };
}
