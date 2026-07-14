/* Каталог уроков и пошаговый плеер (renderLessons / renderLesson) на данных backend. */
import { useEffect, useState } from "react";
import { useNavigate, useParams, Link } from "react-router-dom";
import { api, errorMessage } from "../api";
import { useAuth } from "../auth";
import { speak, useToast } from "../ui";
import { useAchievements } from "../achievements";
import { Loader, ErrorBox } from "./Test";

const DONE_KEY = "kotonoha.lessonsDone.v1";
const doneSet = () => {
  try { return new Set(JSON.parse(localStorage.getItem(DONE_KEY)) || []); } catch { return new Set(); }
};
const markDone = (slug) => {
  const s = doneSet(); s.add(slug);
  localStorage.setItem(DONE_KEY, JSON.stringify([...s]));
};

/* Каталог */
export function Lessons() {
  const [lessons, setLessons] = useState(null);
  const [err, setErr] = useState("");
  const done = doneSet();

  useEffect(() => {
    api.lessons().then(setLessons).catch((e) => setErr(errorMessage(e)));
  }, []);

  if (err) return <ErrorBox msg={err} />;
  if (!lessons) return <Loader />;

  return (
    <section className="section">
      <div className="section-head">
        <span className="section-tate" aria-hidden="true">学び</span>
        <div className="section-head-body">
          <h2>Уроки</h2>
          <p className="section-desc">
            Курс из {lessons.length} занятий: от азбуки к грамматике. Порядок здесь важен.
          </p>
        </div>
      </div>
      <ol className="lesson-index">
        {lessons.map((l, n) => {
          const isDone = done.has(l.slug);
          return (
            <li key={l.slug} style={{ "--accent": l.accent_color, "--i": n }}>
              <Link className="lx-row" to={`/lesson/${l.slug}`}>
                <span className="lx-num">{String(n + 1).padStart(2, "0")}</span>
                <span className="lx-glyph" aria-hidden="true">{l.kanji}</span>
                <span className="lx-main">
                  <span className="lx-title">{l.title}</span>
                  <span className="lx-sub">{l.subtitle} — {l.description}</span>
                </span>
                <span className="lx-meta">{l.minutes} мин · +{l.xp_reward} XP</span>
                <span className={"lx-state" + (isDone ? " done" : "")}>
                  {isDone ? "✓ пройден" : "начать"}
                </span>
                <span className="lx-go" aria-hidden="true">→</span>
              </Link>
            </li>
          );
        })}
      </ol>
    </section>
  );
}

/* Плеер урока */
export function Lesson() {
  const { slug } = useParams();
  const [lesson, setLesson] = useState(null);
  const [err, setErr] = useState("");
  const [i, setI] = useState(0);
  const [mistakes, setMistakes] = useState(0);
  const [picked, setPicked] = useState(null); // {id, correct}
  const [flipped, setFlipped] = useState(false);
  const { user, reload } = useAuth();
  const nav = useNavigate();
  const toast = useToast();
  const notifyAch = useAchievements();

  useEffect(() => {
    api.lesson(slug).then(setLesson).catch((e) => setErr(errorMessage(e)));
  }, [slug]);

  if (err) return <ErrorBox msg={err} />;
  if (!lesson) return <Loader />;

  const steps = lesson.steps;
  const total = steps.length;
  const step = steps[i];
  const progress = (i / (total - 1)) * 100;
  const next = () => { setPicked(null); setFlipped(false); setI((x) => x + 1); };

  function answerQuiz(opt) {
    if (picked) return;
    const correct = !!opt.is_correct;
    setPicked({ id: opt.id, correct });
    if (!correct) setMistakes((m) => m + 1);
    setTimeout(next, 760);
  }

  async function finish() {
    if (!user) {
      nav("/auth", { state: { from: `/lesson/${slug}` } });
      toast("Войдите, чтобы сохранить прогресс урока");
      return;
    }
    try {
      const res = await api.lessonComplete(slug, mistakes);
      markDone(slug);
      await reload();
      toast(`+${res.xp_awarded} XP · урок «${lesson.title}» пройден!`);
      notifyAch(res.new_achievements);
      nav("/profile");
    } catch (e) {
      setErr(errorMessage(e));
    }
  }

  return (
    <section className="lesson-player">
      <div className="player-bar">
        <Link className="player-close" to="/lessons" aria-label="Закрыть">✕</Link>
        <div className="progress flex1" role="progressbar" aria-valuenow={i + 1} aria-valuemin={1} aria-valuemax={total}>
          <span style={{ "--p": progress / 100 }}></span>
        </div>
        <span className="player-count">{i + 1}/{total}</span>
      </div>
      <div className="player-stage paper">
        {step.step_type === "intro" && (
          <div className="lesson-step intro">
            <div className="lesson-step-kanji" style={{ color: lesson.accent_color }}>{lesson.kanji}</div>
            <h2>{lesson.title}</h2>
            <p className="lesson-step-text">{step.text}</p>
            <button className="btn btn-primary" onClick={next}>Начать <span className="arrow">→</span></button>
          </div>
        )}

        {step.step_type === "flash" && (
          <div className="lesson-step flash">
            <div className={"flash-card" + (flipped ? " flipped" : "")}
              role="button" tabIndex={0}
              aria-label={flipped ? "Показать знак" : "Показать чтение"}
              onClick={() => setFlipped((f) => !f)}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") { e.preventDefault(); setFlipped((f) => !f); }
              }}>
              <div className="flash-inner">
                <div className="flash-face flash-front">
                  <span className="flash-glyph">{step.glyph}</span>
                  <span className="flash-tap">нажми, чтобы проверить себя</span>
                </div>
                <div className="flash-face flash-back">
                  <span className="flash-romaji">{step.romaji}</span>
                  <span className="flash-hint-in">{step.hint}</span>
                </div>
              </div>
              <button className="speak-btn" title="Озвучить" aria-label="Озвучить"
                onClick={(e) => { e.stopPropagation(); speak(step.glyph); }}>🔊</button>
            </div>
            <button className="btn btn-primary" onClick={next}>Дальше <span className="arrow">→</span></button>
          </div>
        )}

        {step.step_type === "quiz" && (
          <div className="lesson-step quiz">
            {step.question.glyph && <div className="quiz-glyph small">{step.question.glyph}</div>}
            <h2 className="quiz-prompt">{step.question.prompt}</h2>
            <div className="options">
              {step.question.options.map((o) => {
                let cls = "option";
                if (picked) {
                  if (o.is_correct) cls += " correct";
                  else if (picked.id === o.id) cls += " wrong";
                }
                return (
                  <button key={o.id} className={cls} disabled={!!picked}
                    onClick={() => answerQuiz(o)}>{o.text}</button>
                );
              })}
            </div>
          </div>
        )}

        {step.step_type === "outro" && (
          <div className="lesson-step outro">
            <div className="hanko-complete">完<br />了</div>
            <h2>Урок пройден!</h2>
            <p className="lesson-step-text">{step.text}</p>
            <p className="outro-reward">+{lesson.xp_reward} XP{mistakes === 0 ? " · 🎯 без ошибок!" : ""}</p>
            <div className="result-cta">
              <button className="btn btn-primary" onClick={finish}>Забрать награду →</button>
              <Link className="btn btn-ghost" to="/lessons">К списку уроков</Link>
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
