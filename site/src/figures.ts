// The drawings, as plain SVG strings. The build writes them into the page and the browser draws them again for tabs and
// small screens. `W` is the width in pixels, so the text keeps its size on every screen.
export const INK = "#14141c";
export const SKY = "#87ceeb";
export const DEEP = "#047fa2";
export const NAVY = "#003448";
export const POWDER = "#b0e0e6";
const GREY = "#57575d";
const MUTED = "#79797d";
const HAIR = "#dddddf";

type Cell = readonly number[]; // a mean, and the two ends of its interval when there is one
export type Series = { name: string; color: string };
type Scale = { min: number; max: number; step: number; fmt: (v: number) => string; label: string };

const esc = (s: string | number) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/"/g, "&quot;");
const round = (v: number) => +v.toFixed(1);
const narrow = (W: number) => W < 560;
const ticks = (s: Scale) => Array.from({ length: Math.floor((s.max - s.min) / s.step + 1e-9) + 1 }, (_, i) => s.min + i * s.step);

// a tooltip: the title, then one "name <tab> value" a line
const tip = (title: string, rows: [string, string][]) => ` data-tip="${esc([title, ...rows.map((r) => r.join("\t"))].join("\n"))}"`;

type Write = { size?: number; fill?: string; at?: "start" | "middle" | "end"; late?: boolean; turn?: boolean };
function text(x: number, y: number, s: string | number, o: Write = {}) {
  const place = o.turn ? `transform="translate(${round(x)} ${round(y)}) rotate(-90)"` : `x="${round(x)}" y="${round(y)}"`;
  return `<text ${place} font-size="${o.size ?? 12}" fill="${o.fill ?? GREY}" text-anchor="${o.at ?? "middle"}"${o.late ? ' class="late"' : ""}>${esc(s)}</text>`;
}

function wrap(s: string, letters: number): string[] {
  const lines: string[] = [];
  for (const word of s.split(" ")) {
    const last = lines.at(-1);
    if (last !== undefined && `${last} ${word}`.length <= letters) lines[lines.length - 1] = `${last} ${word}`;
    else lines.push(word);
  }
  return lines;
}

const svg = (W: number, h: number, body: string, label: string) =>
  `<svg viewBox="0 0 ${W} ${round(h)}" role="img" aria-label="${esc(label)}">${body}</svg>`;

/** a bar with its free end rounded: at the top, or at the right */
function bar(x: number, y: number, w: number, h: number, color: string, more = "", side: "top" | "right" | "none" = "top") {
  const [wide, tall] = [Math.max(w, 1.5), Math.max(h, 1.5)];
  const r = side === "none" ? 0 : side === "top" ? Math.min(7, tall, wide / 2) : Math.min(tall / 2, wide);
  const shape =
    side === "right"
      ? `M${round(x)},${round(y)}h${round(wide - r)}a${round(r)},${round(r)} 0 0 1 0,${round(tall)}h${round(r - wide)}z`
      : `M${round(x)},${round(y + tall)}v${round(r - tall)}q0,${round(-r)} ${round(r)},${round(-r)}h${round(wide - 2 * r)}q${round(r)},0 ${round(r)},${round(r)}v${round(tall - r)}z`;
  return `<path class="mark${side === "right" ? " across" : ""}" d="${shape}" fill="${color}"${more}/>`;
}

/** colour that fades out towards the axis. the name has to be unique on the page */
const fade = (id: string, color: string, top: number) =>
  `<linearGradient id="${id}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${color}" stop-opacity="${top}"/><stop offset="1" stop-color="${color}" stop-opacity="0"/></linearGradient>`;

const whisker = (x: number, top: number, low: number) =>
  `<path class="late" d="M${round(x)},${round(top)}V${round(low)}M${round(x - 3.5)},${round(top)}h7M${round(x - 3.5)},${round(low)}h7" stroke="${INK}" stroke-width="1.2" fill="none"/>`;

/** horizontal gridlines, their numbers, and the function that places a value */
function rise(W: number, right: number, s: Scale, top: number, low: number) {
  const left = narrow(W) ? 40 : 68;
  const y = (v: number) => low - ((v - s.min) / (s.max - s.min)) * (low - top);
  const grid = ticks(s)
    .map((v) => `<rect x="${left}" y="${round(y(v) - 0.5)}" width="${round(W - left - right)}" height="1" fill="${HAIR}"/>${text(left - 9, y(v) + 4, s.fmt(v), { at: "end" })}`)
    .join("");
  return { left, y, grid: grid + (narrow(W) ? text(0, 10, s.label, { at: "start" }) : text(11, (top + low) / 2, s.label, { turn: true })) };
}

