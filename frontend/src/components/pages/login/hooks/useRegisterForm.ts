import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { RegisterFormValues, registerSchema } from "@/form-schemas/authSchema";
import { UserApi } from "@/apis/userApi";

export function useRegisterForm() {
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);

  const form = useForm<RegisterFormValues>({
    resolver: zodResolver(registerSchema),
    defaultValues: {
      name: "",
      email: "",
      password: "",
      confirmPassword: "",
      organization: "",
      position: "",
    },
  });

  const onSubmit = async (data: RegisterFormValues) => {
    console.group("🔐 新規登録処理開始");
    console.log("📧 新規登録情報:", { email: data.email });

    try {
      // API へ送信するデータへマッピング
      const req = {
        email: data.email,
        password: data.password,
        name: data.name,
        affiliation: data.organization || undefined,
        position: data.position || undefined,
      } as const;

      const res = await UserApi.register(req);
      console.log("📝 新規登録API結果:", res);
      console.groupEnd();
      return { success: res.success, message: res.message };
    } catch (error) {
      console.error("❌ 新規登録エラー:", error);
      console.groupEnd();
      const errorMessage =
        error instanceof Error ? error.message : "新規登録に失敗しました";
      return { success: false, message: errorMessage };
    }
  };

  const togglePasswordVisibility = () => {
    setShowPassword(!showPassword);
  };

  const toggleConfirmPasswordVisibility = () => {
    setShowConfirmPassword(!showConfirmPassword);
  };

  return {
    form,
    showPassword,
    showConfirmPassword,
    togglePasswordVisibility,
    toggleConfirmPasswordVisibility,
    onSubmit,
  };
}
