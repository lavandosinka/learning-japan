/*
  Интервальное повторение: карточка с переворотом и четыре оценки SM-2.

  Очередь и интервалы считает сервер (progress/srs.py). Здесь — механика
  сеанса: показать лицо карточки, дать вспомнить, раскрыть оборот, принять
  оценку. Карточка с оценкой «again» возвращается в конец текущей очереди.
*/
import { useEffect, useState, useCallback, useRef } from "react";
import { useSearchParams, useNavigate, Link } from "react-router-dom";
import { api, errorMessage } from "../api";
import { useAuth } from "../auth";
import { Loader, ErrorBox, LevelChip, SpeakButton, Empty, LevelPicker, useToast } from "../ui";
import { useAchievements } from "../achievements";
import { celebrateCorrect, celebrateScreen, countUp } from "../fx";

const DECKS = [
  { code: "vocab", label: "Лексика", jp: "語" },
  { code: "kanji", label: "Кандзи", jp: "漢" },
  { code: "kana", label: "Кана", jp: "仮" },
  { code: "grammar", label: "Грамматика", jp: "文" },
];

const GRADES = [
  { code: "again", label: "Ещё раз", hint: "не вспомнил", cls: "grade-again", key: "1" },
  { code: "hard", label: "Трудно", hint: "с усилием", cls: "grade-hard", key: "2" },
  { code: "good", label: "Хорошо", hint: "вспомнил", cls: "grade-good", key: "3" },
  { code: "easy", label: "Легко", hint: "мгновенно", cls: "grade-easy", key: "4" },
];

