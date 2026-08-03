/* Дашборд вошедшего студента: цель дня, серия, продолжение курса и очереди повторений. */
import { useEffect, useState, useCallback } from "react";
import { Link } from "react-router-dom";
import { api, errorMessage } from "../api";
import { useAuth } from "../auth";
import { Loader, ErrorBox, LevelChip } from "../ui";
import { countUp } from "../fx";

/* Кольцо дневной цели. */
function GoalRing({ percent, xp, goal, size = 132 }) {
  const r = (size - 14) / 2;
  const c = 2 * Math.PI * r;
  const [shown, setShown] = useState(0);

  useEffect(() => countUp(0, xp, 900, setShown), [xp]);

  return (
    <div className="ring-wrap" style={{ width: size, height: size }}>
      <svg className="ring-svg" width={size} height={size} aria-hidden="true">
        <defs>
          <linearGradient id="ringGrad" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="var(--accent)" />
            <stop offset="100%" stopColor="var(--accent-2)" />
          </linearGradient>
        </defs>
        <circle className="ring-track" cx={size / 2} cy={size / 2} r={r}
          fill="none" strokeWidth="9" />
        <circle className="ring-value" cx={size / 2} cy={size / 2} r={r}
          fill="none" strokeWidth="9"
          strokeDasharray={c}
          strokeDashoffset={c * (1 - Math.min(1, percent / 100))} />
      </svg>
      <div className="ring-center">
        <span className="ring-num">{shown}</span>
        <span className="ring-label">из {goal} XP</span>
      </div>
    </div>
  );
}

function StatTile({ icon, value, label }) {
  return (
    <div className="stat-tile">
      <span className="stat-tile-icon" aria-hidden="true">{icon}</span>
      <div>
        <strong className="num">{value}</strong>
        <span>{label}</span>
      </div>
    </div>
  );
}

/* Карточка колоды повторений: сколько ждёт сегодня. */
function DeckCard({ to, glyph, color, title, stats }) {
  const due = (stats?.due || 0) + (stats?.new || 0);
  return (
    <Link className="quick-card lift" to={to} style={{ "--qc": color }}>
      <span className="quick-glyph">{glyph}</span>
      <h3>{title}</h3>
      <p>
        {stats
          ? `${stats.started} из ${stats.catalog} начато · ${stats.mastered} закреплено`
          : "—"}
      </p>
      <span className={`quick-badge${due ? "" : " zero"}`}>{due}</span>
    </Link>
  );
}

