import { Eye, EyeOff } from "lucide-react";
import { useRegisterForm } from "../hooks/useRegisterForm";
import { RegisterFormValues } from "@/form-schemas/authSchema";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "@/components/shared/ui-elements/dialog";
import { toast } from "sonner";

interface RegisterModalProps {
  isOpen: boolean;
  onOpenChange: (isOpen: boolean) => void;
}

export function RegisterModal({ isOpen, onOpenChange }: RegisterModalProps) {
  const {
    form,
    showPassword,
    showConfirmPassword,
    togglePasswordVisibility,
    toggleConfirmPasswordVisibility,
    onSubmit,
  } = useRegisterForm();

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = form;

  const handleFormSubmit = async (data: RegisterFormValues): Promise<void> => {
    console.log("handleFormSubmit Call");

    const result = await onSubmit(data);

    if (result.success) {
      // 成功時にモーダルを閉じる
      onOpenChange(false);
      toast.success("新規登録が完了しました");
    } else {
      // エラーメッセージを表示（サーバーからのメッセージがあれば使用）
      toast.error(result.message || "新規登録に失敗しました");
    }
  };

  return (
    <Dialog open={isOpen} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader className="text-center">
          <DialogTitle className="text-lg font-bold text-center">
            新規登録
          </DialogTitle>
        </DialogHeader>

        {/* Logo */}
        <div className="flex justify-center mb-6">
          <img
            src="/logo.png"
            alt="AI Agent"
            width={150}
            height={150}
          />
        </div>

        {/* 新規登録 Form */}
        <form onSubmit={handleSubmit(handleFormSubmit)} className="space-y-4">
          <div>
            <label className="block mb-1 text-sm">
              名前 <span className="text-orange-500 text-sm">必須</span>
            </label>
            <input
              type="text"
              placeholder="名前を入力"
              className="w-full border rounded p-2"
              {...register("name")}
            />
            {errors.name && (
              <p className="text-red-500 text-xs mt-1">{errors.name.message}</p>
            )}
          </div>

          <div>
            <label className="block mb-1 text-sm">
              メールアドレス{" "}
              <span className="text-orange-500 text-sm">必須</span>
            </label>
            <input
              type="email"
              placeholder="登録するメールアドレスを入力"
              className="w-full border rounded p-2"
              {...register("email")}
            />
            {errors.email && (
              <p className="text-red-500 text-xs mt-1">
                {errors.email.message}
              </p>
            )}
          </div>

          <div>
            <label className="block mb-1 text-sm">
              パスワード <span className="text-orange-500 text-sm">必須</span>
            </label>
            <div className="relative">
              <input
                type={showPassword ? "text" : "password"}
                placeholder="パスワードを入力"
                className="w-full border rounded p-2 pr-10"
                {...register("password")}
              />
              <button
                type="button"
                className="absolute right-3 top-1/2 transform -translate-y-1/2 text-gray-500"
                onClick={togglePasswordVisibility}
                aria-label={
                  showPassword ? "パスワードを隠す" : "パスワードを表示"
                }
              >
                {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>
            {errors.password && (
              <p className="text-red-500 text-xs mt-1">
                {errors.password.message}
              </p>
            )}
          </div>

          <div>
            <label className="block mb-1 text-sm">
              パスワード（確認用）{" "}
              <span className="text-orange-500 text-sm">必須</span>
            </label>
            <div className="relative">
              <input
                type={showConfirmPassword ? "text" : "password"}
                placeholder="パスワードを再度入力"
                className="w-full border rounded p-2 pr-10"
                {...register("confirmPassword")}
              />
              <button
                type="button"
                className="absolute right-3 top-1/2 transform -translate-y-1/2 text-gray-500"
                onClick={toggleConfirmPasswordVisibility}
                aria-label={
                  showConfirmPassword
                    ? "確認用パスワードを隠す"
                    : "確認用パスワードを表示"
                }
              >
                {showConfirmPassword ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>
            {errors.confirmPassword && (
              <p className="text-red-500 text-xs mt-1">
                {errors.confirmPassword.message}
              </p>
            )}
          </div>

          <div>
            <label className="block mb-1 text-sm">組織名</label>
            <input
              type="text"
              placeholder="組織名を入力"
              className="w-full border rounded p-2"
              {...register("organization")}
            />
            {errors.organization && (
              <p className="text-red-500 text-xs mt-1">
                {errors.organization.message}
              </p>
            )}
          </div>

          <div>
            <label className="block mb-1 text-sm">役職</label>
            <input
              type="text"
              placeholder="役職を入力"
              className="w-full border rounded p-2"
              {...register("position")}
            />
            {errors.position && (
              <p className="text-red-500 text-xs mt-1">
                {errors.position.message}
              </p>
            )}
          </div>

          <button
            type="submit"
            disabled={isSubmitting}
            className="w-full bg-[#005BAC] hover:bg-[#0072D9] text-white py-2 rounded transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {isSubmitting ? "処理中..." : "新規登録"}
          </button>
        </form>
      </DialogContent>
    </Dialog>
  );
}
