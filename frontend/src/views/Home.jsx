/* Экран «Дом»: разметка 1:1 с макетом (renderHome). */
import { Link } from "react-router-dom";
import { useAuth } from "../auth";

function PathStep({ num, title, desc, to }) {
  return (
    <Link className="path-step" to={to}>
      <span className="path-num">{num}</span>
      <h3>{title}</h3>
      <p>{desc}</p>
      <span className="path-go">→</span>
    </Link>
  );
}

/* Принцип продукта: глиф-тезис и текст, строкой списка. */
function Tenet({ glyph, title, desc }) {
  return (
    <div className="tenet">
      <div className="tenet-glyph" aria-hidden="true">{glyph}</div>
      <div>
        <h3>{title}</h3>
        <p>{desc}</p>
      </div>
    </div>
  );
}

export default function Home() {
  const { user } = useAuth();
  const sp = user?.profile?.spirit;
  const assessed = !!user?.profile?.placement_completed;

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
            «Слова — это листья на дереве сердца». Учи японский через эстетику,
            ритуал и игру. Пройди тест, найди своего духа-проводника и ступай по пути.
          </p>
          <div className="hero-cta ink-in" style={{ "--d": "790ms" }}>
            <Link className="btn btn-primary" to="/test">
              {assessed ? "Пройти тест заново" : "Узнать свой уровень"} <span className="arrow">→</span>
            </Link>
            <Link className="btn btn-ghost" to="/lessons">К урокам</Link>
          </div>
          {sp && (
            <div className="hero-status ink-in" style={{ "--d": "880ms" }}>
              <span className="hero-status-emoji">{sp.emoji}</span>
              <div>
                <strong>{sp.name}</strong> · {sp.level_label} · {user.profile.xp} XP{" "}
                <Link to="/profile" className="link">в кабинет →</Link>
              </div>
            </div>
          )}
        </div>
        <div className="seigaiha" aria-hidden="true"></div>
      </section>

      <section className="section">
        <div className="section-head">
          <span className="section-tate" aria-hidden="true">道のり</span>
          <div className="section-head-body">
            <h2>Твой путь</h2>
            <p className="section-desc">Четыре шага от первого знака до уверенной речи.</p>
          </div>
        </div>
        <div className="path">
          <PathStep num="一" title="Тест" desc="Определяем уровень и подбираем духа-проводника" to="/test" />
          <PathStep num="二" title="Уроки" desc="Короткие интерактивные занятия с карточками" to="/lessons" />
          <PathStep num="三" title="Тренажёр" desc="Случайные задания для ежедневной практики" to="/trainer" />
          <PathStep num="四" title="Кабинет" desc="Прогресс и статистика в японском стиле" to="/profile" />
        </div>
      </section>

      <section className="section">
        <div className="section-head">
          <span className="section-tate" aria-hidden="true">基礎</span>
          <div className="section-head-body">
            <h2>Из чего сделан путь</h2>
            <p className="section-desc">Три опоры, на которых держится обучение.</p>
          </div>
        </div>
        <div className="tenets">
          <Tenet glyph="霊" title="Дух-проводник вместо очков"
            desc="Вводный тест даёт не число, а образ: от Воробья до Дракона. Уровень — это тот, кем ты стал, а не строчка в таблице." />
          <Tenet glyph="墨" title="Материал, а не декор"
            desc="Бумага, тушь и печать здесь работают: ханко подтверждает завершение урока, оберег фиксирует результат теста." />
          <Tenet glyph="観" title="Прогресс, который видно"
            desc="Радар навыков, серия дней и освоенная кана — честные данные о том, где ты сейчас и что делать дальше." />
        </div>
      </section>

      <section className="quote">
        <p className="quote-jp">継続は力なり</p>
        <p className="quote-ru">«Постоянство — это сила». Японская мудрость об учёбе.</p>
      </section>
    </>
  );
}
