import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import {
  HashRouter, Routes, Route, Navigate, Outlet, useLocation,
} from "react-router-dom";

import { initTheme } from "./theme";
import { AuthProvider, useAuth } from "./auth";
import { AchievementProvider } from "./achievements";
import { ToastProvider, TopBar, Footer } from "./ui";

import Landing from "./views/Landing";
import Dashboard from "./views/Dashboard";
import Auth from "./views/Auth";
import { Placement, PlacementResult } from "./views/Placement";
import { Course, Lesson } from "./views/Course";
import Kana from "./views/Kana";
import Srs from "./views/Srs";
import { KanjiList, KanjiDetail } from "./views/Kanji";
import Grammar from "./views/Grammar";
import ReadMode from "./views/ReadMode";
import Trainer from "./views/Trainer";
import Profile from "./views/Profile";

// Тему ставим до первого кадра, иначе мелькнёт чужая палитра.
initTheme();

function Layout() {
  const loc = useLocation();
  return (
    <>
      <TopBar />
      {/* key по пути перезапускает анимацию появления страницы. */}
      <main id="app" className="app">
        <div className="page-content" key={loc.pathname}>
          <Outlet />
        </div>
      </main>
      <Footer />
    </>
  );
}

/* Дом: гостю — лендинг, вошедшему — дашборд. */
function Home() {
  const { user, ready } = useAuth();
  if (!ready) return null;
  return user ? <Dashboard /> : <Landing />;
}

createRoot(document.getElementById("root")).render(
  <StrictMode>
    <HashRouter>
      <AuthProvider>
        <ToastProvider>
          <AchievementProvider>
            <Routes>
              <Route element={<Layout />}>
                <Route path="/" element={<Navigate to="/home" replace />} />
                <Route path="/home" element={<Home />} />
                <Route path="/auth" element={<Auth />} />
                <Route path="/test" element={<Placement />} />
                <Route path="/result" element={<PlacementResult />} />
                <Route path="/course" element={<Course />} />
                <Route path="/lesson/:slug" element={<Lesson />} />
                <Route path="/kana" element={<Kana />} />
                <Route path="/srs" element={<Srs />} />
                <Route path="/kanji" element={<KanjiList />} />
                <Route path="/kanji/:char" element={<KanjiDetail />} />
                <Route path="/grammar" element={<Grammar />} />
                <Route path="/read" element={<ReadMode />} />
                <Route path="/trainer" element={<Trainer />} />
                <Route path="/profile" element={<Profile />} />
                {/* Старые адреса каталога уроков. */}
                <Route path="/lessons" element={<Navigate to="/course" replace />} />
                <Route path="*" element={<Navigate to="/home" replace />} />
              </Route>
            </Routes>
          </AchievementProvider>
        </ToastProvider>
      </AuthProvider>
    </HashRouter>
  </StrictMode>
);
