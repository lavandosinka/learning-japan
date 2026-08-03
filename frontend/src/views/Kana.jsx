/*
  Модуль азбук: таблица всех знаков, разбор знака и режим узнавания.

  Прогресс по каждому знаку берётся из колоды SRS «кана»: знак считается
  освоенным, когда интервал повторения перевалил за три недели.
*/
import { useEffect, useMemo, useState, useCallback } from "react";
import { Link } from "react-router-dom";
import { api, errorMessage } from "../api";
import { useAuth } from "../auth";
import { Loader, ErrorBox, SpeakButton, Empty } from "../ui";
import { celebrateCorrect, wrongAnswer } from "../fx";

const SCRIPTS = [
  { code: "hiragana", label: "Хирагана", jp: "ひらがな" },
  { code: "katakana", label: "Катакана", jp: "カタカナ" },
];
const GROUPS = [
  { code: "base", label: "Основные · 46" },
  { code: "dakuten", label: "Озвончение ゛゜" },
  { code: "combo", label: "Сочетания ゃゅょ" },
];

export default function Kana() {
  const [chars, setChars] = useState(null);
  const [err, setErr] = useState("");
  const [script, setScript] = useState("hiragana");
  const [detail, setDetail] = useState(null);
  const [mode, setMode] = useState("table");   // table | quiz
  const [progress, setProgress] = useState({});
  const { user } = useAuth();

  useEffect(() => {
    api.kana().then((d) => setChars(d.characters)).catch((e) => setErr(errorMessage(e)));
  }, []);

  // Прогресс подтягиваем только для вошедшего: гостю отмечать нечего.
  useEffect(() => {
    if (!user) return;
    api.srsQueue("kana", "", 60)
      .then(() => api.profile())
      .then((p) => setProgress(p.srs?.kana || {}))
      .catch(() => { /* прогресс не критичен для просмотра таблицы */ });
  }, [user]);

  const visible = useMemo(
    () => (chars || []).filter((c) => c.script === script),
    [chars, script]
  );

  if (err) return <ErrorBox msg={err} />;
  if (!chars) return <Loader variant="grid" />;

  return (
    <section className="section">
      <div className="section-head">
        <span className="section-tate" aria-hidden="true">仮名</span>
        <div className="section-head-body">
          <h2>Азбуки</h2>
          <p className="section-desc">
            {chars.length} знаков: обе азбуки целиком — основные, озвончённые и
            сочетания. Нажмите на знак, чтобы услышать его и увидеть мнемонику.
          </p>
          <div className="section-head-actions">
            <div className="seg" role="group" aria-label="Азбука">
              {SCRIPTS.map((s) => (
                <button key={s.code}
                  className={`seg-btn${script === s.code ? " active" : ""}`}
                  onClick={() => setScript(s.code)}>
                  {s.label} <span className="jp" style={{ opacity: 0.6 }}>{s.jp}</span>
                </button>
              ))}
            </div>
            <div className="seg" role="group" aria-label="Режим">
              <button className={`seg-btn${mode === "table" ? " active" : ""}`}
                onClick={() => setMode("table")}>Таблица</button>
              <button className={`seg-btn${mode === "quiz" ? " active" : ""}`}
                onClick={() => setMode("quiz")}>Узнавание</button>
            </div>
          </div>
          {user && progress.catalog > 0 && (
            <p className="section-desc" style={{ marginTop: 10 }}>
              Освоено {progress.mastered} из {progress.catalog} знаков ·{" "}
              <Link className="link" to="/srs?deck=kana">повторить карточки →</Link>
            </p>
          )}
        </div>
      </div>

      {mode === "quiz"
        ? <KanaQuiz chars={visible} />
        : GROUPS.map((g) => {
            const group = visible.filter((c) => c.group === g.code);
            if (!group.length) return null;
            return (
              <div key={g.code} style={{ marginBottom: 30 }}>
                <div className="unit-title">{g.label}</div>
                <div className="kana-grid">
                  {group.map((c) => (
                    <button key={c.id} className="kana-cell" onClick={() => setDetail(c)}
                      aria-label={`${c.char} — ${c.romaji}${c.cyrillic ? `, ${c.cyrillic}` : ""}`}>
                      <span className="kana-cell-char" aria-hidden="true">{c.char}</span>
                      <span className="kana-cell-romaji" aria-hidden="true">{c.romaji}</span>
                    </button>
                  ))}
                </div>
              </div>
            );
          })}

      {detail && <KanaDetail char={detail} onClose={() => setDetail(null)} />}
    </section>
  );
}