export default function Srs() {
  const [params, setParams] = useSearchParams();
  const deck = DECKS.some((d) => d.code === params.get("deck"))
    ? params.get("deck") : "vocab";
  const level = params.get("level") || "";

  const [queue, setQueue] = useState(null);
  const [counts, setCounts] = useState({});
  const [idx, setIdx] = useState(0);
  const [revealed, setRevealed] = useState(false);
  const [err, setErr] = useState("");
  const [session, setSession] = useState({ done: 0, again: 0, good: 0, xp: 0 });
  const [finished, setFinished] = useState(false);
  const cardRef = useRef(null);

  const { user, ready, reload } = useAuth();
  const nav = useNavigate();
  const toast = useToast();
  const notifyAch = useAchievements();

  useEffect(() => {
    if (ready && !user) nav("/auth", { state: { from: "/srs" } });
  }, [ready, user, nav]);

  const load = useCallback(() => {
    setQueue(null);
    setIdx(0);
    setRevealed(false);
    setFinished(false);
    setSession({ done: 0, again: 0, good: 0, xp: 0 });
    api.srsQueue(deck, level, 20)
      .then((d) => { setQueue(d.cards); setCounts(d.counts); })
      .catch((e) => setErr(errorMessage(e)));
  }, [deck, level]);

  useEffect(() => { if (user) load(); }, [user, load]);

  const card = queue?.[idx];

  const grade = useCallback(async (code) => {
    if (!card) return;
    const item = card.item;
    setRevealed(false);
    try {
      const res = await api.srsReview(deck, item.id, code);
      notifyAch(res.new_achievements);
      if (res.correct) celebrateCorrect(cardRef.current, { particles: code === "easy" });
      setSession((s) => ({
        done: s.done + 1,
        again: s.again + (code === "again" ? 1 : 0),
        good: s.good + (res.correct ? 1 : 0),
        xp: s.xp + (res.xp_awarded || 0),
      }));
      // «Ещё раз» возвращает карточку в конец текущей очереди.
      setQueue((q) => {
        const rest = [...q];
        const [cur] = rest.splice(idx, 1);
        if (code === "again") rest.push(cur);
        return rest;
      });
      setIdx((i) => i);   // индекс не двигаем: элемент удалён из массива
    } catch (e) {
      setErr(errorMessage(e));
    }
  }, [card, deck, idx, notifyAch]);

  // Очередь опустела — показываем итог сеанса.
  useEffect(() => {
    if (queue && queue.length === 0 && session.done > 0 && !finished) {
      setFinished(true);
      celebrateScreen(50);
      reload();
    }
  }, [queue, session.done, finished, reload]);

  /* Клавиатура: пробел раскрывает карточку, 1–4 ставят оценку. */
  useEffect(() => {
    const onKey = (e) => {
      if (!card) return;
      if (!revealed && (e.key === " " || e.key === "Enter")) {
        e.preventDefault();
        setRevealed(true);
        return;
      }
      if (revealed) {
        const g = GRADES.find((x) => x.key === e.key);
        if (g) { e.preventDefault(); grade(g.code); }
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [card, revealed, grade]);

  if (!user) return null;
  if (err) return <ErrorBox msg={err} />;

  const deckMeta = DECKS.find((d) => d.code === deck);
  const setParam = (key, value) => {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value); else next.delete(key);
    setParams(next);
  };

  const header = (
    <div className="section-head">
      <span className="section-tate" aria-hidden="true">復習</span>
      <div className="section-head-body">
        <h2>Повторение · {deckMeta.label}</h2>
        <p className="section-desc">
          Интервалы подбирает алгоритм SM-2: чем увереннее ответ, тем позже
          карточка вернётся. Честная оценка работает лучше завышенной.
        </p>
        <div className="section-head-actions">
          <div className="seg" role="group" aria-label="Колода">
            {DECKS.map((d) => (
              <button key={d.code} className={`seg-btn${deck === d.code ? " active" : ""}`}
                onClick={() => setParam("deck", d.code)}>
                <span className="jp">{d.jp}</span> {d.label}
              </button>
            ))}
          </div>
          {deck !== "kana" && (
            <LevelPicker value={level} onChange={(v) => setParam("level", v)} />
          )}
        </div>
      </div>
    </div>
  );

  if (!queue) return <><section className="section">{header}</section><Loader /></>;

  if (finished) {
    return (
      <section className="section">
        {header}
        <SessionSummary session={session} onRepeat={load} />
      </section>
    );
  }

  if (!card) {
    return (
      <section className="section">
        {header}
        <Empty glyph="空" title="На сегодня всё"
          text="Просроченных карточек в этой колоде нет. Возьмите другую колоду или пройдите урок — новые карточки появятся сами.">
          <Link className="btn btn-primary" to="/course">К программе курса</Link>
        </Empty>
      </section>
    );
  }

  return (
    <section className="section">
      {header}
      <div className="srs-wrap">
        <div className="queue-counts">
          <span className="queue-chip new">новых <b>{counts.new ?? 0}</b></span>
          <span className="queue-chip learn">изучается <b>{counts.learning ?? 0}</b></span>
          <span className="queue-chip review">к повтору <b>{counts.review ?? 0}</b></span>
          <span className="queue-chip">в сеансе осталось <b>{queue.length}</b></span>
        </div>

        <div className="card srs-card" ref={cardRef}>
          <CardFace deck={deck} item={card.item} revealed={revealed} state={card.state} />

          {!revealed && (
            <>
              <p className="srs-reveal-hint">
                Вспомнили? Нажмите <span className="kbd">Пробел</span> или кнопку ниже.
              </p>
              <button className="btn btn-primary" style={{ margin: "10px auto 0" }}
                onClick={() => setRevealed(true)}>
                Показать ответ
              </button>
            </>
          )}
        </div>

        {revealed && (
          <>
            <div className="srs-grades">
              {GRADES.map((g) => (
                <button key={g.code} className={`grade-btn ${g.cls}`}
                  onClick={() => grade(g.code)}>
                  {g.label}
                  <small>{g.hint}</small>
                </button>
              ))}
            </div>
            <div className="kbd-hint">
              <span><span className="kbd">1</span>–<span className="kbd">4</span> оценить</span>
              <span>«Ещё раз» вернёт карточку в конец сеанса</span>
            </div>
          </>
        )}
      </div>
    </section>
  );
}

/* Лицо и оборот карточки зависят от колоды. */
function CardFace({ deck, item, revealed, state }) {
  if (deck === "vocab") {
    return (
      <>
        <div className="srs-front">
          {item.display}
          <SpeakButton text={item.display} />
        </div>
        {revealed && (
          <>
            {item.kanji_form && <div className="srs-reading">{item.word}</div>}
            <div className="srs-meaning">{item.meaning}</div>
            <div className="srs-pos">{item.part_of_speech} · {item.romaji}</div>
            {item.example_jp && (
              <div className="srs-example">
                <div className="example-jp">
                  <span>{item.example_jp}</span>
                  <SpeakButton text={item.example_jp} />
                </div>
                <div className="example-ru">{item.example_ru}</div>
              </div>
            )}
          </>
        )}
        {!revealed && <StateHint state={state} level={item.jlpt_level} />}
      </>
    );
  }

  if (deck === "kanji") {
    return (
      <>
        <div className="srs-front" style={{ fontSize: "clamp(64px, 14vw, 120px)" }}>
          {item.char}
        </div>
        {revealed && (
          <>
            <div className="srs-meaning">{item.meaning}</div>
            {item.on_readings && (
              <div className="srs-reading">ON: {item.on_readings}</div>
            )}
            {item.kun_readings && (
              <div className="srs-reading" style={{ color: "var(--teal)" }}>
                kun: {item.kun_readings}
              </div>
            )}
            {item.mnemonic && <div className="srs-example">{item.mnemonic}</div>}
            <Link className="link" to={`/kanji/${item.char}`} style={{ marginTop: 10 }}>
              Полный разбор знака →
            </Link>
          </>
        )}
        {!revealed && <StateHint state={state} level={item.jlpt_level} />}
      </>
    );
  }

  if (deck === "kana") {
    return (
      <>
        <div className="srs-front">
          {item.char}
          <SpeakButton text={item.char} />
        </div>
        {revealed && (
          <>
            <div className="srs-meaning">{item.romaji}</div>
            <div className="srs-pos">{item.cyrillic}</div>
            {item.mnemonic && <div className="srs-example">{item.mnemonic}</div>}
          </>
        )}
        {!revealed && <StateHint state={state} />}
      </>
    );
  }

  // grammar
  return (
    <>
      <div className="srs-front" style={{ fontSize: "clamp(28px, 6vw, 44px)" }}>
        {item.pattern}
      </div>
      {revealed && (
        <>
          <div className="srs-meaning">{item.meaning}</div>
          {item.formation && <div className="formation">{item.formation}</div>}
          {(item.examples || []).slice(0, 2).map((ex, n) => (
            <div className="srs-example" key={n}>
              <div className="example-jp">
                <span>{ex.jp}</span>
                <SpeakButton text={ex.jp} />
              </div>
              <div className="example-ru">{ex.ru}</div>
            </div>
          ))}
        </>
      )}
      {!revealed && <StateHint state={state} level={item.jlpt_level} />}
    </>
  );
}

function StateHint({ state, level }) {
  const labels = { new: "новая карточка", learning: "изучается", review: "на повторении" };
  return (
    <div style={{ display: "flex", gap: 8, justifyContent: "center", marginTop: 8 }}>
      {level && <LevelChip level={level} />}
      <span className="queue-chip">{labels[state] || state}</span>
    </div>
  );
}

function SessionSummary({ session, onRepeat }) {
  const [xp, setXp] = useState(0);
  useEffect(() => countUp(0, session.xp, 900, setXp), [session.xp]);
  const accuracy = session.done ? Math.round((session.good / session.done) * 100) : 100;

  return (
    <div className="card session-summary" style={{ maxWidth: 520, margin: "0 auto" }}>
      <div className="levelup-jp">お疲れさま！</div>
      <h2 style={{ fontSize: 28, marginBottom: 8 }}>Сеанс завершён</h2>
      <p style={{ color: "var(--text-muted)" }}>
        Карточки вернутся тогда, когда алгоритм сочтёт нужным — заглядывать
        раньше смысла нет.
      </p>
      <div className="summary-stats">
        <div><strong className="num">{session.done}</strong><span>повторено</span></div>
        <div><strong className="num">{accuracy}%</strong><span>точность</span></div>
        <div><strong className="num">+{xp}</strong><span>XP</span></div>
        <div><strong className="num">{session.again}</strong><span>на доработку</span></div>
      </div>
      <div className="result-cta" style={{ justifyContent: "center" }}>
        <button className="btn btn-primary" onClick={onRepeat}>Взять ещё</button>
        <Link className="btn btn-ghost" to="/home">На дашборд</Link>
      </div>
    </div>
  );
}
