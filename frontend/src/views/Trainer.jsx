/* Тренажёр: случайные задания, проверка ответа на сервере (renderTrainer). */
import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, errorMessage } from "../api";
import { useAuth } from "../auth";
import { useToast } from "../ui";
import { useAchievements } from "../achievements";
import { Loader, ErrorBox } from "./Test";

function StatChip({ icon, val, label, hot }) {
  return (
    <div className={"stat-chip" + (hot ? " hot" : "")}>
      <span className="stat-icon">{icon}</span>
      <strong>{val}</strong>
      <span className="stat-label">{label}</span>
    </div>
  );
}

export default function Trainer() {
  const pool = useRef([]);
  const [cur, setCur] = useState(null);
  const [err, setErr] = useState("");
  const [picked, setPicked] = useState(null);     // выбранный option id
  const [verdict, setVerdict] = useState(null);   // ответ сервера
  const [stats, setStats] = useState({ streak: 0, best: 0, total: 0, hits: 0 });
  const { user, reload } = useAuth();
  const nav = useNavigate();
  const toast = useToast();
  const notifyAch = useAchievements();

  async function refill() {
    const data = await api.trainerRandom(20);
    pool.current = data.questions;
  }
  async function nextQuestion() {
    setPicked(null); setVerdict(null);
    if (!pool.current.length) {
      try { await refill(); } catch (e) { setErr(errorMessage(e)); return; }
    }
    setCur(pool.current.shift());
  }

  useEffect(() => { nextQuestion(); /* eslint-disable-next-line */ }, []);

  if (err) return <ErrorBox msg={err} />;
  if (!cur) return <Loader />;

  const acc = stats.total ? Math.round((stats.hits / stats.total) * 100) : 100;

  async function answer(optId) {
    if (picked !== null) return;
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
      setStats((s) => {
        const total = s.total + 1;
        const hits = s.hits + (res.correct ? 1 : 0);
        const streak = res.correct ? s.streak + 1 : 0;
        const best = Math.max(s.best, streak);
        if (res.correct && streak % 5 === 0) toast(`🔥 Серия ${streak}! Так держать.`);
        return { total, hits, streak, best };
      });
      reload(); // обновим XP в шапке
      setTimeout(nextQuestion, 980);
    } catch (e) {
      setErr(errorMessage(e));
    }
  }

  return (
    <section className="section trainer">
      <div className="section-head">
        <span className="section-tate" aria-hidden="true">稽古</span>
        <div className="section-head-body">
          <h2>Тренажёр</h2>
          <p className="section-desc">Случайные задания со всех тем. Держи серию правильных ответов.</p>
        </div>
      </div>

      <div className="trainer-stats">
        <StatChip icon="🔥" val={stats.streak} label="Серия" hot={stats.streak > 0} />
        <StatChip icon="🏆" val={stats.best} label="Рекорд" />
        <StatChip icon="🎯" val={acc + "%"} label="Точность" />
        <StatChip icon="∑" val={stats.total} label="Ответов" />
      </div>

      <div className="trainer-card paper">
        <span className="trainer-tag">{cur.category}</span>
        <h2 className="trainer-q">{cur.prompt}</h2>
        <div className="options trainer-options">
          {cur.options.map((o) => {
            let cls = "option";
            if (verdict) {
              if (o.id === verdict.correct_option_id) cls += " correct";
              else if (o.id === picked) cls += " wrong";
            }
            return (
              <button key={o.id} className={cls} disabled={picked !== null}
                onClick={() => answer(o.id)}>{o.text}</button>
            );
          })}
        </div>
        <p className={"trainer-feedback" + (verdict ? (verdict.correct ? " ok" : " no") : "")}>
          {verdict ? (verdict.correct ? "正解！ Верно +5 XP" : "残念… Правильный ответ выделен.") : ""}
        </p>
      </div>
      <p className="trainer-hint">Совет: отвечай быстро, но точно — точность важнее скорости.</p>
    </section>
  );
}
