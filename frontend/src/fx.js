/*
  Микровзаимодействия: подтверждение верного ответа, отказ при ошибке, конфетти.

  Всё построено на Web Animations API, без библиотек: анимации идут в
  композиторе, не трогают layout и автоматически отменяются вместе с узлом.
  При prefers-reduced-motion эффекты вырождаются в мгновенную смену состояния.
*/

const PARTICLE_COLORS = ["#e84855", "#f5a623", "#4ecdc4", "#ffffff"];

export const prefersReducedMotion = () =>
  window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches ?? false;

/* Конфетти из центра элемента. */
export function spawnParticles(origin, count = 12) {
  if (!origin || prefersReducedMotion()) return;
  const rect = origin.getBoundingClientRect();
  const cx = rect.left + rect.width / 2;
  const cy = rect.top + rect.height / 2;

  for (let i = 0; i < count; i++) {
    const p = document.createElement("div");
    p.setAttribute("aria-hidden", "true");
    p.style.cssText = `
      position:fixed; width:8px; height:8px; border-radius:50%;
      background:${PARTICLE_COLORS[i % PARTICLE_COLORS.length]};
      left:${cx}px; top:${cy}px; margin:-4px 0 0 -4px;
      pointer-events:none; z-index:400;
    `;
    document.body.appendChild(p);

    const angle = (i / count) * Math.PI * 2 + Math.random() * 0.4;
    const dist = 60 + Math.random() * 46;
    const anim = p.animate(
      [
        { transform: "translate(0,0) scale(1)", opacity: 1 },
        {
          transform: `translate(${Math.cos(angle) * dist}px, ${Math.sin(angle) * dist}px) scale(0)`,
          opacity: 0,
        },
      ],
      { duration: 600 + Math.random() * 220, easing: "cubic-bezier(0.22, 1, 0.36, 1)" }
    );
    anim.onfinish = () => p.remove();
    anim.oncancel = () => p.remove();
  }
}

/* Верный ответ: короткий «вдох» карточки + конфетти. */
export function celebrateCorrect(element, { particles = true } = {}) {
  if (!element) return;
  if (!prefersReducedMotion()) {
    element.animate(
      [
        { transform: "scale(1)" },
        { transform: "scale(1.04)" },
        { transform: "scale(1)" },
      ],
      { duration: 400, easing: "ease-out" }
    );
  }
  if (particles) spawnParticles(element);
}

/* Ошибка: горизонтальное «нет». */
export function wrongAnswer(element) {
  if (!element || prefersReducedMotion()) return;
  element.animate(
    [
      { transform: "translateX(0)" },
      { transform: "translateX(-8px)" },
      { transform: "translateX(8px)" },
      { transform: "translateX(-6px)" },
      { transform: "translateX(0)" },
    ],
    { duration: 350, easing: "ease-in-out" }
  );
}

/* Салют на весь экран — для завершения урока и повышения уровня. */
export function celebrateScreen(count = 60) {
  if (prefersReducedMotion()) return;
  const origin = {
    getBoundingClientRect: () => ({
      left: window.innerWidth / 2,
      top: window.innerHeight * 0.38,
      width: 0,
      height: 0,
    }),
  };
  spawnParticles(origin, count);
}

/*
  Плавно набирающееся число. Возвращает функцию отмены,
  чтобы вызывающий эффект мог прибраться за собой.
*/
export function countUp(from, to, ms, onTick) {
  if (prefersReducedMotion() || from === to) {
    onTick(to);
    return () => {};
  }
  let raf;
  let start;
  const ease = (x) => 1 - Math.pow(1 - x, 4);
  const step = (t) => {
    start ??= t;
    const p = Math.min(1, (t - start) / ms);
    onTick(Math.round(from + (to - from) * ease(p)));
    if (p < 1) raf = requestAnimationFrame(step);
  };
  raf = requestAnimationFrame(step);
  return () => cancelAnimationFrame(raf);
}
