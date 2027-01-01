import { CHARTS, type Chart } from "./charts";
import { inkBrain } from "./ink";

const all = <T extends Element>(what: string, from: ParentNode = document) => [...from.querySelectorAll<T>(what)];
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;

/** run once for each element, when it comes into view */
function onSight(elements: Element[], run: (e: Element) => void) {
  const seen = new IntersectionObserver(
    (entries) => {
      for (const { isIntersecting, target } of entries) {
        if (!isIntersecting) continue;
        seen.unobserve(target);
        run(target);
      }
    },
    { rootMargin: "0px 0px -15% 0px" },
  );
  for (const e of elements) seen.observe(e);
}

// the page comes with every first view drawn at 774 pixels. draw again for other widths and other tabs.
const charts: Record<string, Chart> = CHARTS;
for (const figure of all<HTMLElement>("[data-chart]")) {
  const views = Object.values(charts[figure.dataset.chart ?? ""]?.views ?? {});
  const plot = figure.querySelector<HTMLElement>(".plot");
  if (!plot) continue;
  let view = 0;
  let width = 774;
  const draw = () => {
    plot.innerHTML = views[view]?.(width) ?? "";
  };
  new ResizeObserver(() => {
    const now = Math.round(plot.clientWidth);
    if (!now || now === width) return;
    width = now;
    draw();
  }).observe(plot);
  const tabs = all<HTMLButtonElement>(".tabs button", figure);
  tabs.forEach((tab, i) => {
    tab.addEventListener("click", () => {
      view = i;
      for (const t of tabs) t.setAttribute("aria-pressed", String(t === tab));
      plot.classList.add("wait");
      draw();
      plot.getBoundingClientRect(); // the browser has to see the start before the end
      plot.classList.remove("wait");
    });
  });
  if (!calm) plot.classList.add("wait");
}
onSight(all(".plot.wait"), (plot) => plot.classList.remove("wait"));
addEventListener("beforeprint", () => {
  for (const plot of all(".plot.wait")) plot.classList.remove("wait");
});

const tip = document.createElement("div");
tip.className = "tip";
document.body.append(tip);
addEventListener("pointermove", show, { passive: true });
addEventListener("pointerdown", show, { passive: true });
addEventListener("scroll", () => tip.classList.remove("on"), { passive: true });
let shown: Element | null = null;
function show(e: PointerEvent) {
  const mark = e.target instanceof Element ? e.target.closest<SVGElement>("[data-tip]") : null;
  tip.classList.toggle("on", mark !== null);
  if (!mark) return;
  if (mark !== shown) {
    shown = mark;
    const [title = "", ...rows] = (mark.dataset.tip ?? "").split("\n");
    tip.replaceChildren(
      title,
      ...rows.map((row) => {
        const line = document.createElement("p");
        for (const part of row.split("\t")) line.append(Object.assign(document.createElement("span"), { textContent: part }));
        return line;
      }),
    );
  }
  const x = Math.min(e.clientX + 16, innerWidth - tip.offsetWidth - 12);
  const y = e.clientY + 16 + tip.offsetHeight > innerHeight ? e.clientY - tip.offsetHeight - 12 : e.clientY + 16;
  tip.style.translate = `${Math.max(8, x)}px ${y}px`;
}

onSight(all("canvas"), (canvas) => {
  if (!(canvas instanceof HTMLCanvasElement)) return;
  inkBrain(canvas, { grow: false });
  canvas.classList.add("on");
});

// the opening is plain white. the light comes on with the article, and the menu follows the reader.
const article = document.querySelector("article");
const menu = all<HTMLAnchorElement>(".rail nav a");
function follow() {
  const line = innerHeight * 0.4;
  document.body.classList.toggle("reading", (article?.getBoundingClientRect().top ?? Infinity) < line);
  const here = menu.findLast((a) => (document.querySelector(a.hash)?.getBoundingClientRect().top ?? Infinity) < line);
  for (const a of menu) {
    if (a === here) a.setAttribute("aria-current", "true");
    else a.removeAttribute("aria-current");
  }
}
addEventListener("scroll", follow, { passive: true });
addEventListener("resize", follow, { passive: true });
follow();

for (const button of all<HTMLButtonElement>("[data-copy]")) {
  button.addEventListener("click", async () => {
    await navigator.clipboard.writeText(button.parentElement?.querySelector("pre")?.innerText ?? "");
    button.textContent = "Copied";
    setTimeout(() => {
      button.textContent = "Copy";
    }, 1500);
  });
}
