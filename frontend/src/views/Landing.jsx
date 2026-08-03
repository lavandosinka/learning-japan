/* Лендинг для гостя: обещание продукта и вход в путь. */
import { Link } from "react-router-dom";

function PathStep({ num, title, desc, to }) {
  return (
    <Link className="quick-card lift" to={to}>
      <span className="quick-glyph">{num}</span>
      <h3>{title}</h3>
      <p>{desc}</p>
    </Link>
  );
}

function Tenet({ glyph, title, desc }) {
  return (
    <div className="card lift" style={{ padding: 24 }}>
      <div className="tenet-glyph" aria-hidden="true"
        style={{ fontSize: 44, color: "var(--accent)", lineHeight: 1, marginBottom: 12 }}>
        {glyph}
      </div>
      <h3 style={{ fontSize: 20, marginBottom: 8 }}>{title}</h3>
      <p style={{ fontSize: 14.5, color: "var(--text-muted)" }}>{desc}</p>
    </div>
  );
}

export default function Landing() {
  return (
    <>
      <section className="hero">
        <div className="hero-bg" aria-hidden="true">言の葉</div>
        <div className="hero-inner">
          <p className="hero-kicker ink-in" style={{ "--d": "0ms" }}>
            <span className="jp">日本語学習</span> путь японского языка
          </p>
          {/* Знаки проявляются по одному, в порядке письма. */}
          <h1 className="hero-title" aria-label="ことのは">
            {["こ", "と", "の", "は"].map((ch, n) => (
              <span key={n} aria-hidden="true"
                className={"glyph ink-in" + (ch === "の" ? " ink" : "")}
                style={{ "--d": `${140 + n * 110}ms` }}>{ch}</span>
            ))}
            <br />
            <span className="hero-sub-jp ink-in" style={{ "--d": "620ms" }}>KOTONOHA</span>
          </h1>
          <p className="hero-lead ink-in" style={{ "--d": "700ms" }}>
            «Слова — это листья на дереве сердца». Путь от первого знака хираганы
            до уровня N1: адаптивный тест определит, откуда начинать, а курс,
            интервальное повторение и разбор кандзи доведут до цели.
          </p>
          <div className="hero-cta ink-in" style={{ "--d": "790ms" }}>
            <Link className="btn btn-primary btn-lg" to="/test">
              Узнать свой уровень <span className="arrow">→</span>
            </Link>
            <Link className="btn btn-ghost btn-lg" to="/course">Программа курса</Link>
          </div>
        </div>
        <div className="seigaiha" aria-hidden="true"></div>
      </section>

      <section className="section">
        <div className="section-head">
          <span className="section-tate" aria-hidden="true">道のり</span>
          <div className="section-head-body">
            <h2>Путь по ступеням JLPT</h2>
            <p className="section-desc">
              Шесть фаз в единственно верном порядке: сначала обе азбуки,
              затем уровни от N5 к N1. Перепрыгнуть ступень нельзя — и это правильно.
            </p>
          </div>
        </div>
        <div className="quick-grid">
          <PathStep num="零" title="Фаза 0 · Азбуки"
            desc="Хирагана и катакана целиком: 208 знаков с мнемониками и озвучкой" to="/kana" />
          <PathStep num="一" title="Фаза 1 · N5"
            desc="Частицы, глагол, счётные суффиксы и первая сотня кандзи" to="/course" />
          <PathStep num="二" title="Фаза 2 · N4"
            desc="て-форма, условные конструкции, дарение, потенциал и залог" to="/course" />
          <PathStep num="三" title="Фазы 3–5 · N3–N1"
            desc="Кэйго, письменные конструкции и нюансы классического языка" to="/course" />
        </div>
      </section>

      <section className="section">
        <div className="section-head">
          <span className="section-tate" aria-hidden="true">基礎</span>
          <div className="section-head-body">
            <h2>Как это работает</h2>
            <p className="section-desc">Четыре механики, на которых держится обучение.</p>
          </div>
        </div>
        <div className="quick-grid">
          <Tenet glyph="試" title="Адаптивный тест"
            desc="15–25 вопросов, сложность подстраивается на лету. На выходе — уровень JLPT, CEFR и разбор по четырём навыкам." />
          <Tenet glyph="憶" title="Интервальное повторение"
            desc="Алгоритм SM-2 показывает карточку ровно тогда, когда вы готовы её забыть. Четыре колоды: кана, слова, кандзи, грамматика." />
          <Tenet glyph="部" title="Кандзи через радикалы"
            desc="Каждый знак разобран на части со своей историей. 言 + 五 + 口 — и 語 запоминается навсегда." />
          <Tenet glyph="読" title="Режим чтения"
            desc="Вставьте любой японский текст — получите фуригану и перевод слова по клику." />
        </div>
      </section>

      <section className="section" style={{ textAlign: "center" }}>
        <p className="jp" style={{
          fontSize: "clamp(28px, 5vw, 44px)", letterSpacing: "0.1em", color: "var(--text)",
        }}>継続は力なり</p>
        <p style={{ color: "var(--text-muted)", marginTop: 12 }}>
          «Постоянство — это сила». Японская мудрость об учёбе.
        </p>
        <div className="hero-cta" style={{ justifyContent: "center", marginTop: 26 }}>
          <Link className="btn btn-primary btn-lg" to="/test">
            Начать путь <span className="arrow">→</span>
          </Link>
        </div>
      </section>
    </>
  );
}
