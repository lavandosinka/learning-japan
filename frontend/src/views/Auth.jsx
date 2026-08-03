/* Вход и регистрация студента. */
import { useState } from "react";
import { useNavigate, useLocation, Link } from "react-router-dom";
import { useAuth } from "../auth";
import { errorMessage } from "../api";
import { useToast } from "../ui";

export default function Auth() {
  const [mode, setMode] = useState("login"); // login | register
  const [form, setForm] = useState({ username: "", email: "", password: "", display_name: "" });
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const { login, register } = useAuth();
  const nav = useNavigate();
  const loc = useLocation();
  const toast = useToast();
  const dest = loc.state?.from || "/home";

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
      <div className="card auth-card" style={{ width: "min(460px, 100%)" }}>
        <div className="quiz-top">
          <span className="hanko-sm">{mode === "login" ? "入" : "新"}</span>
          <div className="quiz-meta">
            <span>{mode === "login" ? "Вход в KOTONOHA" : "Регистрация"}</span>
          </div>
        </div>

        <div className="seg block" role="tablist" aria-label="Способ входа">
          <button type="button" role="tab" aria-selected={mode === "login"}
            className={"seg-btn" + (mode === "login" ? " active" : "")}
            onClick={() => { setMode("login"); setErr(""); }}>Вход</button>
          <button type="button" role="tab" aria-selected={mode === "register"}
            className={"seg-btn" + (mode === "register" ? " active" : "")}
            onClick={() => { setMode("register"); setErr(""); }}>Регистрация</button>
        </div>

        {err && <p className="form-error">{err}</p>}

        <form onSubmit={submit}>
          <div className="form-field">
            <label htmlFor="af-username">Имя пользователя</label>
            <input id="af-username" value={form.username} onChange={upd("username")}
              autoComplete="username" required />
          </div>

          {mode === "register" && (
            <>
              <div className="form-field">
                <label htmlFor="af-email">Email</label>
                <input id="af-email" type="email" value={form.email} onChange={upd("email")}
                  autoComplete="email" required />
              </div>
              <div className="form-field">
                <label htmlFor="af-name">Отображаемое имя</label>
                <input id="af-name" value={form.display_name} onChange={upd("display_name")} />
              </div>
            </>
          )}

          <div className="form-field">
            <label htmlFor="af-password">Пароль</label>
            <input id="af-password" type="password" value={form.password}
              onChange={upd("password")}
              autoComplete={mode === "login" ? "current-password" : "new-password"} required />
          </div>

          <button className="btn btn-primary block" type="submit" disabled={busy}
            style={{ marginTop: 20 }}>
            {busy ? "Подождите…" : mode === "login" ? "Войти" : "Создать аккаунт"}
            <span className="arrow">→</span>
          </button>
        </form>

        <p style={{ textAlign: "center", marginTop: 14, fontSize: 13.5, color: "var(--text-muted)" }}>
          <Link to="/home" className="link">← на главную</Link>
        </p>
      </div>
    </section>
  );
}
