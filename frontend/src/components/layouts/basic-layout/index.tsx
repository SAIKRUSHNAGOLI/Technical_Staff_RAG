import { ReactNode } from "react";
import { Header } from "@/components/shared/ui-parts/header";
import { SidebarProvider } from "@/components/shared/ui-elements/sidebar";
import { useUser } from "@/stores/user";

/**
 * 共通のBasic Layout
 *
 * - Header
 * - Main Area
 */
export const BasicLayout = ({ children }: { children: ReactNode }) => {
  const { handleLogout } = useUser();
  return (
    <div className="flex flex-col h-screen w-full">
      <Header onLogout={() => handleLogout()} />
      <SidebarProvider>
        <div className="flex flex-col w-full">
          <main className="flex gap-2 flex-1 overflow-hidden">{children}</main>
        </div>
      </SidebarProvider>
    </div>
  );
};
