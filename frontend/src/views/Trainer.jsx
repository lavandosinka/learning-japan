/* Тренажёр: случайные задания, проверка ответа на сервере, серия верных. */
import { useEffect, useRef, useState, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { api, errorMessage } from "../api";
import { useAuth } from "../auth";
import { Loader, ErrorBox, LevelChip, SpeakButton, LevelPicker, useToast } from "../ui";
import { useAchievements } from "../achievements";
import { celebrateCorrect, wrongAnswer } from "../fx";

function StatChip({ icon, val, label, hot }) {
  return (
    <div className={"stat-chip" + (hot ? " hot" : "")}>
      <span className="stat-icon" aria-hidden="true">{icon}</span>
      <strong className="num">{val}</strong>
      <span className="stat-label">{label}</span>
    </div>
  );
}

export default function Trainer() {
  const pool = useRef([]);
  const optionsRef = useRef(null);
  const [cur, setCur] = useState(null);
  const [err, setErr] = useState("");
  const [picked, setPicked] = useState(null);
  const [verdict, setVerdict] = useState(null);
  const [level, setLevel] = useState("");
  const [stats, setStats] = useState({ streak: 0, best: 0, total: 0, hits: 0 });

  const { user, reload } = useAuth();
  const nav = useNavigate();
  const toast = useToast();
  const notifyAch = useAchievements();

  const nextQuestion = useCallback(async (lvl) => {
    setPicked(null);
    setVerdict(null);
    if (!pool.current.length) {
      try {
        const data = await api.trainerRandom(20, lvl);
        pool.current = data.questions;
      } catch (e) {
        setErr(errorMessage(e));
        return;
      }
    }
    setCur(pool.current.shift() || null);
  }, []);

  // Смена уровня сбрасывает набранный пул: он был для другого уровня.
  useEffect(() => {
    pool.current = [];
    setCur(null);
    nextQuestion(level);
  }, [level, nextQuestion]);

  const answer = useCallback(async (optId) => {
    if (picked !== null || !cur) return;
    if (!user) {
      nav("/auth", { state: { from: "/trainer" } });
      toast("Войдите, чтобы тренироваться и копить XP");
      return;
    }
    setPicked(optId);
    try {
      const res = await api.trainerAnswer(cur.id, optId);
      setVerdict(res);
      notifyAch(res.new_achievements);
      if (res.correct) celebrateCorrect(optionsRef.current);
      else wrongAnswer(optionsRef.current);

      setStats((s) => {
        const total = s.total + 1;
        const hits = s.hits + (res.correct ? 1 : 0);
        const streak = res.correct ? s.streak + 1 : 0;
        const best = Math.max(s.best, streak);
        if (res.correct && streak > 0 && streak % 5 === 0) {
          toast(`🔥 Серия ${streak}! Так держать.`);
        }
        return { total, hits, streak, best };
      });
      reload();
      setTimeout(() => nextQuestion(level), 1000);
    } catch (e) {
      setErr(errorMessage(e));
    }
  }, [picked, cur, user, nav, toast, notifyAch, reload, nextQuestion, level]);

  /* Клавиатура: 1–4 отвечают. */
  useEffect(() => {
    const onKey = (e) => {
      if (!cur || picked !== null) return;
      const n = Number(e.key);
      if (n >= 1 && n <= cur.options.length) {
        e.preventDefault();
        answer(cur.options[n - 1].id);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [cur, picked, answer]);

  if (err) return <ErrorBox msg={err} />;

  const acc = stats.total ? Math.round((stats.hits / stats.total) * 100) : 100;

  return (
    <section className="section trainer">
      <div className="section-head">
        <span className="section-tate" aria-hidden="true">稽古</span>
        <div className="section-head-body">
          <h2>Тренажёр</h2>
          <p className="section-desc">
            Случайные задания со всех тем. В отличие от повторения, здесь нет
            интервалов — только скорость и точность.
          </p>
          <div className="section-head-actions">
            <LevelPicker value={level} onChange={setLevel} allLabel="Все уровни" />
          </div>
        </div>
      </div>

      <div className="trainer-stats">
        <StatChip icon="🔥" val={stats.streak} label="Серия" hot={stats.streak > 0} />
        <StatChip icon="🏆" val={stats.best} label="Рекорд" />
        <StatChip icon="🎯" val={acc + "%"} label="Точность" />
        <StatChip icon="∑" val={stats.total} label="Ответов" />
      </div>

      {!cur ? <Loader /> : (
        <>
          <div className="card trainer-card">
            <div style={{ display: "flex", justifyContent: "center", gap: 8, marginBottom: 4 }}>
              <span className="trainer-tag">{cur.category}</span>
              <LevelChip level={cur.jlpt_level} />
            </div>
            {cur.glyph && (
              <div className="quiz-glyph small">
                {cur.glyph}
                <SpeakButton text={cur.glyph} />
              </div>
            )}
            <h2 className="trainer-q">{cur.prompt}</h2>
            <div className="options" ref={optionsRef} role="group">
              {cur.options.map((o, n) => {
                let cls = "option";
                if (verdict) {
                  if (o.id === verdict.correct_option_id) cls += " correct";
                  else if (o.id === picked) cls += " wrong";
                  else cls += " dim";
                }
                return (
                  <button key={o.id} className={cls} disabled={picked !== null}
                    onClick={() => answer(o.id)}>
                    <span className="option-key" aria-hidden="true">{n + 1}</span>
                    {o.text}
                  </button>
                );
              })}
            </div>
            <p className={"trainer-feedback" + (verdict ? (verdict.correct ? " ok" : " no") : "")}>
              {verdict
                ? (verdict.correct
                    ? `正解！ Верно +${verdict.xp_awarded} XP`
                    : "残念… Правильный ответ выделен.")
                : ""}
            </p>
          </div>
          <div className="kbd-hint">
            <span><span className="kbd">1</span>–<span className="kbd">4</span> ответить</span>
            <span>точность важнее скорости</span>
          </div>
        </>
      )}
    </section>
  );
}
