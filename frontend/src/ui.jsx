/* Общие элементы интерфейса: шапка, подвал, тосты, озвучка (TTS). Разметка 1:1 с макетом. */
import { createContext, useContext, useState, useRef, useCallback } from "react";
import { NavLink, Link } from "react-router-dom";
import { useAuth } from "./auth";

/* Озвучка (TTS) */
export function speak(text) {
  const jp = (String(text || "").match(/[぀-ヿ㐀-鿿ぁ-んァ-ン]+/g) || []).join("");
  if (!jp || !("speechSynthesis" in window)) return;
  try {
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(jp);
    u.lang = "ja-JP";
    u.rate = 0.85;
    const v = window.speechSynthesis.getVoices().find((x) => /ja/i.test(x.lang));
    if (v) u.voice = v;
    window.speechSynthesis.speak(u);
  } catch {
    /* нет голоса, молча выходим */
  }
}

/* Тосты */
const ToastCtx = createContext(() => {});
export const useToast = () => useContext(ToastCtx);

export function ToastProvider({ children }) {
  const [msg, setMsg] = useState("");
  const [show, setShow] = useState(false);
  const timer = useRef();

  const toast = useCallback((text) => {
    setMsg(text);
    setShow(true);
    clearTimeout(timer.current);
    timer.current = setTimeout(() => setShow(false), 2600);
  }, []);

  return (
    <ToastCtx.Provider value={toast}>
      {children}
      <div id="toast" className={show ? "show" : ""}>{msg}</div>
    </ToastCtx.Provider>
  );
}

/* Шапка */
export function TopBar() {
  const { user } = useAuth();
  const sp = user?.profile?.spirit;
  return (
    <header className="topbar">
      <Link className="brand" to="/home" aria-label="KOTONOHA — на главную">
        <span className="brand-hanko">言</span>
        <span className="brand-text">ことのは<small>KOTONOHA</small></span>
      </Link>
      <nav className="nav" aria-label="Основная навигация">
        <NavLink className="nav-link" to="/home">Дом</NavLink>
        <NavLink className="nav-link" to="/test">Тест</NavLink>
        <NavLink className="nav-link" to="/lessons">Уроки</NavLink>
        <NavLink className="nav-link" to="/trainer">Тренажёр</NavLink>
        {user && <NavLink className="nav-link" to="/profile">Кабинет</NavLink>}
        {!user && <NavLink className="nav-link" to="/auth">Войти</NavLink>}
      </nav>
      <div id="nav-badge" className={"nav-badge" + (sp ? " show" : "")} aria-live="polite">
        {sp && (
          <>
            <span className="kanji">{sp.kanji}</span>
            <span>{sp.level_label} · {user.profile.xp} XP</span>
          </>
        )}
      </div>
    </header>
  );
}

/* Подвал */
export function Footer() {
  return (
    <footer className="footer">
      <div className="footer-wave" aria-hidden="true"></div>
      <div className="footer-inner">
        <span className="footer-jp">言の葉</span>
        <p>KOTONOHA · приложение для изучения японского языка (React + Django). © 2026</p>
      </div>
    </footer>
  );
}
