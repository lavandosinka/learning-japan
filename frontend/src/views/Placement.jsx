/*
  Адаптивный вводный тест и экран результата.

  Ветвление по сложности идёт здесь: два верных ответа подряд поднимают
  уровень, две ошибки — опускают. Пул вопросов приходит без правильных
  вариантов, исход каждого ответа сообщает сервер (/tests/placement/answer/),
  а итоговый уровень пересчитывается там же по всей трассе — подделать
  результат, отвечая наугад, нельзя.
*/
import { useEffect, useRef, useState, useCallback } from "react";
import { useNavigate, Link } from "react-router-dom";
import { api, errorMessage } from "../api";
import { useAuth } from "../auth";
import { Loader, ErrorBox, LevelChip, SpeakButton, useToast } from "../ui";
import { useAchievements } from "../achievements";
import { celebrateCorrect, wrongAnswer, celebrateScreen, countUp } from "../fx";

const LS_RESULT = "kotonoha.lastResult";
const PENDING = "kotonoha.pendingAnswers";
const LEVELS = ["KANA", "N5", "N4", "N3", "N2", "N1"];
const SECTIONS = ["vocab", "grammar", "reading", "listening"];

/* Секции чередуются: берём ту, которую спрашивали реже прочих. */
function nextSection(asked) {
  const counts = SECTIONS.map((s) => ({ s, n: asked[s] || 0 }));
  const min = Math.min(...counts.map((c) => c.n));
  const candidates = counts.filter((c) => c.n === min);
  return candidates[Math.floor(Math.random() * candidates.length)].s;
}

