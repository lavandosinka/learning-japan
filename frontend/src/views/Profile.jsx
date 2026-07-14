/* Личный кабинет: KPI, графики (SVG), лента активности, действия (renderProfile). */
import { useEffect, useState, useCallback } from "react";
import { useNavigate, Link } from "react-router-dom";
import Charts from "../charts";
import { api, errorMessage } from "../api";
import { useAuth } from "../auth";
import { useToast } from "../ui";
import { Loader, ErrorBox } from "./Test";

const Svg = ({ html }) => <div dangerouslySetInnerHTML={{ __html: html }} />;

/* Число плавно набирается (счётчик). При prefers-reduced-motion значение ставится сразу. */
function CountUp({ value, ms = 900 }) {
  const [v, setV] = useState(0);
  useEffect(() => {
    const reduce = window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches;
    if (reduce || !value) { setV(value || 0); return; }
    let raf, t0;
    const ease = (x) => 1 - Math.pow(1 - x, 4);
    const step = (t) => {
      t0 ??= t;
      const p = Math.min(1, (t - t0) / ms);
      setV(Math.round(value * ease(p)));
      if (p < 1) raf = requestAnimationFrame(step);
    };
    raf = requestAnimationFrame(step);
    return () => cancelAnimationFrame(raf);
  }, [value, ms]);
  return <>{v}</>;
}

function kpi(val, label) {
  return <div className="kpi" key={label}><strong>{val}</strong><span>{label}</span></div>;
}

function formatDate(iso) {
  try {
    return new Date(iso).toLocaleDateString("ru-RU", { day: "numeric", month: "short" });
  } catch { return ""; }
}

export default function Profile() {
  const { user, ready, logout, setUser } = useAuth();
  const [data, setData] = useState(null);
  const [activity, setActivity] = useState([]);
  const [err, setErr] = useState("");
  const nav = useNavigate();
  const toast = useToast();

  const load = useCallback(async () => {
    try {
      const [p, a] = await Promise.all([api.profile(), api.activity()]);
      setData(p);
      setActivity(a.results || []);
    } catch (e) {
      setErr(errorMessage(e));
    }
  }, []);

  useEffect(() => {
    if (ready && !user) { nav("/auth", { state: { from: "/profile" } }); return; }
    if (user) load();
  }, [ready, user, load, nav]);

  if (!user) return null;
  if (err) return <ErrorBox msg={err} />;
  if (!data) return <Loader />;

  const sp = data.spirit;
  const accent = sp ? sp.color : "#1f4e6b";
  const weekVals = data.weekly.map((w) => w.xp);
  const weekLabels = data.weekly.map((w) => w.day);

  async function onReset() {
    if (!confirm("Сбросить весь прогресс к началу пути?")) return;
    try {
      await api.reset();
      // обновим профиль в шапке (spirit/xp обнулились)
      const me = await api.me();
      setUser(me);
      await load();
      toast("Прогресс сброшен. Новый путь начат.");
    } catch (e) {
      setErr(errorMessage(e));
    }
  }

  return (
    <section className="section profile">
      <div className="profile-head">
        <div className="profile-id">
          <div className="profile-avatar" style={{ "--accent": accent }}>
            {sp ? sp.emoji : "👤"}
            <span className="avatar-kanji">{sp ? sp.kanji : "始"}</span>
          </div>
          <div>
            <h2>{sp ? sp.name : (user.display_name || user.username)}</h2>
            <p className="profile-level">
              {sp ? sp.level_label : "Уровень не определён"} ·{" "}
              {sp ? "дух-проводник" : <Link to="/test" className="link">пройди тест →</Link>}
            </p>
          </div>
        </div>
        <div className="profile-kpis">
          {kpi(<CountUp value={data.xp} />, "XP всего")}
          {kpi(data.streak + " дн.", "серия")}
          {kpi(data.lessons.completed + "/" + data.lessons.total, "уроков")}
          {kpi(data.kana_learned + "/" + data.kana_total, "каны")}
        </div>
      </div>

      <div className="charts-grid">
        <div className="chart-card paper">
          <h3>Профиль навыков</h3>
          <p className="chart-sub">五技 · баланс пяти умений</p>
          <Svg html={Charts.radar(data.skills)} />
        </div>
        <div className="chart-card paper">
          <h3>Общий прогресс</h3>
          <p className="chart-sub">средний уровень навыков</p>
          <Svg html={Charts.ring(data.overall_percent, "Прогресс", "владение")} />
        </div>
        <div className="chart-card paper">
          <h3>Активность за неделю</h3>
          <p className="chart-sub">XP по дням · сегодня выделен</p>
          <Svg html={Charts.bars(weekVals, weekLabels)} />
        </div>
        <div className="chart-card paper">
          <h3>Освоено каны</h3>
          <p className="chart-sub">хирагана + катакана · из {data.kana_total} знаков</p>
          <Svg html={Charts.donut(data.kana_learned, data.kana_total, "кана")} />
        </div>
      </div>

      <div className="chart-card paper ach-section">
        <div className="ach-head">
          <div>
            <h3>Достижения</h3>
            <p className="chart-sub">награды за прогресс на пути</p>
          </div>
          <span className="ach-count">{data.achievements_earned} / {data.achievements_total}</span>
        </div>
        <div className="ach-grid">
          {(data.achievements || []).map((a, n) => (
            <div key={a.code} className={"ach-row " + (a.earned ? "earned" : "locked")}
              style={{ "--accent": a.color, "--i": n }}>
              <div className="ach-medal" aria-hidden="true">{a.earned ? a.kanji : "🔒"}</div>
              <div className="ach-info">
                <h4>{a.emoji} {a.name}</h4>
                <p>{a.description}</p>
                <span className="ach-status">
                  {a.earned ? "✓ получено " + formatDate(a.earned_at) : "не получено"}
                </span>
              </div>
            </div>
          ))}
        </div>
      </div>

      <div className="profile-bottom">
        <div className="history paper">
          <h3>Лента активности</h3>
          <ul className="history-list">
            {activity.length === 0 && (
              <li><span className="hist-detail">Пока пусто — начните урок или тренажёр.</span></li>
            )}
            {activity.map((h, idx) => (
              <li key={idx}>
                <span className="hist-type">{h.activity_type}</span>
                <span className="hist-detail">{h.detail}</span>
                <span className="hist-meta">{h.xp ? "+" + h.xp + " XP · " : ""}{formatDate(h.created_at)}</span>
              </li>
            ))}
          </ul>
        </div>
        <div className="profile-actions paper">
          <h3>Действия</h3>
          <Link className="btn btn-primary block" to="/trainer">Тренироваться →</Link>
          <Link className="btn btn-ghost block" to="/lessons">К урокам</Link>
          <button className="btn btn-outline block" onClick={onReset}>Сбросить прогресс</button>
          <button className="btn btn-outline block" onClick={() => { logout(); nav("/home"); }}>Выйти</button>
          <p className="reset-note">Данные хранятся на сервере KOTONOHA.</p>
        </div>
      </div>
    </section>
  );
}
