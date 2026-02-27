// import { BasicAuthGuard } from "@/components/shared/ui-parts/basic-auth/BasicAuthGuard";
import HomePage from "@/pages/home";
import LoginPage from "@/pages/login";
import MyPage from "@/pages/my-page";
import NotFoundPage from "@/pages/not-found";
import TalkRoomPage from "@/pages/talk-room";
import { PatentClearanceDetailPage } from "@/components/pages/patent-clearance-detail";
import { PatentWhitespaceDetailPage } from "@/components/pages/patent-whitespace-detail";
import { KeywordClearanceDetailPage } from "@/components/pages/keyword-clearance-detail";
import { BrowserRouter, Route, Routes } from "react-router";
import ContributionsPage from "@/pages/contributions";

/**
 * ルーティングを管理するコンポーネント
 */
export const AppRouter = () => {
  return (
    <BrowserRouter>
      {/* NOTE: MVP向けのBasic認証Guard */}
      {/* <BasicAuthGuard> */}
      <Routes>
        {/* ホームページ */}
        <Route path="/" element={<HomePage />} />

        {/* ログインページ */}
        <Route path="/login" element={<LoginPage />} />

        {/* マイページ */}
        <Route path="/my-page" element={<MyPage />} />

        {/* チャットルームページ */}
        <Route path="/talk-room" element={<TalkRoomPage />} />
        {/* チャットルームページ Ver. スレッド選択状態 */}
        <Route path="/talk-room/:threadId" element={<TalkRoomPage />} />

        {/* Q&A貢献管理ページ */}
        <Route path="/contributions" element={<ContributionsPage />} />
        <Route path="/contributions/:userId" element={<ContributionsPage />} />

        {/* 特許クリアランス詳細ページ */}
        <Route
          path="/patent-clearance-detail/:comparisonId"
          element={<PatentClearanceDetailPage />}
        />

        {/* 特許ホワイトスペース探索詳細ページ */}
        <Route
          path="/patent-whitespace/detail/:comparisonId"
          element={<PatentWhitespaceDetailPage />}
        />

        {/* キーワード特許クリアランス詳細ページ */}
        <Route
          path="/keyword-clearance-detail/:comparisonId"
          element={<KeywordClearanceDetailPage />}
        />

        {/* 404ページ - 存在しないパスに対応 */}
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
      {/* </BasicAuthGuard> */}
    </BrowserRouter>
  );
};