export function Placement() {
  const [pool, setPool] = useState(null);
  const [err, setErr] = useState("");
  const [current, setCurrent] = useState(null);
  const [picked, setPicked] = useState(null);
  const [verdict, setVerdict] = useState(null);   // ответ сервера по текущему вопросу
  const [busy, setBusy] = useState(false);
  const [askedCount, setAskedCount] = useState(0);
  const optionsRef = useRef(null);

  // Состояние адаптивной лестницы. В ref — меняется вместе с выбором
  // следующего вопроса, вне цикла отрисовки.
  const state = useRef({
    levelIndex: 1,        // старт (N4) приходит с сервера
    asked: 0,
    correctStreak: 0,
    wrongStreak: 0,
    levelChanges: 0,      // сколько раз лестница дёрнулась за последние ответы
    stableFor: 0,         // сколько ответов подряд уровень не менялся
    used: new Set(),
    bySection: {},
    answers: [],
  });

  const { user, reload } = useAuth();
  const nav = useNavigate();
  const toast = useToast();
  const notifyAch = useAchievements();

  useEffect(() => {
    api.placementPool()
      .then((data) => {
        const startIdx = Math.max(0, LEVELS.indexOf(data.start_level));
        state.current.levelIndex = startIdx;
        setPool(data);
      })
      .catch((e) => setErr(errorMessage(e)));
  }, []);

  /* Ближайший вопрос нужного уровня; при нехватке — соседние уровни. */
  const pickQuestion = useCallback((data) => {
    const st = state.current;
    const order = [st.levelIndex];
    for (let d = 1; d < LEVELS.length; d++) {
      if (st.levelIndex - d >= 0) order.push(st.levelIndex - d);
      if (st.levelIndex + d < LEVELS.length) order.push(st.levelIndex + d);
    }
    const wanted = nextSection(st.bySection);

    for (const idx of order) {
      const bucket = data.questions[LEVELS[idx]];
      if (!bucket) continue;
      // Сначала пробуем нужную секцию, затем любую свободную на этом уровне.
      for (const section of [wanted, ...SECTIONS.filter((s) => s !== wanted)]) {
        const items = (bucket[section] || []).filter((q) => !st.used.has(q.id));
        if (items.length) {
          const q = items[Math.floor(Math.random() * items.length)];
          return { ...q, section, level: LEVELS[idx] };
        }
      }
    }
    return null;
  }, []);

  useEffect(() => {
    if (pool && !current) setCurrent(pickQuestion(pool));
  }, [pool, current, pickQuestion]);

  const submitTrace = useCallback(async (answers) => {
    setBusy(true);
    try {
      const res = await api.placementSubmit(answers);
      sessionStorage.setItem(LS_RESULT, JSON.stringify(res));
      sessionStorage.removeItem(PENDING);
      await reload();
      notifyAch(res.new_achievements);
      nav("/result");
    } catch (e) {
      setErr(errorMessage(e));
      setBusy(false);
    }
  }, [nav, reload, notifyAch]);

  const finish = useCallback(() => {
    const answers = state.current.answers;
    if (!user) {
      // Трассу сохраняем: после входа тест не придётся проходить заново.
      sessionStorage.setItem(PENDING, JSON.stringify(answers));
      toast("Войдите, чтобы сохранить результат теста");
      nav("/auth", { state: { from: "/test" } });
      return;
    }
    submitTrace(answers);
  }, [user, nav, toast, submitTrace]);

  // Если студент вернулся после входа — досылаем сохранённую трассу.
  useEffect(() => {
    if (!user) return;
    const saved = sessionStorage.getItem(PENDING);
    if (!saved) return;
    try {
      const answers = JSON.parse(saved);
      if (Array.isArray(answers) && answers.length) submitTrace(answers);
    } catch {
      sessionStorage.removeItem(PENDING);
    }
  }, [user, submitTrace]);

  /* Лестница сложности из ТЗ: 2 верных подряд — вверх, 2 ошибки — вниз. */
  const stepLevel = (correct) => {
    const st = state.current;
    const before = st.levelIndex;
    if (correct) {
      st.correctStreak += 1;
      st.wrongStreak = 0;
      if (st.correctStreak >= 2 && st.levelIndex < LEVELS.length - 1) {
        st.levelIndex += 1;
        st.correctStreak = 0;
      }
    } else {
      st.wrongStreak += 1;
      st.correctStreak = 0;
      if (st.wrongStreak >= 2 && st.levelIndex > 0) {
        st.levelIndex -= 1;
        st.wrongStreak = 0;
      }
    }
    st.stableFor = st.levelIndex === before ? st.stableFor + 1 : 0;
  };

  /* Порог уверенности: минимум вопросов задан и уровень не менялся 4 ответа. */
  const confident = () => {
    const st = state.current;
    return st.asked >= pool.min_questions && st.stableFor >= 4;
  };

  const choose = useCallback(async (optionId) => {
    if (picked !== null || busy || !current) return;
    setPicked(optionId);

    const st = state.current;
    st.used.add(current.id);
    st.asked += 1;
    st.bySection[current.section] = (st.bySection[current.section] || 0) + 1;
    st.answers.push({ question_id: current.id, option_id: optionId });
    setAskedCount(st.asked);

    let isCorrect = false;
    try {
      const res = await api.placementAnswer(current.id, optionId);
      isCorrect = res.correct;
      setVerdict(res);
    } catch {
      // Сеть подвела — засчитываем нейтрально и не двигаем лестницу.
      setVerdict(null);
    }

    const node = optionsRef.current;
    if (isCorrect) celebrateCorrect(node, { particles: true });
    else wrongAnswer(node);
    stepLevel(isCorrect);

    setTimeout(() => {
      if (st.asked >= pool.max_questions || confident()) {
        finish();
        return;
      }
      const next = pickQuestion(pool);
      if (!next) {
        finish();
        return;
      }
      setPicked(null);
      setVerdict(null);
      setCurrent(next);
    }, 820);
  }, [picked, busy, current, pool, pickQuestion, finish]);

  /* Клавиатура: 1–4 отвечают. */
  useEffect(() => {
    const onKey = (e) => {
      if (!current || picked !== null) return;
      const n = Number(e.key);
      if (n >= 1 && n <= current.options.length) {
        e.preventDefault();
        choose(current.options[n - 1].id);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [current, picked, choose]);

  if (err) return <ErrorBox msg={err} />;
  if (busy) return <Loader />;
  if (!pool || !current) return <Loader />;

  const progress = Math.min(1, askedCount / pool.min_questions);
  const sectionLabel = pool.section_labels[current.section] || current.section;

  return (
    <section className="quiz-wrap">
      <div className="quiz-card card">
        <div className="quiz-top">
          <span className="hanko-sm">試</span>
          <div className="quiz-meta">
            <span>{sectionLabel}</span>
            <LevelChip level={current.level} />
            <span className="num">{askedCount + 1} / ~{pool.min_questions}</span>
          </div>
        </div>
        <div className="progress-bar" role="progressbar"
          aria-valuenow={askedCount} aria-valuemin={0} aria-valuemax={pool.min_questions}>
          <span className="progress-fill" style={{ "--p": progress }}></span>
        </div>

        {current.passage && (
          <div className="passage">{current.passage}</div>
        )}

        {current.audio_text && (
          <div style={{ textAlign: "center", margin: "24px 0 8px" }}>
            <SpeakButton text={current.audio_text} rate={0.85}
              title="Прослушать ещё раз" className="play-btn" />
            <p style={{ fontSize: 13, color: "var(--text-dim)", marginTop: 10 }}>
              Нажмите, чтобы прослушать запись
            </p>
          </div>
        )}

        {current.glyph && !current.audio_text && (
          <div className="quiz-glyph">
            {current.glyph}
            <SpeakButton text={current.glyph} />
          </div>
        )}

        <h2 className="quiz-prompt">{current.prompt}</h2>

        <div className="options" role="group" ref={optionsRef}>
          {current.options.map((o, i) => {
            let cls = "option";
            if (verdict) {
              if (o.id === verdict.correct_option_id) cls += " correct";
              else if (o.id === picked) cls += " wrong";
              else cls += " dim";
            } else if (picked !== null && picked !== o.id) {
              cls += " dim";
            }
            return (
              <button key={o.id} className={cls} disabled={picked !== null || busy}
                onClick={() => choose(o.id)}>
                <span className="option-key" aria-hidden="true">{i + 1}</span>
                {o.text}
              </button>
            );
          })}
        </div>

        <div className="kbd-hint">
          <span><span className="kbd">1</span>–<span className="kbd">4</span> выбрать ответ</span>
          <span>сложность подстраивается автоматически</span>
        </div>
      </div>
    </section>
  );
}

/* Результат */
function SkillBar({ label, value, asked, delay }) {
  return (
    <div className="sbar">
      <div className="sbar-head">
        <span>{label}{asked === 0 ? " · не проверялось" : ""}</span>
        <span>{asked === 0 ? "—" : `${value}%`}</span>
      </div>
      <div className="sbar-track">
        <span style={{ "--p": (value || 0) / 100, "--d": `${delay}ms` }}></span>
      </div>
    </div>
  );
}

export function PlacementResult() {
  const nav = useNavigate();
  const [res] = useState(() => {
    try { return JSON.parse(sessionStorage.getItem(LS_RESULT)); } catch { return null; }
  });
  const [xpShown, setXpShown] = useState(0);

  useEffect(() => { if (!res) nav("/test", { replace: true }); }, [res, nav]);
  useEffect(() => {
    if (!res) return;
    celebrateScreen(48);
    return countUp(0, res.xp_awarded, 1100, setXpShown);
  }, [res]);

  if (!res) return null;

  const sp = res.spirit;
  const sections = res.sections || {};
  const asked = res.sections_asked || {};
  const labels = res.section_labels || {};

  return (
    <section className="result-wrap">
      <div className="omamori" style={{ "--accent-c": sp?.color || "var(--accent)" }}>
        <div className="omamori-label">御守 · результат теста</div>
        {sp && <>
          <div className="omamori-emoji">{sp.emoji}</div>
          <div className="omamori-kanji">{sp.kanji}</div>
          <h1 className="omamori-name">{sp.name}</h1>
        </>}
        <div className="omamori-levels">
          <span>JLPT {res.jlpt_level}</span>
          <span>CEFR {res.cefr_level}</span>
        </div>
        {sp?.motto && <p className="omamori-motto">«{sp.motto}»</p>}
        <div className="omamori-score">
          <div><strong className="num">{res.score}/{res.total}</strong><span>верных</span></div>
          <div><strong className="num">{res.accuracy}%</strong><span>точность</span></div>
          <div><strong className="num">+{xpShown}</strong><span>XP</span></div>
        </div>
        <div className="hanko-stamp" aria-hidden="true">合<br />格</div>
      </div>

      <div className="result-side">
        <h2>Что дальше?</h2>
        <p className="advice">{res.advice}</p>

        <div className="skill-bars">
          {["vocab", "grammar", "reading", "listening"].map((s, i) => (
            <SkillBar key={s} label={labels[s] || s} value={sections[s]}
              asked={asked[s] ?? 1} delay={i * 90} />
          ))}
        </div>

        {res.per_level && Object.keys(res.per_level).length > 0 && (
          <div className="card" style={{ padding: 18, marginBottom: 22 }}>
            <h3 style={{ fontSize: 15, marginBottom: 10 }}>Точность по ступеням</h3>
            <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
              {Object.entries(res.per_level).map(([lvl, d]) => (
                <span key={lvl} className="queue-chip">
                  <LevelChip level={lvl} />
                  <b>{d.accuracy}%</b>
                  <span style={{ color: "var(--text-dim)" }}>({d.correct}/{d.asked})</span>
                </span>
              ))}
            </div>
          </div>
        )}

        <div className="result-cta">
          <Link className="btn btn-primary btn-lg"
            to={res.start_lesson ? `/lesson/${res.start_lesson}` : "/course"}>
            Начать персональный план <span className="arrow">→</span>
          </Link>
          <Link className="btn btn-ghost" to="/course">Вся программа</Link>
        </div>
      </div>
    </section>
  );
}