/** groups of bars that start at zero, in the order of the series */
export function grouped(W: number, p: { y: Scale; series: Series[]; groups: { label: string; cells: Cell[] }[] }) {
  const h = 370;
  const low = h - 44;
  const { left, y, grid } = rise(W, 0, p.y, narrow(W) ? 40 : 24, low);
  const slot = (W - left) / p.groups.length;
  const wide = Math.min((slot * 0.78) / p.series.length, 74);
  let out = grid;
  p.groups.forEach((g, i) => {
    const start = left + slot * (i + 0.5) - (wide * p.series.length) / 2;
    g.cells.forEach(([v = 0, from, to], k) => {
      const s = p.series[k];
      if (!s) return;
      const x = start + k * wide;
      const range = from === undefined || to === undefined ? "" : ` (${p.y.fmt(from)} to ${p.y.fmt(to)})`;
      out += bar(x, y(v), wide - 5, y(0) - y(v), s.color, tip(g.label, [[s.name, p.y.fmt(v) + range]]));
      if (range) out += whisker(x + wide / 2 - 2.5, y(to ?? v), y(from ?? v));
      out += text(x + wide / 2 - 2.5, y(to ?? v) - 8, p.y.fmt(v), { fill: INK, late: true, size: wide < 24 ? 10 : 12 });
    });
    wrap(g.label, Math.max(8, Math.floor(slot / 6.4))).forEach((line, k) => {
      out += text(left + slot * (i + 0.5), low + 20 + k * 15, line);
    });
  });
  return svg(W, h, out, p.y.label);
}

/** parts of a whole, one bar a case. the ribbons between the bars only lead the eye */
export function stacked(W: number, p: { y: Scale; series: (Series & { text: string; ribbon: string })[]; bars: { label: string; parts: number[] }[] }) {
  const h = 370;
  const low = h - 44;
  const { left, y, grid } = rise(W, 0, p.y, narrow(W) ? 30 : 14, low);
  const slot = (W - left) / p.bars.length;
  const wide = Math.min(slot * 0.5, 120);
  let out = grid;
  const under = (i: number, k: number) => (p.bars[i]?.parts ?? []).slice(0, k).reduce((a, b) => a + b, 0);
  p.bars.slice(1).forEach((_, i) => {
    const a = left + slot * (i + 0.5) + wide / 2;
    const b = a + slot - wide;
    const m = (a + b) / 2;
    p.series.forEach((s, k) => {
      const [a0, a1, b0, b1] = [under(i, k), under(i, k + 1), under(i + 1, k), under(i + 1, k + 1)].map((v) => round(y(v)));
      out += `<path class="late" d="M${round(a)},${a1}C${round(m)},${a1} ${round(m)},${b1} ${round(b)},${b1}V${b0}C${round(m)},${b0} ${round(m)},${a0} ${round(a)},${a0}Z" fill="${s.ribbon}"/>`;
    });
  });
  p.bars.forEach((b, i) => {
    const x = left + slot * (i + 0.5) - wide / 2;
    const rows = p.series.map((s, k): [string, string] => [s.name, p.y.fmt(b.parts[k] ?? 0)]);
    let below = 0;
    p.series.forEach((s, k) => {
      const v = b.parts[k] ?? 0;
      if (v <= 0) return;
      out += bar(x, y(below + v), wide, y(below) - y(below + v), s.color, tip(b.label, rows), "none");
      out += text(x + wide / 2, y(below + v / 2) + 4, p.y.fmt(v), { fill: s.text, late: true });
      below += v;
    });
    wrap(b.label, Math.floor(slot / 6.4)).forEach((line, k) => {
      out += text(left + slot * (i + 0.5), low + 20 + k * 15, line);
    });
  });
  return svg(W, h, out, p.y.label);
}

