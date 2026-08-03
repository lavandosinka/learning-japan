/* KOTONOHA: графики на инлайновом SVG.
   Каждая функция возвращает строку SVG, которую рендерим через dangerouslySetInnerHTML.
   Цвета берутся из CSS-переменных темы, поэтому графики переключаются
   вместе со светлой/тёмной палитрой без пересборки разметки. */

function poly(points) {
  return points.map((p) => p[0].toFixed(1) + "," + p[1].toFixed(1)).join(" ");
}

export function radar(skills) {
  const labels = [
    ["reading", "Чтение"],
    ["writing", "Письмо"],
    ["listening", "Аудио"],
    ["grammar", "Грамм."],
    ["vocab", "Слова"],
  ];
  const size = 300, cx = size / 2, cy = size / 2 + 6, R = 105;
  const n = labels.length;
  const angle = (i) => (Math.PI * 2 * i) / n - Math.PI / 2;

  let rings = "";
  for (let r = 1; r <= 4; r++) {
    const pts = [];
    for (let i = 0; i < n; i++) {
      const rr = (R * r) / 4;
      pts.push([cx + rr * Math.cos(angle(i)), cy + rr * Math.sin(angle(i))]);
    }
    rings += `<polygon points="${poly(pts)}" fill="none" stroke="var(--border)" stroke-width="1"/>`;
  }

  let spokes = "", labelsSvg = "", dataPts = [];
  for (let i = 0; i < n; i++) {
    const ox = cx + R * Math.cos(angle(i));
    const oy = cy + R * Math.sin(angle(i));
    spokes += `<line x1="${cx}" y1="${cy}" x2="${ox.toFixed(1)}" y2="${oy.toFixed(1)}" stroke="var(--border)"/>`;

    const v = Math.max(0, Math.min(100, skills[labels[i][0]] || 0)) / 100;
    dataPts.push([cx + R * v * Math.cos(angle(i)), cy + R * v * Math.sin(angle(i))]);

    const lx = cx + (R + 24) * Math.cos(angle(i));
    const ly = cy + (R + 24) * Math.sin(angle(i));
    const anchor = Math.abs(lx - cx) < 8 ? "middle" : lx > cx ? "start" : "end";
    labelsSvg += `<text x="${lx.toFixed(1)}" y="${(ly + 4).toFixed(1)}" text-anchor="${anchor}" class="rad-label">${labels[i][1]}</text>`;
  }

  // Стартовая форма: точка в центре, фигура разворачивается наружу.
  const seed = poly(dataPts.map(() => [cx, cy]));
  const SPL = `calcMode="spline" keyTimes="0;1" keySplines="0.22 1 0.36 1"`;

  return `<svg viewBox="-44 -4 ${size + 88} ${size + 14}" class="chart radar" role="img" aria-label="Профиль навыков">
    ${rings}${spokes}
    <polygon points="${seed}" fill="color-mix(in srgb, var(--accent) 22%, transparent)" stroke="var(--accent)" stroke-width="2.5" stroke-linejoin="round">
      <animate attributeName="points" from="${seed}" to="${poly(dataPts)}" dur="0.85s" fill="freeze" ${SPL}/>
    </polygon>
    ${dataPts.map((p, i) => `<circle cx="${p[0].toFixed(1)}" cy="${p[1].toFixed(1)}" r="3.5" fill="var(--accent)" opacity="0">
      <animate attributeName="opacity" from="0" to="1" begin="${(0.45 + i * 0.07).toFixed(2)}s" dur="0.3s" fill="freeze"/>
    </circle>`).join("")}
    ${labelsSvg}
  </svg>`;
}

