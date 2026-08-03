/* Общие элементы интерфейса: шапка, подвал, тосты, состояния загрузки, бейджи. */
import {
  createContext, useContext, useState, useRef, useCallback, useEffect,
} from "react";
import { NavLink, Link } from "react-router-dom";
import { useAuth } from "./auth";
import { getTheme, applyTheme } from "./theme";
import { speak as ttsSpeak, ttsSupported } from "./tts";

export { speak } from "./tts";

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
    timer.current = setTimeout(() => setShow(false), 2800);
  }, []);

  useEffect(() => () => clearTimeout(timer.current), []);

  return (
    <ToastCtx.Provider value={toast}>
      {children}
      <div id="toast" className={show ? "show" : ""} role="status">{msg}</div>
    </ToastCtx.Provider>
  );
}

/* Кнопка озвучки: показывает, что речь идёт, и не даёт нажать повторно. */
export function SpeakButton({ text, rate = 0.85, title = "Озвучить", className = "" }) {
  const [playing, setPlaying] = useState(false);
  if (!ttsSupported()) return null;

  return (
    <button
      type="button"
      className={`speak-btn${playing ? " playing" : ""} ${className}`.trim()}
      title={title}
      aria-label={title}
      onClick={(e) => {
        e.stopPropagation();
        e.preventDefault();
        setPlaying(true);
        const started = ttsSpeak(text, { rate, onEnd: () => setPlaying(false) });
        if (!started) setPlaying(false);
      }}
    >
      🔊
    </button>
  );
}

/* Бейдж уровня JLPT — один вид во всём приложении. */
export function LevelChip({ level, children }) {
  if (!level) return null;
  return <span className={`level-chip lv-${level}`}>{children || level}</span>;
}

/* Шапка */
export function TopBar() {
  const { user } = useAuth();
  const [theme, setTheme] = useState(getTheme);
  const sp = user?.profile?.spirit;
  const level = user?.profile?.jlpt_level;

  const toggleTheme = () => setTheme(applyTheme(theme === "dark" ? "light" : "dark"));

  return (
    <header className="topbar">
      <Link className="brand" to="/" aria-label="KOTONOHA — на главную">
        <span className="brand-hanko">言</span>
        <span className="brand-text">ことのは<small>KOTONOHA</small></span>
      </Link>
      <nav className="nav" aria-label="Основная навигация">
        <NavLink className="nav-link" to="/home">Дом</NavLink>
        <NavLink className="nav-link" to="/test">Тест</NavLink>
        <NavLink className="nav-link" to="/course">Курс</NavLink>
        <NavLink className="nav-link" to="/kana">Кана</NavLink>
        <NavLink className="nav-link" to="/srs">Повторение</NavLink>
        <NavLink className="nav-link" to="/kanji">Кандзи</NavLink>
        <NavLink className="nav-link" to="/grammar">Грамматика</NavLink>
        <NavLink className="nav-link" to="/read">Чтение</NavLink>
        <NavLink className="nav-link" to="/trainer">Тренажёр</NavLink>
        {user && <NavLink className="nav-link" to="/profile">Кабинет</NavLink>}
        {!user && <NavLink className="nav-link" to="/auth">Войти</NavLink>}
      </nav>
      <div className="topbar-side">
        {user && (
          <div className="nav-badge show" aria-live="polite">
            {sp && <span className="kanji">{sp.kanji}</span>}
            <span>{level || sp?.level_label || "—"} · {user.profile.xp} XP</span>
          </div>
        )}
        <button
          className="theme-toggle" onClick={toggleTheme}
          title={theme === "dark" ? "Светлая тема" : "Тёмная тема"}
          aria-label={theme === "dark" ? "Включить светлую тему" : "Включить тёмную тему"}
        >
          {theme === "dark" ? "☀" : "☾"}
        </button>
      </div>
    </header>
  );
}

/* Подвал */
export function Footer() {
  return (
    <footer className="footer">
      <div className="footer-wave seigaiha" aria-hidden="true"></div>
      <div className="footer-inner">
        <span className="footer-jp">言の葉</span>
        <p>KOTONOHA · платформа изучения японского языка (React + Django). © 2026</p>
      </div>
    </footer>
  );
}

/* Скелетон вместо спиннера. */
export function Loader({ variant = "card" }) {
  if (variant === "grid") {
    return (
      <section aria-busy="true" aria-live="polite">
        <span className="sr-only">Загружаем содержимое…</span>
        <div className="skeleton" style={{ height: 40, width: "40%", marginBottom: 24 }} />
        <div className="kana-grid">
          {Array.from({ length: 24 }, (_, i) => (
            <div key={i} className="skeleton" style={{ aspectRatio: "1" }} />
          ))}
        </div>
      </section>
    );
  }
  return (
    <section aria-busy="true" aria-live="polite">
      <span className="sr-only">Загружаем содержимое…</span>
      <div className="skel-stack" style={{ maxWidth: 660, margin: "0 auto" }}>
        <div className="skeleton" style={{ height: 44, width: "55%" }} />
        <div className="skeleton" style={{ height: 14, width: "80%" }} />
        <div className="skeleton" style={{ height: 200, borderRadius: 18 }} />
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
          {Array.from({ length: 4 }, (_, i) => (
            <div key={i} className="skeleton" style={{ height: 56 }} />
          ))}
        </div>
      </div>
    </section>
  );
}

export function ErrorBox({ msg }) {
  return (
    <section className="quiz-wrap">
      <div className="quiz-card card" style={{ textAlign: "center" }}>
        <h2 className="quiz-prompt">Не удалось загрузить</h2>
        <p style={{ color: "var(--text-muted)" }}>{msg}</p>
        <p style={{ marginTop: 12, fontSize: 13, color: "var(--text-dim)" }}>
          Проверьте, что backend запущен на <code>127.0.0.1:8000</code>.
        </p>
      </div>
    </section>
  );
}

export function Empty({ glyph = "空", title, text, children }) {
  return (
    <div className="empty">
      <div className="empty-glyph" aria-hidden="true">{glyph}</div>
      <h3 style={{ marginBottom: 6 }}>{title}</h3>
      {text && <p>{text}</p>}
      {children && <div style={{ marginTop: 18 }}>{children}</div>}
    </div>
  );
}

/* Селектор уровня JLPT — общий для каталогов. */
export const LEVELS = ["N5", "N4", "N3", "N2", "N1"];

export function LevelPicker({ value, onChange, levels = LEVELS, allLabel = "Все" }) {
  return (
    <div className="seg" role="group" aria-label="Уровень JLPT">
      {allLabel && (
        <button className={`seg-btn${!value ? " active" : ""}`} onClick={() => onChange("")}>
          {allLabel}
        </button>
      )}
      {levels.map((l) => (
        <button key={l} className={`seg-btn${value === l ? " active" : ""}`}
          onClick={() => onChange(l)}>{l}</button>
      ))}
    </div>
  );
}
