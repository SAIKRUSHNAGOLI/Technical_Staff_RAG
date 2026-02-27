import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import {
  type UserProfileFormValues,
  userProfileSchema,
} from "@/form-schemas/userProfileSchema";
import { UserApi } from "@/apis/userApi";
import { toast } from "sonner";
import { UserUpdateRes } from "@/types/res/user/UserUpdateRes";
import { useUser } from "@/stores/user";

interface UseProfileFormProps {
  userId: string;
  defaultValues: UserProfileFormValues;
}

export function useProfileForm({ userId, defaultValues }: UseProfileFormProps) {
  const [isEditing, setIsEditing] = useState<boolean>(false);
  const { setUserInLocalStorage } = useUser();

  const form = useForm<UserProfileFormValues>({
    resolver: zodResolver(userProfileSchema),
    defaultValues,
    mode: "onChange",
  });

  const handleSubmit = async (values: UserProfileFormValues) => {
    try {
      const res: UserUpdateRes = await UserApi.updateUser(userId, values);
      console.log("更新結果:", res);

      if (res.success && res.user) {
        setUserInLocalStorage(res.user);
        toast.success("プロフィールを更新しました");
        setIsEditing(false);
      } else {
        toast.error("プロフィールの更新に失敗しました");

        // TODO: Error Handling: Sentryなど
      }
    } catch (error) {
      console.error("Failed to update profile:", error);
      toast.error("プロフィールの更新に失敗しました");
    }
  };

  const handleCancel = () => {
    form.reset(defaultValues);
    setIsEditing(false);
  };

  const handleEdit = () => {
    setIsEditing(true);
  };

  return {
    form,
    isEditing,
    handleSubmit: form.handleSubmit(handleSubmit),
    handleCancel,
    handleEdit,
  };
}
