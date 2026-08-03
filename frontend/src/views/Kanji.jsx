/*
  Кандзи: список по уровням и страница разбора знака.

  Разбор устроен как у WaniKani: знак раскладывается на радикалы, к ним
  привязана история, а слова со знаком ведут обратно в лексику. Мнемонику
  можно переписать под себя — своя история всегда работает лучше чужой.
*/
import { useEffect, useMemo, useState } from "react";
import { useParams, Link, useSearchParams } from "react-router-dom";
import { api, errorMessage } from "../api";
import { Loader, ErrorBox, LevelChip, SpeakButton, LevelPicker, Empty } from "../ui";

const MNEMONIC_KEY = "kotonoha.kanjiMnemonics.v1";

const readMnemonics = () => {
  try { return JSON.parse(localStorage.getItem(MNEMONIC_KEY)) || {}; }
  catch { return {}; }
};
const writeMnemonic = (char, text) => {
  const all = readMnemonics();
  if (text.trim()) all[char] = text; else delete all[char];
  localStorage.setItem(MNEMONIC_KEY, JSON.stringify(all));
};

export function KanjiList() {
  const [params, setParams] = useSearchParams();
  const level = params.get("level") || "N5";
  const [items, setItems] = useState(null);
  const [err, setErr] = useState("");
  const [query, setQuery] = useState("");

  useEffect(() => {
    setItems(null);
    api.kanji(level).then(setItems).catch((e) => setErr(errorMessage(e)));
  }, [level]);

  const visible = useMemo(() => {
    if (!items) return [];
    const q = query.trim().toLowerCase();
    if (!q) return items;
    return items.filter(
      (k) => k.char.includes(q) || (k.meaning || "").toLowerCase().includes(q)
        || (k.on_readings || "").includes(q) || (k.kun_readings || "").includes(q)
    );
  }, [items, query]);

  if (err) return <ErrorBox msg={err} />;

  return (
    <section className="section">
      <div className="section-head">
        <span className="section-tate" aria-hidden="true">漢字</span>
        <div className="section-head-body">
          <h2>Кандзи</h2>
          <p className="section-desc">
            Каждый знак разобран на радикалы и снабжён историей для запоминания.
            Нажмите на знак, чтобы открыть полный разбор.
          </p>
          <div className="section-head-actions">
            <LevelPicker value={level}
              onChange={(v) => setParams(v ? { level: v } : {})} allLabel="" />
            <div className="form-field" style={{ margin: 0, minWidth: 200 }}>
              <input placeholder="Поиск по знаку или значению" value={query}
                onChange={(e) => setQuery(e.target.value)} aria-label="Поиск по кандзи" />
            </div>
          </div>
        </div>
      </div>

      {!items ? <Loader variant="grid" /> : visible.length === 0 ? (
        <Empty glyph="無" title="Ничего не найдено"
          text={items.length
            ? "Попробуйте другой запрос."
            : `Для уровня ${level} знаки ещё не загружены — их можно импортировать командой import_jlpt.`} />
      ) : (
        <>
          <p className="section-desc" style={{ marginBottom: 14 }}>
            {visible.length} {plural(visible.length, "знак", "знака", "знаков")} уровня {level}
          </p>
          <div className="kanji-grid">
            {visible.map((k) => (
              <Link key={k.id} className="kanji-tile" to={`/kanji/${k.char}`}
                aria-label={`${k.char} — ${k.meaning}`}>
                <span className="kanji-tile-char" aria-hidden="true">{k.char}</span>
                <span className="kanji-tile-meaning" title={k.meaning}>{k.meaning}</span>
              </Link>
            ))}
          </div>
        </>
      )}
    </section>
  );
}

