/*
  Справочник грамматики с тегами JLPT (в духе Bunpro): конструкции уровня,
  раскрывающийся разбор и переход в интервальное повторение той же колоды.
*/
import { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { api, errorMessage } from "../api";
import { Loader, ErrorBox, LevelChip, SpeakButton, LevelPicker, Empty } from "../ui";

export default function Grammar() {
  const [params, setParams] = useSearchParams();
  const level = params.get("level") || "N5";
  const [items, setItems] = useState(null);
  const [err, setErr] = useState("");
  const [open, setOpen] = useState(null);
  const [query, setQuery] = useState("");

  useEffect(() => {
    setItems(null);
    setOpen(null);
    api.grammar(level).then(setItems).catch((e) => setErr(errorMessage(e)));
  }, [level]);

  const visible = useMemo(() => {
    if (!items) return [];
    const q = query.trim().toLowerCase();
    if (!q) return items;
    return items.filter(
      (g) => g.pattern.includes(q) || g.title.toLowerCase().includes(q)
        || g.meaning.toLowerCase().includes(q)
    );
  }, [items, query]);

  const byTopic = useMemo(() => {
    const map = new Map();
    for (const g of visible) {
      const key = g.topic || "Прочее";
      if (!map.has(key)) map.set(key, []);
      map.get(key).push(g);
    }
    return [...map.entries()];
  }, [visible]);

  if (err) return <ErrorBox msg={err} />;

  return (
    <section className="section">
      <div className="section-head">
        <span className="section-tate" aria-hidden="true">文法</span>
        <div className="section-head-body">
          <h2>Грамматика</h2>
          <p className="section-desc">
            Конструкции с тегом уровня: образование, значение и живые примеры.
            Всё это же доступно карточками в режиме повторения.
          </p>
          <div className="section-head-actions">
            <LevelPicker value={level}
              onChange={(v) => setParams(v ? { level: v } : {})} allLabel="" />
            <div className="form-field" style={{ margin: 0, minWidth: 200 }}>
              <input placeholder="Поиск по конструкции" value={query}
                onChange={(e) => setQuery(e.target.value)} aria-label="Поиск по грамматике" />
            </div>
            <Link className="btn btn-ghost" to={`/srs?deck=grammar&level=${level}`}>
              Повторять карточками →
            </Link>
          </div>
        </div>
      </div>

      {!items ? <Loader /> : visible.length === 0 ? (
        <Empty glyph="無" title="Ничего не найдено"
          text={items.length
            ? "Попробуйте другой запрос."
            : `Для уровня ${level} конструкции ещё не загружены — их можно импортировать командой import_jlpt.`} />
      ) : (
        byTopic.map(([topic, list]) => (
          <div key={topic} style={{ marginBottom: 26 }}>
            <div className="unit-title">{topic}</div>
            <div className="grammar-list">
              {list.map((g) => {
                const expanded = open === g.id;
                return (
                  <div key={g.id} className={`grammar-card${expanded ? "" : " lift"}`}
                    role="button" tabIndex={0}
                    aria-expanded={expanded}
                    onClick={() => setOpen(expanded ? null : g.id)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" || e.key === " ") {
                        e.preventDefault();
                        setOpen(expanded ? null : g.id);
                      }
                    }}>
                    <div className="grammar-card-head">
                      <span className="grammar-card-pattern">{g.pattern}</span>
                      <h3>{g.title}</h3>
                      <LevelChip level={g.jlpt_level} />
                      <span style={{ marginLeft: "auto", color: "var(--text-dim)" }}>
                        {expanded ? "▲" : "▼"}
                      </span>
                    </div>
                    <p className="grammar-card-meaning">{g.meaning}</p>

                    {expanded && (
                      <div className="grammar-card-body">
                        {g.formation && <div className="formation">{g.formation}</div>}
                        {g.explanation && (
                          <p style={{ color: "var(--text-muted)", marginBottom: 14 }}>
                            {g.explanation}
                          </p>
                        )}
                        {(g.examples || []).map((ex, n) => (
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
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        ))
      )}
    </section>
  );
}