function KanaDetail({ char, onClose }) {
  useEffect(() => {
    const onKey = (e) => { if (e.key === "Escape") onClose(); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  return (
    <div className="kana-detail" onClick={onClose} role="dialog" aria-modal="true"
      aria-label={`Знак ${char.char}`}>
      <div className="kana-detail-card" onClick={(e) => e.stopPropagation()}>
        <button className="modal-close" onClick={onClose} aria-label="Закрыть">✕</button>
        <div className="kana-detail-char">{char.char}</div>
        <div className="kana-detail-romaji">{char.romaji}</div>
        <div className="kana-detail-cyr">{char.cyrillic}</div>
        {char.mnemonic && <p className="kana-detail-mnemonic">{char.mnemonic}</p>}
        <div className="kana-detail-meta">
          {char.stroke_count > 0 && <span>{char.stroke_count} черт</span>}
          <span>ряд {char.row || "—"}</span>
          <span>{char.script === "hiragana" ? "хирагана" : "катакана"}</span>
        </div>
        <SpeakButton text={char.char} className="play-btn" title="Произнести" />
      </div>
    </div>
  );
}

/* Узнавание: показываем ромадзи — выбрать знак (или наоборот). */
function KanaQuiz({ chars }) {
  const [question, setQuestion] = useState(null);
  const [picked, setPicked] = useState(null);
  const [stats, setStats] = useState({ hits: 0, total: 0, streak: 0 });
  const [node, setNode] = useState(null);

  const build = useCallback(() => {
    if (chars.length < 4) return null;
    const pool = [...chars];
    const target = pool[Math.floor(Math.random() * pool.length)];
    const distractors = [];
    const used = new Set([target.id]);
    while (distractors.length < 3 && used.size < pool.length) {
      const c = pool[Math.floor(Math.random() * pool.length)];
      if (!used.has(c.id) && c.romaji !== target.romaji) {
        used.add(c.id);
        distractors.push(c);
      }
    }
    // Половина вопросов идёт в обратную сторону: знак → чтение.
    const reverse = Math.random() < 0.5;
    const options = [target, ...distractors].sort(() => Math.random() - 0.5);
    return { target, options, reverse };
  }, [chars]);

  useEffect(() => { setQuestion(build()); setPicked(null); }, [build]);

  if (!question) {
    return <Empty glyph="仮" title="Мало знаков для викторины"
      text="Выберите другую азбуку." />;
  }

  const { target, options, reverse } = question;

  function answer(choice) {
    if (picked) return;
    const ok = choice.id === target.id;
    setPicked({ id: choice.id, ok });
    if (ok) celebrateCorrect(node); else wrongAnswer(node);
    setStats((s) => ({
      hits: s.hits + (ok ? 1 : 0),
      total: s.total + 1,
      streak: ok ? s.streak + 1 : 0,
    }));
    setTimeout(() => { setQuestion(build()); setPicked(null); }, 850);
  }

  const acc = stats.total ? Math.round((stats.hits / stats.total) * 100) : 100;

  return (
    <div className="srs-wrap">
      <div className="queue-counts">
        <span className="queue-chip">Точность <b>{acc}%</b></span>
        <span className="queue-chip review">Серия <b>{stats.streak}</b></span>
        <span className="queue-chip">Ответов <b>{stats.total}</b></span>
      </div>

      <div className="card quiz-card" style={{ margin: "0 auto" }}>
        <div className="quiz-glyph" style={{ fontSize: reverse ? undefined : 64 }}>
          {reverse ? target.char : target.romaji}
          {reverse && <SpeakButton text={target.char} />}
        </div>
        <h2 className="quiz-prompt">
          {reverse ? "Как читается этот знак?" : "Какой знак читается так?"}
        </h2>
        <div className="options" ref={setNode} role="group">
          {options.map((o) => {
            let cls = "option";
            if (picked) {
              if (o.id === target.id) cls += " correct";
              else if (o.id === picked.id) cls += " wrong";
              else cls += " dim";
            }
            return (
              <button key={o.id} className={cls} disabled={!!picked}
                onClick={() => answer(o)}
                style={reverse ? undefined : { fontFamily: "var(--font-jp)", fontSize: 26 }}>
                {reverse ? o.romaji : o.char}
              </button>
            );
          })}
        </div>
      </div>
    </div>
  );
}
