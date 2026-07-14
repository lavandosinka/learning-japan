/* Вводный тест и экран результата (renderTest / renderResult), на данных backend. */
import { useEffect, useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { api, errorMessage } from "../api";
import { useAuth } from "../auth";
import { speak, useToast } from "../ui";
import { useAchievements } from "../achievements";

const LS_RESULT = "kotonoha.lastResult";

export function Test() {
  const [test, setTest] = useState(null);
  const [i, setI] = useState(0);
  const [answers, setAnswers] = useState([]);
  const [picked, setPicked] = useState(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const { user, reload } = useAuth();
  const nav = useNavigate();
  const toast = useToast();
  const notifyAch = useAchievements();

  useEffect(() => {
    api.placement().then(setTest).catch((e) => setErr(errorMessage(e)));
  }, []);

  if (err) return <ErrorBox msg={err} />;
  if (!test) return <Loader />;

  const total = test.questions.length;
  const q = test.questions[i];
  const progress = (i / total) * 100;

  async function choose(optionId) {
    if (picked !== null) return;
    setPicked(optionId);
    const next = [...answers, { question_id: q.id, option_id: optionId }];
    setTimeout(async () => {
      if (i + 1 < total) {
        setAnswers(next);
        setI(i + 1);
        setPicked(null);
      } else {
        // Тест завершён: для сохранения результата нужна авторизация.
        if (!user) {
          nav("/auth", { state: { from: "/test" } });
          toast("Войдите, чтобы сохранить результат теста");
          return;
        }
        setBusy(true);
        try {
          const res = await api.placementSubmit(next);
          sessionStorage.setItem(LS_RESULT, JSON.stringify(res));
          await reload(); // обновить бейдж уровня/XP в шапке
          notifyAch(res.new_achievements);
          nav("/result");
        } catch (e) {
          setErr(errorMessage(e));
        }
      }
    }, 300);
  }

  return (
    <section className="quiz-wrap">
      <div className="quiz-card paper">
        <div className="quiz-top">
          <span className="hanko-sm">試</span>
          <div className="quiz-meta">
            <span>{test.title}</span>
            <span>{i + 1} / {total}</span>
          </div>
        </div>
        <div className="progress" role="progressbar" aria-valuenow={i} aria-valuemin={0} aria-valuemax={total}>
          <span style={{ "--p": progress / 100 }}></span>
        </div>

        {q.glyph && (
          <div className="quiz-glyph" onClick={() => speak(q.glyph)}>
            {q.glyph}
            <button className="speak-btn" title="Озвучить" aria-label="Озвучить">🔊</button>
          </div>
        )}
        <h2 className="quiz-prompt">{q.prompt}</h2>

        <div className="options" role="group">
          {q.options.map((o) => (
            <button key={o.id} className="option" disabled={picked !== null || busy}
              style={picked === o.id ? { borderColor: "var(--ai)", boxShadow: "var(--shadow-sm)" } : undefined}
              onClick={() => choose(o.id)}>{o.text}</button>
          ))}
        </div>
      </div>
    </section>
  );
}

function skillBar(label, val) {
  return (
    <div className="sbar" key={label}>
      <div className="sbar-head"><span>{label}</span><span>{val}</span></div>
      <div className="sbar-track"><span style={{ "--p": (val || 0) / 100 }}></span></div>
    </div>
  );
}

export function Result() {
  const nav = useNavigate();
  const [res] = useState(() => {
    try { return JSON.parse(sessionStorage.getItem(LS_RESULT)); } catch { return null; }
  });

  useEffect(() => { if (!res) nav("/test", { replace: true }); }, [res, nav]);
  if (!res || !res.spirit) return null;

  const sp = res.spirit;
  const s = res.skills || {};
  const levelTail = (sp.level_label || "").split(" ").pop();

  return (
    <section className="result-wrap">
      <div className="omamori" style={{ "--accent": sp.color }}>
        <div className="omamori-top">
          <span className="omamori-label">御守 · твой дух-проводник</span>
        </div>
        <div className="omamori-emoji">{sp.emoji}</div>
        <div className="omamori-kanji">{sp.kanji}</div>
        <h1 className="omamori-name">{sp.name}</h1>
        <p className="omamori-romaji">{sp.romaji} · {sp.level_label}</p>
        <p className="omamori-motto">«{sp.motto}»</p>
        <div className="omamori-score">
          <div><strong>{res.score}/{res.total}</strong><span>верных</span></div>
          <div><strong>+{res.xp_awarded}</strong><span>XP</span></div>
          <div><strong>{levelTail}</strong><span>уровень</span></div>
        </div>
        <div className="hanko-stamp" aria-hidden="true">合<br />格</div>
      </div>

      <div className="result-side">
        <h2>Что дальше?</h2>
        <p className="advice">{sp.advice}</p>
        <div className="skill-bars">
          {skillBar("Чтение", s.reading)}
          {skillBar("Письмо", s.writing)}
          {skillBar("Аудирование", s.listening)}
          {skillBar("Грамматика", s.grammar)}
          {skillBar("Словарь", s.vocab)}
        </div>
        <div className="result-cta">
          <Link className="btn btn-primary" to="/lessons">Начать уроки →</Link>
          <Link className="btn btn-ghost" to="/profile">В кабинет</Link>
        </div>
      </div>
    </section>
  );
}

/* Скелетон контента вместо спиннера. */
export function Loader() {
  return (
    <section className="section" aria-busy="true" aria-live="polite">
      <span className="sr-only">Загружаем содержимое…</span>
      <div className="skel-stack" style={{ maxWidth: 620, margin: "0 auto" }}>
        <div className="skeleton" style={{ height: 46, width: "55%" }} />
        <div className="skeleton" style={{ height: 14, width: "80%" }} />
        <div className="skeleton" style={{ height: 200, borderRadius: 18 }} />
        <div className="skel-stack" style={{ gridTemplateColumns: "1fr 1fr", display: "grid", gap: 12 }}>
          <div className="skeleton" style={{ height: 56 }} />
          <div className="skeleton" style={{ height: 56 }} />
          <div className="skeleton" style={{ height: 56 }} />
          <div className="skeleton" style={{ height: 56 }} />
        </div>
      </div>
    </section>
  );
}
export function ErrorBox({ msg }) {
  return (
    <section className="quiz-wrap">
      <div className="quiz-card paper" style={{ textAlign: "center" }}>
        <h2 className="quiz-prompt">Не удалось загрузить</h2>
        <p style={{ color: "var(--sumi-soft)" }}>{msg}</p>
        <p style={{ marginTop: 12, fontSize: 13 }}>Проверьте, что backend запущен на <code>127.0.0.1:8000</code>.</p>
      </div>
    </section>
  );
}
