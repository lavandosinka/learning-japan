/* Вход / регистрация студента. Стилизовано существующими классами макета
   (.quiz-wrap, .paper, .btn) + аккуратные инлайновые стили полей под палитру. */
import { useState } from "react";
import { useNavigate, useLocation, Link } from "react-router-dom";
import { useAuth } from "../auth";
import { errorMessage } from "../api";
import { useToast } from "../ui";

const inputStyle = {
  width: "100%",
  padding: "13px 16px",
  borderRadius: "12px",
  border: "1.5px solid var(--line)",
  background: "var(--washi-2)",
  fontFamily: "var(--sans)",
  fontSize: "15px",
  color: "var(--sumi)",
  marginTop: "6px",
};
const labelStyle = { display: "block", fontSize: "13.5px", color: "var(--ink-2)", marginBottom: "2px" };

export default function Auth() {
  const [mode, setMode] = useState("login"); // login | register
  const [form, setForm] = useState({ username: "", email: "", password: "", display_name: "" });
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const { login, register } = useAuth();
  const nav = useNavigate();
  const loc = useLocation();
  const toast = useToast();
  const dest = loc.state?.from || "/profile";

  const upd = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setErr("");
    try {
      if (mode === "login") {
        await login(form.username, form.password);
        toast("С возвращением!");
      } else {
        await register(form);
        toast("Аккаунт создан. Добро пожаловать!");
      }
      nav(dest, { replace: true });
    } catch (e2) {
      setErr(errorMessage(e2, "Не удалось выполнить вход"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="quiz-wrap">
      <div className="quiz-card paper" style={{ width: "min(460px, 100%)" }}>
        <div className="quiz-top">
          <span className="hanko-sm">{mode === "login" ? "入" : "新"}</span>
          <div className="quiz-meta">
            <span>{mode === "login" ? "Вход в KOTONOHA" : "Регистрация"}</span>
          </div>
        </div>

        <div className="seg" role="tablist" aria-label="Способ входа">
          <button type="button" role="tab" aria-selected={mode === "login"}
            className={"seg-btn" + (mode === "login" ? " active" : "")}
            onClick={() => { setMode("login"); setErr(""); }}>Вход</button>
          <button type="button" role="tab" aria-selected={mode === "register"}
            className={"seg-btn" + (mode === "register" ? " active" : "")}
            onClick={() => { setMode("register"); setErr(""); }}>Регистрация</button>
        </div>

        <form onSubmit={submit}>
          <label style={labelStyle}>Имя пользователя
            <input style={inputStyle} value={form.username} onChange={upd("username")}
              autoComplete="username" required />
          </label>
          {mode === "register" && (
            <>
              <div style={{ height: 14 }} />
              <label style={labelStyle}>Email
                <input style={inputStyle} type="email" value={form.email} onChange={upd("email")}
                  autoComplete="email" required />
              </label>
              <div style={{ height: 14 }} />
              <label style={labelStyle}>Отображаемое имя
                <input style={inputStyle} value={form.display_name} onChange={upd("display_name")} />
              </label>
            </>
          )}
          <div style={{ height: 14 }} />
          <label style={labelStyle}>Пароль
            <input style={inputStyle} type="password" value={form.password} onChange={upd("password")}
              autoComplete={mode === "login" ? "current-password" : "new-password"} required />
          </label>

          {err && <p style={{ color: "var(--shu)", fontSize: 14, marginTop: 14 }}>{err}</p>}

          <button className="btn btn-primary block" type="submit" disabled={busy}
            style={{ marginTop: 22 }}>
            {busy ? "Подождите…" : mode === "login" ? "Войти" : "Создать аккаунт"} <span className="arrow">→</span>
          </button>
        </form>

        <p style={{ textAlign: "center", marginTop: 16, fontSize: 13.5, color: "var(--sumi-soft)" }}>
          <Link to="/home" className="link">← на главную</Link>
        </p>
      </div>
    </section>
  );
}
