/*
  Режим чтения: вставьте японский текст — получите фуригану и разбор слов.

  Разбор словарный (см. furigana.js): фуригана ставится только там, где чтение
  действительно известно из каталогов. Выдумывать чтения для незнакомых слов
  нельзя — неверная подсказка вреднее её отсутствия.
*/
import { useEffect, useMemo, useState } from "react";
import { api, errorMessage } from "../api";
import { Loader, ErrorBox, SpeakButton, LevelChip } from "../ui";
import { buildIndex, tokenize, hasKanji } from "../furigana";

const SAMPLE = "私は毎朝六時に起きます。朝ご飯を食べてから、電車で学校へ行きます。" +
  "今日は天気がいいので、公園を歩きました。";

export default function ReadMode() {
  const [text, setText] = useState(SAMPLE);
  const [dict, setDict] = useState(null);
  const [err, setErr] = useState("");
  const [furigana, setFurigana] = useState(true);
  const [lookup, setLookup] = useState(null);

  useEffect(() => {
    // Индекс собираем из всех уровней сразу: текст может быть любым.
    // full=1 нужен ради слов-примеров — именно они дают чтения составных слов.
    Promise.all([api.vocab(), api.kanji("", true)])
      .then(([vocab, kanji]) => setDict(buildIndex(vocab, kanji)))
      .catch((e) => setErr(errorMessage(e)));
  }, []);

  const tokens = useMemo(
    () => (dict ? tokenize(text, dict) : []),
    [text, dict]
  );

  const known = tokens.filter((t) => t.entry).length;
  const withReading = tokens.filter((t) => t.entry?.trusted && t.entry.reading).length;

  useEffect(() => {
    const close = () => setLookup(null);
    window.addEventListener("scroll", close, true);
    return () => window.removeEventListener("scroll", close, true);
  }, []);

  if (err) return <ErrorBox msg={err} />;

  return (
    <section className="section">
      <div className="section-head">
        <span className="section-tate" aria-hidden="true">読解</span>
        <div className="section-head-body">
          <h2>Режим чтения</h2>
          <p className="section-desc">
            Вставьте любой японский текст — вывеску, письмо, абзац из книги.
            Знакомые слова получат фуригану, по клику откроется перевод.
            Незнакомые останутся без подсказки: выдуманное чтение хуже, чем никакого.
          </p>
          <div className="section-head-actions">
            <div className="seg" role="group" aria-label="Фуригана">
              <button className={`seg-btn${furigana ? " active" : ""}`}
                onClick={() => setFurigana(true)}>С фуриганой</button>
              <button className={`seg-btn${!furigana ? " active" : ""}`}
                onClick={() => setFurigana(false)}>Без неё</button>
            </div>
            <SpeakButton text={text} rate={0.8} className="play-btn"
              title="Прочитать текст вслух" />
            <button className="btn btn-outline" onClick={() => setText("")}>Очистить</button>
          </div>
        </div>
      </div>

      <div className="form-field">
        <label htmlFor="read-src">Исходный текст</label>
        <textarea id="read-src" className="read-input" value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="日本語のテキストをここに貼り付けてください…" />
      </div>

      {!dict ? <Loader /> : (
        <>
          <div className="queue-counts" style={{ justifyContent: "flex-start", margin: "16px 0" }}>
            <span className="queue-chip">распознано слов <b>{known}</b></span>
            <span className="queue-chip">с фуриганой <b>{withReading}</b></span>
            <span className="queue-chip">символов <b>{text.length}</b></span>
          </div>

          {text.trim() ? (
            <div className="read-output" onClick={() => setLookup(null)}>
              {tokens.map((t, i) =>
                t.entry ? (
                  <ruby key={i} className="read-token known"
                    onClick={(e) => {
                      e.stopPropagation();
                      const r = e.currentTarget.getBoundingClientRect();
                      setLookup({
                        entry: t.entry,
                        x: Math.min(r.left, window.innerWidth - 320),
                        y: r.bottom + 8,
                      });
                    }}>
                    {t.text}
                    {/* Фуригана — только для достоверных чтений всего слова. */}
                    {furigana && t.entry.trusted && t.entry.reading && hasKanji(t.text) && (
                      <rt>{t.entry.reading}</rt>
                    )}
                  </ruby>
                ) : (
                  <span key={i} className="read-token">{t.text}</span>
                )
              )}
            </div>
          ) : (
            <div className="read-output" style={{ color: "var(--text-dim)", fontSize: 16 }}>
              Вставьте текст выше — разбор появится здесь.
            </div>
          )}
        </>
      )}

      {lookup && (
        <div className="lookup-pop" style={{ left: lookup.x, top: lookup.y }}
          onClick={(e) => e.stopPropagation()}>
          <div className="lookup-jp">{lookup.entry.surface}</div>
          {lookup.entry.reading ? (
            <div className="lookup-reading">{lookup.entry.reading}</div>
          ) : lookup.entry.readings ? (
            // У одиночного знака чтение зависит от слова — показываем все варианты.
            <div className="lookup-reading">{lookup.entry.readings}</div>
          ) : null}
          <div className="lookup-meaning">{lookup.entry.meaning}</div>
          {!lookup.entry.trusted && (
            <div style={{ fontSize: 12, color: "var(--text-dim)", marginTop: 6 }}>
              Отдельный знак: чтение зависит от слова.
            </div>
          )}
          <div style={{ display: "flex", gap: 8, alignItems: "center", marginTop: 10 }}>
            {lookup.entry.level && <LevelChip level={lookup.entry.level} />}
            <SpeakButton text={lookup.entry.surface} />
          </div>
        </div>
      )}
    </section>
  );
}
