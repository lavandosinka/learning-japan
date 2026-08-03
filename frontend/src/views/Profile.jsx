/* Личный кабинет: показатели, графики, достижения, лента активности и действия. */
import { useEffect, useState, useCallback } from "react";
import { useNavigate, Link } from "react-router-dom";
import Charts from "../charts";
import { api, errorMessage } from "../api";
import { useAuth } from "../auth";
import { Loader, ErrorBox, LevelChip, useToast } from "../ui";
import { countUp } from "../fx";

const Svg = ({ html }) => <div dangerouslySetInnerHTML={{ __html: html }} />;

function CountUp({ value, ms = 900 }) {
  const [v, setV] = useState(0);
  useEffect(() => countUp(0, value || 0, ms, setV), [value, ms]);
  return <>{v}</>;
}

function kpi(val, label, key) {
  return <div className="kpi" key={key || label}><strong>{val}</strong><span>{label}</span></div>;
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
  const accent = sp ? sp.color : "var(--accent)";
  const weekVals = data.weekly.map((w) => w.xp);
  const weekLabels = data.weekly.map((w) => w.day);
  const srs = data.srs || {};
  const srsTotals = Object.values(srs).reduce(
    (acc, d) => ({
      started: acc.started + d.started,
      catalog: acc.catalog + d.catalog,
      mastered: acc.mastered + d.mastered,
      due: acc.due + d.due,
    }),
    { started: 0, catalog: 0, mastered: 0, due: 0 }
  );

  async function onReset() {
    if (!confirm("Сбросить весь прогресс к началу пути? Это необратимо.")) return;
    try {
      await api.reset();
      const me = await api.me();
      setUser(me);
      await load();
      toast("Прогресс сброшен. Новый путь начат.");
    } catch (e) {
      setErr(errorMessage(e));
    }
  }

  return (
    <section className="section">
      <div className="profile-head">
        <div className="profile-id">
          <div className="profile-avatar" style={{ "--accent-c": accent }}>
            {sp ? sp.emoji : "👤"}
            <span className="avatar-kanji">{sp ? sp.kanji : "始"}</span>
          </div>
          <div>
            <h2>{user.display_name || user.username}</h2>
            <p className="profile-level" style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
              {data.jlpt_level
                ? <>
                    <LevelChip level={data.jlpt_level}>
                      {data.jlpt_level} · CEFR {data.cefr_level}
                    </LevelChip>
                    {sp && <span>дух-проводник: {sp.name}</span>}
                  </>
                : <Link to="/test" className="link">пройдите тест, чтобы узнать уровень →</Link>}
            </p>
          </div>
        </div>
        <div className="profile-kpis">
          {kpi(<CountUp value={data.xp} />, "XP всего")}
          {kpi(data.level.level, `уровень · до след. ${data.level.next_at - data.xp}`)}
          {kpi(data.streak + " дн.", `серия · рекорд ${data.best_streak}`)}
          {kpi(data.lessons.completed + "/" + data.lessons.total, "уроков")}
          {kpi(data.kana_learned + "/" + data.kana_total, "каны")}
        </div>
      </div>

      <div className="charts-grid">
        <div className="chart-card card">
          <h3>Профиль навыков</h3>
          <p className="chart-sub">五技 · баланс пяти умений</p>
          <Svg html={Charts.radar(data.skills)} />
        </div>
        <div className="chart-card card">
          <h3>Общий прогресс</h3>
          <p className="chart-sub">средний уровень навыков</p>
          <Svg html={Charts.ring(data.overall_percent, "Прогресс", "владение")} />
        </div>
        <div className="chart-card card">
          <h3>Активность за неделю</h3>
          <p className="chart-sub">XP по дням · сегодня выделен</p>
          <Svg html={Charts.bars(weekVals, weekLabels)} />
        </div>
        <div className="chart-card card">
          <h3>Освоено каны</h3>
          <p className="chart-sub">хирагана + катакана · из {data.kana_total} знаков</p>
          <Svg html={Charts.donut(data.kana_learned, data.kana_total, "кана")} />
        </div>
      </div>

      <div className="chart-card card ach-section">
        <div className="ach-head">
          <div>
            <h3>Интервальное повторение</h3>
            <p className="chart-sub">
              {srsTotals.started} из {srsTotals.catalog} элементов в работе ·{" "}
              {srsTotals.mastered} закреплено
            </p>
          </div>
          <span className="ach-count">{srsTotals.due} к повтору</span>
        </div>
        <div className="quick-grid" style={{ marginTop: 12 }}>
          {[
            ["vocab", "Лексика", "語", "var(--accent)"],
            ["kanji", "Кандзи", "漢", "var(--accent-2)"],
            ["kana", "Кана", "仮", "var(--teal)"],
            ["grammar", "Грамматика", "文", "var(--violet)"],
          ].map(([code, label, glyph, color]) => {
            const d = srs[code] || { started: 0, catalog: 0, due: 0, mastered: 0 };
            return (
              <Link key={code} className="quick-card lift" to={`/srs?deck=${code}`}
                style={{ "--qc": color }}>
                <span className="quick-glyph">{glyph}</span>
                <h3>{label}</h3>
                <p>{d.started}/{d.catalog} начато · {d.mastered} закреплено</p>
                <span className={`quick-badge${d.due ? "" : " zero"}`}>{d.due}</span>
              </Link>
            );
          })}
        </div>
      </div>

      <div className="chart-card card ach-section">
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
              style={{ "--accent-c": a.color, "--i": n }}>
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
        <div className="history card">
          <h3>Лента активности</h3>
          <ul className="feed">
            {activity.length === 0 && (
              <li><span className="feed-detail">Пока пусто — начните урок или повторение.</span></li>
            )}
            {activity.map((h, idx) => (
              <li key={idx}>
                <span className="feed-type">{h.activity_type}</span>
                <span className="feed-detail">{h.detail}</span>
                <span className="feed-meta">
                  {h.xp ? "+" + h.xp + " XP · " : ""}{formatDate(h.created_at)}
                </span>
              </li>
            ))}
          </ul>
        </div>
        <div className="profile-actions card">
          <h3>Действия</h3>
          <Link className="btn btn-primary block" to="/srs">Повторять карточки →</Link>
          <Link className="btn btn-ghost block" to="/course">К программе курса</Link>
          <Link className="btn btn-ghost block" to="/test">Пройти тест заново</Link>
          <button className="btn btn-outline block" onClick={onReset}>Сбросить прогресс</button>
          <button className="btn btn-outline block"
            onClick={() => { logout(); nav("/home"); }}>Выйти</button>
          <p className="reset-note">Данные хранятся на сервере KOTONOHA.</p>
        </div>
      </div>
    </section>
  );
}