export function KanjiDetail() {
  const { char } = useParams();
  const [k, setK] = useState(null);
  const [err, setErr] = useState("");
  const [mnemonic, setMnemonic] = useState("");
  const [editing, setEditing] = useState(false);

  useEffect(() => {
    setK(null);
    api.kanjiDetail(char)
      .then((data) => {
        setK(data);
        setMnemonic(readMnemonics()[data.char] ?? data.mnemonic ?? "");
      })
      .catch((e) => setErr(errorMessage(e)));
  }, [char]);

  if (err) return <ErrorBox msg={err} />;
  if (!k) return <Loader />;

  const radicals = k.radicals || [];
  const examples = k.examples || [];
  const custom = readMnemonics()[k.char] !== undefined;

  return (
    <section className="section">
      <div style={{ marginBottom: 20 }}>
        <Link className="link" to="/kanji">← Ко всем кандзи</Link>
      </div>

      <div className="kanji-detail">
        <div className="kanji-hero-card">
          <LevelChip level={k.jlpt_level} />
          <div className="kanji-hero jp">{k.char}</div>
          <h1 style={{ fontSize: 24, marginBottom: 10 }}>{k.meaning}</h1>
          <div className="kanji-hero-meta">
            {k.stroke_count > 0 && <span>{k.stroke_count} черт</span>}
            {k.grade > 0 && <span>{k.grade} класс</span>}
          </div>
          <div style={{ marginTop: 18 }}>
            <SpeakButton text={k.char} className="play-btn" title="Произнести знак" />
          </div>
        </div>

        <div>
          <h3 style={{ fontSize: 18, marginBottom: 4 }}>Чтения</h3>
          <div style={{ marginBottom: 26 }}>
            {k.on_readings && (
              <div className="reading-row">
                <span className="reading-label">ON'YOMI</span>
                <span className="reading-value">{k.on_readings}</span>
                <SpeakButton text={k.on_readings.split(",")[0]} />
              </div>
            )}
            {k.kun_readings && (
              <div className="reading-row">
                <span className="reading-label">kun'yomi</span>
                <span className="reading-value">{k.kun_readings}</span>
                <SpeakButton text={k.kun_readings.split(",")[0].replace("・", "")} />
              </div>
            )}
            {!k.on_readings && !k.kun_readings && (
              <p style={{ color: "var(--text-dim)", fontSize: 14 }}>Чтения не заданы.</p>
            )}
          </div>

          {radicals.length > 0 && (
            <>
              <h3 style={{ fontSize: 18, marginBottom: 4 }}>Из чего собран</h3>
              <p className="section-desc" style={{ marginBottom: 4 }}>
                Разложите знак на части — и он перестанет быть картинкой.
              </p>
              <div className="radical-list">
                {radicals.map((r, n) => (
                  <span key={n} style={{ display: "contents" }}>
                    {n > 0 && <span className="radical-plus" aria-hidden="true">+</span>}
                    <span className="radical">
                      <span className="radical-char">{r.char}</span>
                      <span className="radical-meaning">{r.meaning}</span>
                    </span>
                  </span>
                ))}
                <span className="radical-plus" aria-hidden="true">=</span>
                <span className="radical" style={{ borderColor: "var(--accent)" }}>
                  <span className="radical-char" style={{ color: "var(--accent)" }}>{k.char}</span>
                  <span className="radical-meaning">{k.meaning}</span>
                </span>
              </div>
            </>
          )}

          <h3 style={{ fontSize: 18, margin: "26px 0 4px" }}>
            История для запоминания
            {custom && <span className="queue-chip" style={{ marginLeft: 10 }}>ваша версия</span>}
          </h3>
          <div className="mnemonic-box">
            {editing ? (
              <textarea value={mnemonic} onChange={(e) => setMnemonic(e.target.value)}
                aria-label="Своя мнемоника" autoFocus />
            ) : (
              <p>{mnemonic || "Мнемоника не задана — придумайте свою."}</p>
            )}
          </div>
          <div style={{ display: "flex", gap: 10, marginTop: 10 }}>
            {editing ? (
              <>
                <button className="btn btn-primary" onClick={() => {
                  writeMnemonic(k.char, mnemonic);
                  setEditing(false);
                }}>Сохранить</button>
                <button className="btn btn-outline" onClick={() => {
                  setMnemonic(readMnemonics()[k.char] ?? k.mnemonic ?? "");
                  setEditing(false);
                }}>Отмена</button>
              </>
            ) : (
              <>
                <button className="btn btn-ghost" onClick={() => setEditing(true)}>
                  {custom ? "Изменить" : "Написать свою"}
                </button>
                {custom && (
                  <button className="btn btn-outline" onClick={() => {
                    writeMnemonic(k.char, "");
                    setMnemonic(k.mnemonic || "");
                  }}>Вернуть исходную</button>
                )}
              </>
            )}
          </div>

          {examples.length > 0 && (
            <>
              <h3 style={{ fontSize: 18, margin: "26px 0 4px" }}>Слова со знаком</h3>
              <div className="word-list">
                {examples.map((w, n) => (
                  <div className="word-row" key={n}>
                    <span className="word-jp">{w.jp}</span>
                    <span>
                      <span className="word-reading">{w.reading}</span>
                      <span className="word-ru" style={{ display: "block" }}>{w.ru}</span>
                    </span>
                    <SpeakButton text={w.jp} />
                  </div>
                ))}
              </div>
            </>
          )}

          <div className="result-cta" style={{ marginTop: 26 }}>
            <Link className="btn btn-primary" to={`/srs?deck=kanji&level=${k.jlpt_level}`}>
              Повторять кандзи {k.jlpt_level} <span className="arrow">→</span>
            </Link>
          </div>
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