type Point = [number, number];
/** a smooth path that never leaves the range of its points */
function smooth(points: Point[]) {
  const slope = points.slice(1).map(([x, y], i) => (y - (points[i]?.[1] ?? 0)) / (x - (points[i]?.[0] ?? 0)));
  const lean = points.map((_, i) => {
    const before = slope[i - 1] ?? slope[i] ?? 0;
    const after = slope[i] ?? before;
    return before * after <= 0 ? 0 : (2 * before * after) / (before + after);
  });
  return points
    .map(([x, y], i) => {
      const from = points[i - 1];
      if (!from) return `M${round(x)},${round(y)}`;
      const k = (x - from[0]) / 3;
      return `C${round(from[0] + k)},${round(from[1] + (lean[i - 1] ?? 0) * k)} ${round(x - k)},${round(y - (lean[i] ?? 0) * k)} ${round(x)},${round(y)}`;
    })
    .join("");
}

type Curve = Series & { points: Point[] };
let drawn = 0;
export function lines(
  W: number,
  p: { y: Scale; x: Scale; curves: Curve[]; title: (x: number) => string; dots?: boolean; area?: number; ends?: boolean; means?: number[] },
) {
  const h = 370;
  const low = h - 56;
  const right = p.ends && !narrow(W) ? 104 : 10;
  const { left, y, grid } = rise(W, right, p.y, narrow(W) ? 30 : 14, low);
  const x = (v: number) => left + 8 + ((v - p.x.min) / (p.x.max - p.x.min)) * (W - left - right - 16);
  let out = grid;
  for (const v of ticks(p.x)) out += `<path d="M${round(x(v))},${low}v5" stroke="${MUTED}"/>${text(x(v), low + 20, p.x.fmt(v))}`;
  out += text(W - right, low + 42, p.x.label, { at: "end" });
  const placed = p.curves.map((c) => ({ ...c, at: c.points.map(([a, b]): Point => [x(a), y(b)]) }));
  for (const c of p.area ? placed : []) {
    const id = `fade${drawn++}`;
    out += `${fade(id, c.color, p.area ?? 0)}<path class="late" d="${smooth(c.at)}V${round(y(p.y.min))}H${round(c.at[0]?.[0] ?? 0)}Z" fill="url(#${id})"/>`;
  }
  p.means?.forEach((m, i) => {
    out += `<path class="late" d="M${round(x(m))},${round(y(p.y.max))}V${low}" stroke="${p.curves[i]?.color}" stroke-width="1.2" stroke-dasharray="2 4"/>`;
  });
  for (const c of placed) {
    out += `<path class="line" pathLength="1" d="${smooth(c.at)}" fill="none" stroke="${c.color}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>`;
    if (p.dots) for (const [a, b] of c.at) out += `<circle class="late" cx="${round(a)}" cy="${round(b)}" r="4.5" fill="${c.color}" stroke="#fff" stroke-width="2"/>`;
  }
  if (right > 10) {
    // names at the right end, pushed up where two curves end at the same height
    let free = Infinity;
    for (const c of placed.toReversed().toSorted((a, b) => (b.at.at(-1)?.[1] ?? 0) - (a.at.at(-1)?.[1] ?? 0))) {
      free = Math.min(free - 16, c.at.at(-1)?.[1] ?? 0);
      out += text(W - right + 8, free + 4, c.name, { at: "start", fill: INK, late: true });
    }
  }
  const all = p.curves[0]?.points ?? [];
  const band = (x(p.x.max) - x(p.x.min)) / Math.max(1, all.length - 1);
  all.forEach(([v], i) => {
    const rows = p.curves.map((c): [string, string] => [c.name, p.y.fmt(c.points[i]?.[1] ?? 0)]);
    out += `<g class="hit"${tip(p.title(v), rows)}><rect x="${round(x(v) - band / 2)}" y="0" width="${round(band)}" height="${low}"/><path d="M${round(x(v))},${round(y(p.y.max))}V${low}"/></g>`;
  });
  return svg(W, h, out, p.y.label);
}

