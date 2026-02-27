import { BasicLayout } from "@/components/layouts/basic-layout";
import { Button } from "@/components/shared/ui-elements/button";
import { useState } from "react";
import { RegisterModal } from "./register-modal";
import { LoginModal } from "./login-modal";

export const LoginPage = () => {
  const [isRegisterModalOpen, setIsRegisterModalOpen] = useState(false);
  const [isLoginModalOpen, setIsLoginModalOpen] = useState(false);

  return (
    <BasicLayout>
      <section className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 z-20 w-full h-full flex flex-col gap-6 items-center justify-center p-4 ">
        <div className="w-full max-w-2xl bg-white rounded-lg shadow-md p-6">
          <h2 className="text-2xl font-bold text-center mb-8 text-[#005BAC]">
            ログイン/新規登録
          </h2>

          {/* ログイン/新規登録ボタン */}
          <div className="flex flex-col justify-center items-center gap-4">
            <Button
              className="w-[250px]"
              onClick={() => setIsLoginModalOpen(true)}
            >
              ログイン
            </Button>

            <Button
              variant="outline"
              className="w-[250px] text-[#005BAC]"
              onClick={() => setIsRegisterModalOpen(true)}
            >
              新規登録
            </Button>
          </div>

          {/* 新規登録モーダル */}
          <RegisterModal
            isOpen={isRegisterModalOpen}
            onOpenChange={setIsRegisterModalOpen}
          />
          {/* ログインモーダル */}
          <LoginModal
            isOpen={isLoginModalOpen}
            onOpenChange={setIsLoginModalOpen}
          />
        </div>
      </section>
    </BasicLayout>
  );
};