export function ring(percent, label, sub) {
  const p = Math.max(0, Math.min(100, percent));
  const size = 200, cx = size / 2, cy = size / 2, r = 80;
  const c = 2 * Math.PI * r;
  const dash = (c * p) / 100;
  return `<svg viewBox="0 0 ${size} ${size}" class="chart ring" role="img" aria-label="${label} ${p}%">
    <circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="var(--surface-2)" stroke-width="14"/>
    <circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="var(--accent)" stroke-width="14"
      stroke-linecap="round" stroke-dasharray="${dash.toFixed(1)} ${(c - dash).toFixed(1)}"
      transform="rotate(-90 ${cx} ${cy})">
      <animate attributeName="stroke-dasharray" from="0 ${c.toFixed(1)}" to="${dash.toFixed(1)} ${(c - dash).toFixed(1)}" dur="0.9s" fill="freeze" calcMode="spline" keySplines="0.2 0.8 0.2 1"/>
    </circle>
    <text x="${cx}" y="${cy - 2}" text-anchor="middle" class="ring-num">${Math.round(p)}<tspan class="ring-pct">%</tspan></text>
    <text x="${cx}" y="${cy + 22}" text-anchor="middle" class="ring-sub">${sub || ""}</text>
  </svg>`;
}

export function bars(values, labels) {
  const w = 320, h = 200, pad = 28, base = h - 30;
  const max = Math.max(10, ...values);
  const bw = (w - pad * 2) / values.length;
  let bs = "", ls = "", grid = "";

  for (let g = 0; g <= 3; g++) {
    const y = 24 + ((base - 24) * g) / 3;
    grid += `<line x1="${pad}" y1="${y.toFixed(1)}" x2="${w - pad}" y2="${y.toFixed(1)}" stroke="var(--border)"/>`;
  }

  values.forEach((v, i) => {
    const bh = ((base - 24) * v) / max;
    const x = pad + i * bw + bw * 0.18;
    const y = base - bh;
    const bwid = bw * 0.64;
    const today = i === values.length - 1;
    bs += `<rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${bwid.toFixed(1)}" height="${bh.toFixed(1)}"
      rx="4" fill="${today ? "var(--accent)" : "var(--teal)"}" opacity="${today ? 1 : 0.78}">
      <animate attributeName="height" from="0" to="${bh.toFixed(1)}" dur="0.7s" fill="freeze" calcMode="spline" keySplines="0.2 0.8 0.2 1"/>
      <animate attributeName="y" from="${base}" to="${y.toFixed(1)}" dur="0.7s" fill="freeze" calcMode="spline" keySplines="0.2 0.8 0.2 1"/>
    </rect>`;
    if (v > 0) bs += `<text x="${(x + bwid / 2).toFixed(1)}" y="${(y - 6).toFixed(1)}" text-anchor="middle" class="bar-val">${v}</text>`;
    ls += `<text x="${(pad + i * bw + bw / 2).toFixed(1)}" y="${h - 8}" text-anchor="middle" class="bar-lab">${labels[i]}</text>`;
  });

  return `<svg viewBox="0 0 ${w} ${h}" class="chart bars" role="img" aria-label="Активность за неделю">
    ${grid}${bs}${ls}</svg>`;
}

export function donut(value, total, label) {
  const p = Math.max(0, Math.min(1, value / total));
  const size = 200, cx = size / 2, cy = size / 2, r = 70;
  const c = 2 * Math.PI * r;
  const dash = c * p;
  return `<svg viewBox="0 0 ${size} ${size}" class="chart donut" role="img" aria-label="${label}">
    <circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="var(--surface-2)" stroke-width="20"/>
    <circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="var(--green)" stroke-width="20"
      stroke-linecap="round" stroke-dasharray="${dash.toFixed(1)} ${(c - dash).toFixed(1)}"
      transform="rotate(-90 ${cx} ${cy})">
      <animate attributeName="stroke-dasharray" from="0 ${c.toFixed(1)}" to="${dash.toFixed(1)} ${(c - dash).toFixed(1)}" dur="0.9s" fill="freeze" calcMode="spline" keySplines="0.2 0.8 0.2 1"/>
    </circle>
    <text x="${cx}" y="${cy - 4}" text-anchor="middle" class="ring-num">${value}<tspan class="ring-pct">/${total}</tspan></text>
    <text x="${cx}" y="${cy + 22}" text-anchor="middle" class="ring-sub">${label}</text>
  </svg>`;
}

export default { radar, ring, bars, donut };
