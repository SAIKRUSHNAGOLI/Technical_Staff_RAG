import { BasicLayout } from "@/components/layouts/basic-layout";
import { ProfileForm } from "./parts/ProfileForm";
import { useAuthGuard } from "@/hooks/useAuthGuard";

export const MyPage = () => {
  const { user } = useAuthGuard();
  if (!user) {
    return null;
  }

  return (
    <BasicLayout>
      <ProfileForm userProfile={user} />
    </BasicLayout>
  );
};
