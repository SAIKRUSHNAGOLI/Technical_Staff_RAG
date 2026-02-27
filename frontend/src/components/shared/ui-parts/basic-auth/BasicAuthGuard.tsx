import { ReactNode } from "react";
import { useBasicAuthGuard } from "@/hooks/useBasicAuthGuard";
import { BasicAuthDialog } from "./BasicAuthDialog";

interface BasicAuthGuardProps {
  children: ReactNode;
}

/** NOTE: MVP向けのBasic認証Guard */
export function BasicAuthGuard({ children }: BasicAuthGuardProps) {
  const {
    isBasicAuth,
    showAuthDialog,
    isLoading,
    errorMessage,
    performBasicAuth,
  } = useBasicAuthGuard();

  return (
    <>
      {/* Basic認証ダイアログ */}
      <BasicAuthDialog
        isOpen={showAuthDialog}
        onSubmit={performBasicAuth}
        isLoading={isLoading}
        errorMessage={errorMessage}
      />

      {/* Basic認証が完了している場合のみコンテンツを表示 */}
      {isBasicAuth && children}
    </>
  );
}
