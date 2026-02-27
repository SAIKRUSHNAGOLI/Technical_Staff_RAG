import { Button } from "@/components/shared/ui-elements/button";
import { Link } from "react-router";
import { UserIcon } from "lucide-react";
import { useUser } from "@/stores/user";
import { Fragment } from "react/jsx-runtime";

interface HeaderProps {
  onLogout: () => void | Promise<void>;
}

/**
 * ページ共通のHeader
 */
export const Header = ({ onLogout }: HeaderProps) => {
  const { isLoggedIn } = useUser();
  return (
    <Fragment>
      <header
        className="w-full h-[63px] border-b-[3px]"
        style={{
          borderBottom: "3px solid #005BAC",
        }}
      >
        <div className="container mx-auto px-4 py-3 flex items-center justify-between">
          {/* ロゴ/タイトル/Menu */}
          <div className="flex items-center gap-3">
            <Link to={"/"} className="flex items-center">
              <img
                src="/logo.png"
                alt="AI Agent"
                width={140}
                height={39}
                className="mr-2"
              />
              ×
              <img
                src={"/crowd-chem-logo.png"}
                alt="CrowdChem"
                width={140}
                height={39}
                className="mr-2"
              />
            </Link>

            <div className="ml-2 px-0 py-1 bg-white text-[#005BAC] text-md font-bold rounded-full">
              <Link
                to={"/"}
                className="flex items-center"
                style={{
                  color: "#005BAC",
                  fontWeight: "bold",
                }}
              >
                AI Agent
              </Link>
            </div>
          </div>

          {/* User Info / Logout / 言語切り替えボタン */}
          {isLoggedIn && (
            <div className="flex items-center gap-2">
              <Link to={"/my-page"} className="flex items-center gap-1">
                <div
                  style={{
                    color: "#222625",
                  }}
                >
                  <span className="text-md">マイページ</span>
                </div>
                <UserIcon className="text-black h-4 w-4" />
              </Link>
              {/* ログインしている場合のみ表示させる */}
              <Button variant="ghost" onClick={() => onLogout()}>
                <span className="text-md">ログアウト</span>
              </Button>
            </div>
          )}
        </div>
      </header>
    </Fragment>
  );
};