/** two dots for every case, joined, so that the eye reads the change */
export function pairs(W: number, p: { y: Scale; x: string; series: [Series, Series]; cases: { label: string; values: [number, number] }[] }) {
  const h = 370;
  const low = h - 34;
  const { left, y, grid } = rise(W, 0, p.y, narrow(W) ? 30 : 14, low);
  const slot = (W - left) / p.cases.length;
  let out = grid + text(W, low + 24, p.x, { at: "end" });
  p.cases.forEach((c, i) => {
    const x = round(left + slot * (i + 0.5));
    const rows = p.series.map((s, k): [string, string] => [s.name, (c.values[k] ?? 0).toLocaleString("en-US")]);
    out += `<path class="late" d="M${x},${round(y(c.values[0]))}V${round(y(c.values[1]))}" stroke="${SKY}" stroke-width="3" stroke-linecap="round" opacity=".6"/>`;
    p.series.forEach((s, k) => {
      out += `<circle class="late" cx="${x}" cy="${round(y(c.values[k] ?? 0))}" r="${narrow(W) ? 4 : 5}" fill="${s.color}" stroke="#fff" stroke-width="1.5"/>`;
    });
    out += `<g class="hit"${tip(c.label, rows)}><rect x="${round(x - slot / 2)}" y="0" width="${round(slot)}" height="${low}"/></g>`;
  });
  return svg(W, h, out, p.y.label);
}

/** counts in words: a long label, a bar out of the whole, and "n of N" */
export function counts(W: number, p: { label: string; rows: { label: string; n: number; of: number; color: string }[] }) {
  const small = narrow(W);
  const left = small ? 0 : 250;
  const step = small ? 50 : 36;
  const room = W - left - 84;
  let out = "";
  p.rows.forEach((r, i) => {
    const y = i * step + (small ? 22 : 8);
    const long = (r.n / r.of) * room;
    out += small ? text(0, y - 8, r.label, { at: "start", fill: INK, size: 13 }) : text(0, y + 12, r.label, { at: "start", fill: INK, size: 14 });
    out += `<rect x="${left}" y="${y}" width="${round(room)}" height="16" rx="8" fill="#eef7fb"/>`;
    if (r.n) out += bar(left, y, long, 16, r.color, tip(r.label, [["count", `${r.n} of ${r.of}`]]), "right");
    out += text(left + room + 12, y + 12.5, `${r.n} of ${r.of}`, { at: "start", fill: INK, late: true });
  });
  return svg(W, p.rows.length * step + 4, out, p.label);
}

/** how one merge is made */
export function steps(W: number, p: { task: string[]; prompts: { title: string; text: string }[]; group: string; join: string[]; end: string[] }) {
  const small = narrow(W);
  const mid = W / 2;
  const box = (x: number, y: number, w: number, [title = "", ...rest]: string[], key = false) => {
    const body = rest.flatMap((s) => wrap(s, Math.floor((w - 28) / 6)));
    const h = 36 + body.length * 16 + (body.length ? 2 : 0);
    const draw =
      `<rect x="${round(x)}" y="${y}" width="${round(w)}" height="${h}" fill="#fff" stroke="${key ? DEEP : HAIR}" stroke-width="${key ? 1.4 : 1}"/>` +
      text(x + 14, y + 23, title, { at: "start", fill: INK, size: 14 }) +
      body.map((s, i) => text(x + 14, y + 43 + i * 16, s, { at: "start" })).join("");
    return { draw, h };
  };
  const arrow = (y: number) => `<path d="M${mid},${y}v22m-4,-6l4,6l4,-6" stroke="${MUTED}" stroke-width="1.2" fill="none"/>`;
  const wide = small ? W - 40 : 320;
  const gap = small ? 10 : 20;
  const edge = small ? 10 : 24;

  const task = box(mid - wide / 2, 1, wide, p.task, true);
  let y = 1 + task.h;
  let out = task.draw + arrow(y);
  y += 24;
  const half = (W - 2 * edge - gap) / 2;
  const [a, b] = p.prompts.map((q, i) => box(edge + i * (half + gap), y + 40, half, [q.title, q.text]));
  const tall = Math.max(a?.h ?? 0, b?.h ?? 0);
  out += `<rect x=".5" y="${y}" width="${W - 1}" height="${tall + 40 + edge}" fill="none" stroke="${MUTED}" stroke-dasharray="3 3"/>`;
  out += text(edge, y + 25, p.group, { at: "start", fill: INK, size: 14 }) + (a?.draw ?? "") + (b?.draw ?? "");
  y += tall + 40 + edge;
  for (const [part, key] of [[p.join, false], [p.end, true]] as const) {
    const b = box(mid - wide / 2, y + 24, wide, part, key);
    out += arrow(y) + b.draw;
    y += 24 + b.h;
  }
  return svg(W, y + 1, out, "One task, two prompts, programs cut in two and joined, then every test");
}
