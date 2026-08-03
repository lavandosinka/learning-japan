/*
  Программа курса по фазам и пошаговый плеер урока.

  Урок уровня N5 и выше проходит все четыре навыка JLPT: карточки лексики,
  разбор грамматики, проверка, чтение и аудирование. Все типы шагов
  отрисовываются здесь.
*/
import { useEffect, useRef, useState, useCallback } from "react";
import { useNavigate, useParams, Link } from "react-router-dom";
import { api, errorMessage } from "../api";
import { useAuth } from "../auth";
import { Loader, ErrorBox, LevelChip, SpeakButton, useToast } from "../ui";
import { useAchievements } from "../achievements";
import { celebrateCorrect, wrongAnswer, celebrateScreen, countUp } from "../fx";

const DONE_KEY = "kotonoha.lessonsDone.v1";
const doneSet = () => {
  try { return new Set(JSON.parse(localStorage.getItem(DONE_KEY)) || []); }
  catch { return new Set(); }
};
const markDone = (slug) => {
  const s = doneSet();
  s.add(slug);
  localStorage.setItem(DONE_KEY, JSON.stringify([...s]));
};

/* Программа курса */
export function Course() {
  const [data, setData] = useState(null);
  const [err, setErr] = useState("");
  const done = doneSet();

  useEffect(() => {
    api.curriculum().then(setData).catch((e) => setErr(errorMessage(e)));
  }, []);

  if (err) return <ErrorBox msg={err} />;
  if (!data) return <Loader />;

  let counter = 0;

  return (
    <section className="section">
      <div className="section-head">
        <span className="section-tate" aria-hidden="true">学び</span>
        <div className="section-head-body">
          <h2>Программа курса</h2>
          <p className="section-desc">
            {data.total_lessons} уроков в шести фазах: сначала обе азбуки,
            затем ступени JLPT от N5 к N1. Порядок здесь несёт смысл —
            каждая фаза опирается на предыдущую.
          </p>
        </div>
      </div>

      {data.phases.filter((p) => p.lessons_count > 0).map((phase) => (
        <div className="phase-block" key={phase.code}>
          <div className="phase-head">
            <h3>{phase.label}</h3>
            <span className="phase-count">
              {phase.lessons_count} {plural(phase.lessons_count, "урок", "урока", "уроков")}
            </span>
          </div>
          {phase.units.map((unit) => (
            <div key={unit.title}>
              {unit.title !== "—" && <div className="unit-title">{unit.title}</div>}
              <ol className="lesson-index">
                {unit.lessons.map((l, n) => {
                  counter += 1;
                  const isDone = done.has(l.slug);
                  return (
                    <li key={l.slug} style={{ "--i": n }}>
                      <Link className="lx-row" to={`/lesson/${l.slug}`}
                        style={{ "--accent-c": l.accent_color }}>
                        <span className="lx-num">{String(counter).padStart(2, "0")}</span>
                        <span className="lx-glyph" aria-hidden="true">{l.kanji}</span>
                        <span className="lx-main">
                          <span className="lx-title">{l.title}</span>
                          <span className="lx-sub">{l.description}</span>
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
            </div>
          ))}
        </div>
      ))}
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
  const [picked, setPicked] = useState(null);   // { id, correct }
  const [flipped, setFlipped] = useState(false);
  const [reward, setReward] = useState(null);   // экран награды после завершения
  const optionsRef = useRef(null);

  const { user, reload } = useAuth();
  const nav = useNavigate();
  const toast = useToast();
  const notifyAch = useAchievements();

  useEffect(() => {
    api.lesson(slug).then(setLesson).catch((e) => setErr(errorMessage(e)));
  }, [slug]);

  const step = lesson?.steps?.[i];
  const total = lesson?.steps?.length || 0;

  const next = useCallback(() => {
    setPicked(null);
    setFlipped(false);
    setI((x) => Math.min(x + 1, total - 1));
  }, [total]);

  const answerQuiz = useCallback((opt) => {
    if (picked) return;
    const correct = !!opt.is_correct;
    setPicked({ id: opt.id, correct });
    if (correct) celebrateCorrect(optionsRef.current);
    else {
      wrongAnswer(optionsRef.current);
      setMistakes((m) => m + 1);
    }
    setTimeout(next, 900);
  }, [picked, next]);

  /* Клавиатура: 1–4 — ответ, пробел/Enter — дальше и переворот карточки. */
  useEffect(() => {
    if (!step) return;
    const onKey = (e) => {
      const hasQuestion = !!step.question;
      if (hasQuestion && !picked) {
        const n = Number(e.key);
        if (n >= 1 && n <= step.question.options.length) {
          e.preventDefault();
          answerQuiz(step.question.options[n - 1]);
          return;
        }
      }
      if (e.key === " " || e.key === "Enter") {
        if (step.step_type === "flash") {
          e.preventDefault();
          setFlipped((f) => !f);
        } else if (!hasQuestion && step.step_type !== "outro") {
          e.preventDefault();
          next();
        }
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [step, picked, answerQuiz, next]);

  if (err) return <ErrorBox msg={err} />;
  if (!lesson) return <Loader />;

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
      notifyAch(res.new_achievements);
      celebrateScreen(70);
      setReward(res);
    } catch (e) {
      setErr(errorMessage(e));
    }
  }

  if (reward) return <LessonReward lesson={lesson} result={reward} mistakes={mistakes} />;

  const progress = total > 1 ? i / (total - 1) : 1;

  return (
    <section className="lesson-player">
      <div className="player-bar">
        <Link className="player-close" to="/course" aria-label="Закрыть урок">✕</Link>
        <div className="progress-bar flex1 tall" role="progressbar"
          aria-valuenow={i + 1} aria-valuemin={1} aria-valuemax={total}>
          <span className="progress-fill" style={{ "--p": progress }}></span>
        </div>
        <span className="player-count num">{i + 1}/{total}</span>
      </div>

      <div className="player-stage card">
        {step.step_type === "intro" && (
          <div className="lesson-step">
            <div className="lesson-step-kanji" style={{ color: lesson.accent_color }}>
              {lesson.kanji}
            </div>
            <div style={{ display: "flex", justifyContent: "center", gap: 8, marginBottom: 12 }}>
              <LevelChip level={lesson.jlpt_level} />
              {lesson.unit && <span className="queue-chip">{lesson.unit}</span>}
            </div>
            <h2>{lesson.title}</h2>
            <p className="lesson-step-text">{step.text}</p>
            <button className="btn btn-primary btn-lg" onClick={next}>
              Начать <span className="arrow">→</span>
            </button>
          </div>
        )}

        {step.step_type === "flash" && (
          <div className="lesson-step">
            <div className="card-3d"
              role="button" tabIndex={0}
              aria-label={flipped ? "Показать знак" : "Показать чтение"}
              onClick={() => setFlipped((f) => !f)}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") { e.preventDefault(); setFlipped((f) => !f); }
              }}>
              <div className={"card-inner" + (flipped ? " flipped" : "")}>
                <div className="card-front">
                  <span className="flash-glyph">{step.glyph}</span>
                  <span className="flash-tap">нажми, чтобы проверить себя</span>
                </div>
                <div className="card-back">
                  <span className="flash-romaji">{step.romaji}</span>
                  <span className="flash-hint-in">{step.hint}</span>
                </div>
              </div>
              <SpeakButton text={step.glyph} />
            </div>
            <button className="btn btn-primary" onClick={next}>
              Дальше <span className="arrow">→</span>
            </button>
          </div>
        )}

        {step.step_type === "grammar" && (
          <div className="lesson-step">
            <div className="grammar-step">
              <div className="grammar-pattern">{step.glyph}</div>
              <div className="grammar-title">{step.hint}</div>
              <p className="grammar-text">{step.text}</p>
              {(step.examples || []).map((ex, n) => (
                <div className="example" key={n}>
                  <div className="example-jp">
                    <span>{ex.jp}</span>
                    <SpeakButton text={ex.jp} />
                  </div>
                  {ex.romaji && <div className="example-romaji">{ex.romaji}</div>}
                  <div className="example-ru">{ex.ru}</div>
                </div>
              ))}
            </div>
            <button className="btn btn-primary" style={{ marginTop: 22 }} onClick={next}>
              Понятно <span className="arrow">→</span>
            </button>
          </div>
        )}

        {step.step_type === "reading" && step.question && (
          <div className="lesson-step">
            <div className="grammar-title">Чтение</div>
            <div className="passage">
              {step.question.passage}
              <div style={{ marginTop: 10, textAlign: "right" }}>
                <SpeakButton text={step.question.passage} rate={0.8} />
              </div>
            </div>
            <h2 className="quiz-prompt">{step.question.prompt}</h2>
            <QuizOptions question={step.question} picked={picked}
              onAnswer={answerQuiz} innerRef={optionsRef} single />
          </div>
        )}

        {step.step_type === "listening" && step.question && (
          <div className="lesson-step">
            <div className="grammar-title">Аудирование</div>
            <div style={{ margin: "18px 0 22px" }}>
              <SpeakButton text={step.question.audio_text} rate={0.8}
                className="play-btn" title="Прослушать" />
              <p style={{ fontSize: 13, color: "var(--text-dim)", marginTop: 10 }}>
                Нажмите, чтобы прослушать. Текст появится после ответа.
              </p>
            </div>
            <h2 className="quiz-prompt">{step.question.prompt}</h2>
            <QuizOptions question={step.question} picked={picked}
              onAnswer={answerQuiz} innerRef={optionsRef} single />
            {picked && (
              <div className="transcript">{step.question.audio_text}</div>
            )}
          </div>
        )}

        {step.step_type === "quiz" && step.question && (
          <div className="lesson-step">
            {step.question.glyph && (
              <div className="quiz-glyph small">
                {step.question.glyph}
                <SpeakButton text={step.question.glyph} />
              </div>
            )}
            <h2 className="quiz-prompt">{step.question.prompt}</h2>
            <QuizOptions question={step.question} picked={picked}
              onAnswer={answerQuiz} innerRef={optionsRef} />
            <div className="kbd-hint">
              <span><span className="kbd">1</span>–<span className="kbd">4</span> ответить</span>
            </div>
          </div>
        )}

        {step.step_type === "outro" && (
          <div className="lesson-step">
            <div className="hanko-complete">完<br />了</div>
            <h2>Урок пройден!</h2>
            <p className="lesson-step-text">{step.text}</p>
            <p className="outro-reward">
              +{lesson.xp_reward} XP{mistakes === 0 ? " · 🎯 без ошибок!" : ""}
            </p>
            <div className="result-cta" style={{ justifyContent: "center" }}>
              <button className="btn btn-primary btn-lg" onClick={finish}>
                Забрать награду <span className="arrow">→</span>
              </button>
              <Link className="btn btn-ghost" to="/course">К программе</Link>
            </div>
          </div>
        )}
      </div>
    </section>
  );
}

function QuizOptions({ question, picked, onAnswer, innerRef, single = false }) {
  return (
    <div className={`options${single ? " single" : ""}`} ref={innerRef} role="group">
      {question.options.map((o, n) => {
        let cls = "option";
        if (picked) {
          if (o.is_correct) cls += " correct";
          else if (picked.id === o.id) cls += " wrong";
          else cls += " dim";
        }
        return (
          <button key={o.id} className={cls} disabled={!!picked} onClick={() => onAnswer(o)}>
            <span className="option-key" aria-hidden="true">{n + 1}</span>
            {o.text}
          </button>
        );
      })}
    </div>
  );
}

/* Экран награды после завершения урока: XP, серия, при росте — уровень. */
function LessonReward({ lesson, result, mistakes }) {
  const [xp, setXp] = useState(0);
  useEffect(() => countUp(0, result.xp_awarded, 1100, setXp), [result.xp_awarded]);

  return (
    <section className="quiz-wrap">
      <div className="card levelup-card">
        <div className="levelup-jp">レベルアップ！</div>
        <div className="levelup-num num">+{xp}</div>
        <div className="levelup-label">опыта получено</div>

        <div className="levelup-stats">
          <div>
            <strong className="num">{result.profile.lessons_completed}</strong>
            <span>уроков</span>
          </div>
          <div>
            <strong className="num">{result.profile.streak}</strong>
            <span>дней подряд</span>
          </div>
          <div>
            <strong className="num">{mistakes}</strong>
            <span>ошибок</span>
          </div>
        </div>

        <p style={{ color: "var(--text-muted)", marginBottom: 22 }}>
          «{lesson.title}» пройден.{" "}
          {mistakes === 0 ? "И ни одной ошибки — отличная работа." : "Ошибки вернутся в повторении."}
        </p>

        <div className="result-cta" style={{ justifyContent: "center" }}>
          <Link className="btn btn-primary btn-lg" to="/course">
            Следующий урок <span className="arrow">→</span>
          </Link>
          <Link className="btn btn-ghost" to="/srs">Повторить карточки</Link>
        </div>
      </div>
    </section>
  );
}

function plural(n, one, few, many) {
  const mod10 = n % 10;
  const mod100 = n % 100;
  if (mod10 === 1 && mod100 !== 11) return one;
  if (mod10 >= 2 && mod10 <= 4 && (mod100 < 10 || mod100 >= 20)) return few;
  return many;
}
