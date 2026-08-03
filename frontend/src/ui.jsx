/* Общие элементы интерфейса: шапка, подвал, тосты, состояния загрузки, бейджи. */
import {
  createContext, useContext, useState, useRef, useCallback, useEffect,
} from "react";
import { NavLink, Link, useLocation, useNavigate } from "react-router-dom";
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

/* Справочные разделы открыты и гостю. Их четыре — в верхнем ряду они только
   размывали бы главное, поэтому живут в одном выпадающем меню. */
const REFERENCE = [
  { to: "/kana", glyph: "仮", label: "Кана", hint: "Хирагана и катакана целиком" },
  { to: "/kanji", glyph: "漢", label: "Кандзи", hint: "Радикалы, чтения, мнемоника" },
  { to: "/grammar", glyph: "文", label: "Грамматика", hint: "Конструкции по уровням JLPT" },
  { to: "/read", glyph: "読", label: "Чтение", hint: "Тексты с фуриганой" },
];

export function TopBar() {
  const { user, logout } = useAuth();
  const loc = useLocation();
  const navigate = useNavigate();
  const [theme, setTheme] = useState(getTheme);
  const [menu, setMenu] = useState(null);      // "ref" | "account" | null
  const [drawer, setDrawer] = useState(false);
  const barRef = useRef(null);

  const toggleTheme = () => setTheme(applyTheme(theme === "dark" ? "light" : "dark"));
  const closeAll = useCallback(() => { setMenu(null); setDrawer(false); }, []);

  // Смена адреса закрывает всё открытое, иначе меню висит поверх новой страницы.
  useEffect(() => { closeAll(); }, [loc.pathname, loc.search, closeAll]);

  // Escape и клик мимо шапки. Клики ВНУТРИ шапки не трогаем: pointerdown
  // сработал бы раньше click и успел размонтировать ссылку до перехода.
  useEffect(() => {
    if (!menu && !drawer) return;
    const onKey = (e) => { if (e.key === "Escape") closeAll(); };
    const onDown = (e) => { if (!barRef.current?.contains(e.target)) closeAll(); };
    document.addEventListener("keydown", onKey);
    document.addEventListener("pointerdown", onDown);
    return () => {
      document.removeEventListener("keydown", onKey);
      document.removeEventListener("pointerdown", onDown);
    };
  }, [menu, drawer, closeAll]);

  const refActive = REFERENCE.some(
    (r) => loc.pathname === r.to || loc.pathname.startsWith(`${r.to}/`)
  );
  const sp = user?.profile?.spirit;
  const level = user?.profile?.jlpt_level || sp?.level_label;

  const refItems = REFERENCE.map((r) => (
    <NavLink key={r.to} className="drop-item" to={r.to} onClick={() => setMenu(null)}>
      <span className="drop-glyph jp" aria-hidden="true">{r.glyph}</span>
      <span><b>{r.label}</b><small>{r.hint}</small></span>
    </NavLink>
  ));

  return (
    <header className="topbar" ref={barRef}>
      <Link className="brand" to="/home" aria-label="KOTONOHA — на главную">
        <span className="brand-hanko">言</span>
        <span className="brand-text">ことのは<small>KOTONOHA</small></span>
      </Link>

      <nav className="nav" aria-label="Основная навигация">
        <NavLink className="nav-link" to="/course">Курс</NavLink>
        {/* Повторение без входа только выкидывает на форму — гостю не показываем. */}
        {user && <NavLink className="nav-link" to="/srs">Повторение</NavLink>}
        <NavLink className="nav-link" to="/trainer">Тренажёр</NavLink>
        <div className="drop">
          <button
            type="button" id="ref-btn" className={`nav-link drop-btn${refActive ? " active" : ""}`}
            aria-haspopup="true" aria-expanded={menu === "ref"} aria-controls="ref-menu"
            onClick={() => setMenu(menu === "ref" ? null : "ref")}
          >
            Справочник<span className="caret" aria-hidden="true" />
          </button>
          <div className="drop-menu" id="ref-menu" aria-labelledby="ref-btn" hidden={menu !== "ref"}>
            {refItems}
          </div>
        </div>
      </nav>

      <div className="topbar-side">
        <button
          type="button" className="icon-btn" onClick={toggleTheme}
          title={theme === "dark" ? "Светлая тема" : "Тёмная тема"}
          aria-label={theme === "dark" ? "Включить светлую тему" : "Включить тёмную тему"}
        >
          {theme === "dark" ? "☀" : "☾"}
        </button>

        {user ? (
          <div className="drop">
            <button
              type="button" id="acct-btn" className="acct" aria-label="Меню аккаунта"
              aria-haspopup="true" aria-expanded={menu === "account"} aria-controls="acct-menu"
              onClick={() => setMenu(menu === "account" ? null : "account")}
            >
              <span className="acct-hanko jp" aria-hidden="true">{sp?.kanji || "私"}</span>
              <span className="acct-meta">
                <b>{user.display_name || user.username}</b>
                <small aria-live="polite">
                  {level || "—"} · <span className="num">{user.profile.xp}</span> XP
                </small>
              </span>
              <span className="caret" aria-hidden="true" />
            </button>
            <div className="drop-menu drop-end" id="acct-menu" aria-labelledby="acct-btn"
              hidden={menu !== "account"}>
              <Link className="drop-item" to="/profile" onClick={() => setMenu(null)}>
                <span className="drop-glyph jp" aria-hidden="true">室</span>
                <span><b>Кабинет</b><small>Прогресс и достижения</small></span>
              </Link>
              <Link className="drop-item" to="/test" onClick={() => setMenu(null)}>
                <span className="drop-glyph jp" aria-hidden="true">試</span>
                <span><b>Тест уровня</b><small>Определить JLPT заново</small></span>
              </Link>
              <hr className="drop-sep" />
              <button type="button" className="drop-item danger"
                onClick={() => { setMenu(null); logout(); navigate("/home"); }}>
                <span className="drop-glyph" aria-hidden="true">↩</span>
                <span><b>Выйти</b></span>
              </button>
            </div>
          </div>
        ) : (
          <>
            <Link className="btn btn-outline btn-sm hide-sm" to="/test">Тест уровня</Link>
            <Link className="btn btn-primary btn-sm" to="/auth">Войти</Link>
          </>
        )}

        <button
          type="button" className="icon-btn burger"
          aria-expanded={drawer} aria-controls="mobile-nav"
          aria-label={drawer ? "Закрыть меню" : "Открыть меню"}
          onClick={() => { setMenu(null); setDrawer(!drawer); }}
        >
          <span className={`burger-ico${drawer ? " x" : ""}`} aria-hidden="true" />
        </button>
      </div>

      <nav id="mobile-nav" className="drawer" aria-label="Меню разделов" hidden={!drawer}>
        <p className="drawer-cap">Занятия</p>
        <NavLink className="drawer-link" to="/course" onClick={closeAll}>
          <span className="jp" aria-hidden="true">道</span>Курс
        </NavLink>
        {user && (
          <NavLink className="drawer-link" to="/srs" onClick={closeAll}>
            <span className="jp" aria-hidden="true">習</span>Повторение
          </NavLink>
        )}
        <NavLink className="drawer-link" to="/trainer" onClick={closeAll}>
          <span className="jp" aria-hidden="true">練</span>Тренажёр
        </NavLink>
        <NavLink className="drawer-link" to="/test" onClick={closeAll}>
          <span className="jp" aria-hidden="true">試</span>Тест уровня
        </NavLink>

        <p className="drawer-cap">Справочник</p>
        {REFERENCE.map((r) => (
          <NavLink key={r.to} className="drawer-link" to={r.to} onClick={closeAll}>
            <span className="jp" aria-hidden="true">{r.glyph}</span>{r.label}
          </NavLink>
        ))}

        {user && (
          <>
            <p className="drawer-cap">Аккаунт</p>
            <NavLink className="drawer-link" to="/profile" onClick={closeAll}>
              <span className="jp" aria-hidden="true">室</span>Кабинет
            </NavLink>
            <button type="button" className="drawer-link danger"
              onClick={() => { closeAll(); logout(); navigate("/home"); }}>
              <span aria-hidden="true">↩</span>Выйти
            </button>
          </>
        )}
      </nav>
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