export default function Dashboard() {
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [activity, setActivity] = useState([]);
  const [err, setErr] = useState("");

  const load = useCallback(async () => {
    try {
      const [profile, feed] = await Promise.all([api.profile(), api.activity()]);
      setData(profile);
      setActivity((feed.results || []).slice(0, 6));
    } catch (e) {
      setErr(errorMessage(e));
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  if (err) return <ErrorBox msg={err} />;
  if (!data) return <Loader />;

  const name = user.display_name || user.username;
  const hour = new Date().getHours();
  const greeting =
    hour < 5 ? "Доброй ночи" : hour < 12 ? "Доброе утро"
      : hour < 18 ? "Добрый день" : "Добрый вечер";
  const nextLesson = data.lessons.next;
  const srs = data.srs || {};
  const totalDue = Object.values(srs).reduce((n, d) => n + (d.due || 0), 0);

  return (
    <>
      <div className="dash-head">
        <div className="dash-greet">
          <h1>{greeting}, {name}</h1>
          <div className="dash-greet-meta">
            {data.jlpt_level
              ? <LevelChip level={data.jlpt_level}>
                  {data.jlpt_level} · {data.cefr_level}
                </LevelChip>
              : <Link className="link" to="/test">Пройдите тест, чтобы узнать уровень →</Link>}
            <span className={`streak-badge${data.streak ? "" : " cold"}`}>
              <span className="streak-flame" aria-hidden="true">🔥</span>
              {data.streak} дн. подряд
            </span>
            {data.streak_freezes > 0 && (
              <span className="queue-chip" title="Одна заморозка гасит один пропущенный день">
                ❄ заморозок: <b>{data.streak_freezes}</b>
              </span>
            )}
          </div>
        </div>
        <GoalRing percent={data.daily.percent} xp={data.daily.xp} goal={data.daily.goal} />
      </div>

      <div className="dash-top">
        {nextLesson ? (
          <Link className="continue-card lift" to={`/lesson/${nextLesson.slug}`}>
            <span className="continue-glyph" style={{ background: nextLesson.accent_color }}>
              {nextLesson.kanji}
            </span>
            <div className="continue-body">
              <div className="continue-kicker">Продолжить курс</div>
              <h3>{nextLesson.title}</h3>
              <p className="continue-meta">
                {nextLesson.minutes} мин · урок {data.lessons.completed + 1} из {data.lessons.total}
              </p>
            </div>
            <span className="btn btn-primary">Начать <span className="arrow">→</span></span>
          </Link>
        ) : (
          <div className="continue-card">
            <span className="continue-glyph">卒</span>
            <div className="continue-body">
              <div className="continue-kicker">Курс пройден</div>
              <h3>Все {data.lessons.total} уроков завершены</h3>
              <p className="continue-meta">Держите форму повторением и тренажёром.</p>
            </div>
          </div>
        )}

        <div className="dash-stats">
          <StatTile icon="⭐" value={`${data.xp} XP`}
            label={`Уровень ${data.level.level} · до следующего ${data.level.next_at - data.xp} XP`} />
          <StatTile icon="📚" value={`${data.lessons.completed}/${data.lessons.total}`}
            label="уроков пройдено" />
          <StatTile icon="🀄" value={`${data.kana_learned}/${data.kana_total}`} label="знаков каны" />
        </div>
      </div>

      <section className="section">
        <div className="section-head">
          <span className="section-tate" aria-hidden="true">復習</span>
          <div className="section-head-body">
            <h2>Повторение</h2>
            <p className="section-desc">
              {totalDue
                ? `Сегодня ждёт ${totalDue} ${plural(totalDue, "карточка", "карточки", "карточек")} — интервалы подобраны алгоритмом SM-2.`
                : "Просроченных карточек нет. Можно взять новые из любой колоды."}
            </p>
          </div>
        </div>
        <div className="quick-grid">
          <DeckCard to="/srs?deck=vocab" glyph="語" color="var(--accent)"
            title="Лексика" stats={srs.vocab} />
          <DeckCard to="/srs?deck=kanji" glyph="漢" color="var(--accent-2)"
            title="Кандзи" stats={srs.kanji} />
          <DeckCard to="/srs?deck=kana" glyph="仮" color="var(--teal)"
            title="Кана" stats={srs.kana} />
          <DeckCard to="/srs?deck=grammar" glyph="文" color="var(--violet)"
            title="Грамматика" stats={srs.grammar} />
        </div>
      </section>

      <section className="section">
        <div className="section-head">
          <span className="section-tate" aria-hidden="true">練習</span>
          <div className="section-head-body">
            <h2>Практика</h2>
            <p className="section-desc">Разминка, когда очередь повторений пуста.</p>
          </div>
        </div>
        <div className="quick-grid">
          <Link className="quick-card lift" to="/trainer" style={{ "--qc": "var(--accent)" }}>
            <span className="quick-glyph">稽</span>
            <h3>Тренажёр</h3>
            <p>Случайные задания со всех тем — держите серию верных ответов</p>
          </Link>
          <Link className="quick-card lift" to="/kana" style={{ "--qc": "var(--teal)" }}>
            <span className="quick-glyph">仮</span>
            <h3>Таблица каны</h3>
            <p>Обе азбуки с мнемониками, озвучкой и отметкой освоенного</p>
          </Link>
          <Link className="quick-card lift" to="/read" style={{ "--qc": "var(--violet)" }}>
            <span className="quick-glyph">読</span>
            <h3>Режим чтения</h3>
            <p>Вставьте японский текст — получите фуригану и перевод по клику</p>
          </Link>
        </div>
      </section>

      {activity.length > 0 && (
        <section className="section">
          <div className="section-head">
            <span className="section-tate" aria-hidden="true">記録</span>
            <div className="section-head-body">
              <h2>Последние события</h2>
              <p className="section-desc">
                Полная лента и статистика — в <Link className="link" to="/profile">кабинете</Link>.
              </p>
            </div>
          </div>
          <ul className="feed">
            {activity.map((h, i) => (
              <li key={i}>
                <span className="feed-type">{h.activity_type}</span>
                <span className="feed-detail">{h.detail}</span>
                <span className="feed-meta">
                  {h.xp ? `+${h.xp} XP · ` : ""}{formatDate(h.created_at)}
                </span>
              </li>
            ))}
          </ul>
        </section>
      )}
    </>
  );
}

function plural(n, one, few, many) {
  const mod10 = n % 10;
  const mod100 = n % 100;
  if (mod10 === 1 && mod100 !== 11) return one;
  if (mod10 >= 2 && mod10 <= 4 && (mod100 < 10 || mod100 >= 20)) return few;
  return many;
}

function formatDate(iso) {
  try {
    return new Date(iso).toLocaleDateString("ru-RU", { day: "numeric", month: "short" });
  } catch {
    return "";
  }
}
