import { useProfileForm } from "@/components/pages/my-page/hooks/useProfileForm";
import { Button } from "@/components/shared/ui-elements/button";
import {
  Card,
  CardContent,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/shared/ui-elements/card";
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from "@/components/shared/ui-elements/form";
import { Input } from "@/components/shared/ui-elements/input";
import { PencilIcon, SaveIcon, XIcon, PencilOffIcon } from "lucide-react";
import { User } from "@/types/entity/User";
import { PasswordResetModal } from "./PasswordResetModal";

interface ProfileFormProps {
  userProfile: User;
}

export const ProfileForm = ({ userProfile }: ProfileFormProps) => {
  const { form, isEditing, handleSubmit, handleCancel, handleEdit } =
    useProfileForm({
      defaultValues: {
        name: userProfile.name,
        affiliation: userProfile.affiliation || "",
        position: userProfile.position || "",
      },
      userId: userProfile.userId,
    });

  return (
    <div className="container mx-auto py-8 max-w-2xl">
      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle className="text-2xl">マイページ</CardTitle>
          {!isEditing && (
            <Button variant="outline" size="sm" onClick={handleEdit}>
              <PencilIcon className="h-4 w-4 mr-2" />
              編集
            </Button>
          )}
        </CardHeader>
        <Form {...form}>
          <form onSubmit={handleSubmit}>
            <CardContent className="space-y-4">
              <FormField
                control={form.control}
                name="name"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel className="flex items-center">
                      名前{" "}
                      <span className="text-red-500 text-xs ml-1">必須</span>
                    </FormLabel>
                    <FormControl>
                      <Input
                        placeholder="名前を入力"
                        {...field}
                        disabled={!isEditing}
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <div className="space-y-4">
                <div>
                  <div className="flex items-center mb-1">
                    <label className="text-sm font-medium">
                      メールアドレス{" "}
                      <span className="text-red-500 text-xs ml-1">必須</span>
                    </label>
                  </div>
                  <div className="relative">
                    <Input
                      type="email"
                      value={userProfile.email}
                      disabled={true} // メールアドレスは変更不可
                      className="bg-gray-100"
                    />
                    <div className="absolute inset-y-0 right-0 flex items-center pr-3 text-gray-400">
                      <PencilOffIcon className="h-4 w-4" />
                    </div>
                  </div>
                </div>
              </div>

              {/* パスワード Area */}
              <div className="space-y-4">
                <div>
                  <div className="flex items-center mb-1">
                    <label className="text-sm font-medium">
                      パスワード{" "}
                      <span className="text-red-500 text-xs ml-1">必須</span>
                    </label>
                  </div>
                  <div className="relative">
                    <Input
                      type="password"
                      value="••••••••"
                      disabled={true} // パスワードは変更不可
                      className="bg-gray-100"
                    />
                    <div className="absolute inset-y-0 right-0 flex items-center pr-3 text-gray-400">
                      <PencilOffIcon className="h-4 w-4" />
                    </div>
                  </div>
                </div>
              </div>

              <FormField
                control={form.control}
                name="affiliation"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>組織名</FormLabel>
                    <FormControl>
                      <Input
                        placeholder="組織名を入力"
                        {...field}
                        disabled={!isEditing}
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="position"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>役職</FormLabel>
                    <FormControl>
                      <Input
                        placeholder="役職を入力"
                        {...field}
                        disabled={!isEditing}
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
            </CardContent>

            {isEditing && (
              <CardFooter className="flex justify-end space-x-2 mt-4">
                <Button variant="outline" type="button" onClick={handleCancel}>
                  <XIcon className="h-4 w-4 mr-2" />
                  キャンセル
                </Button>
                <Button type="submit">
                  <SaveIcon className="h-4 w-4 mr-2" />
                  保存
                </Button>
              </CardFooter>
            )}
          </form>
        </Form>
      </Card>

      {/* パスワード再設定モーダル */}
      <div className="mt-2 flex justify-end">
        <PasswordResetModal userId={userProfile.userId} />
      </div>
    </div>
  );
};
