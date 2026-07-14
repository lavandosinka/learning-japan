import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import {
  HashRouter, Routes, Route, Navigate, Outlet, useLocation,
} from "react-router-dom";

import { AuthProvider } from "./auth";
import { AchievementProvider } from "./achievements";
import { ToastProvider, TopBar, Footer } from "./ui";
import Home from "./views/Home";
import Auth from "./views/Auth";
import { Test, Result } from "./views/Test";
import { Lessons, Lesson } from "./views/Lessons";
import Trainer from "./views/Trainer";
import Profile from "./views/Profile";

// Прогреваем голоса TTS (часть браузеров грузит их асинхронно).
if ("speechSynthesis" in window) window.speechSynthesis.getVoices();

function Layout() {
  const loc = useLocation();
  // key по пути перезапускает анимацию появления .view-in (как в исходном макете).
  return (
    <>
      <TopBar />
      <main id="app" className="app view-in" key={loc.pathname}>
        <Outlet />
      </main>
      <Footer />
    </>
  );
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
              <Route path="/test" element={<Test />} />
              <Route path="/result" element={<Result />} />
              <Route path="/lessons" element={<Lessons />} />
              <Route path="/lesson/:slug" element={<Lesson />} />
              <Route path="/trainer" element={<Trainer />} />
              <Route path="/profile" element={<Profile />} />
              <Route path="*" element={<Navigate to="/home" replace />} />
            </Route>
          </Routes>
          </AchievementProvider>
        </ToastProvider>
      </AuthProvider>
    </HashRouter>
  </StrictMode>
);
