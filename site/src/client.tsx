import { createRoot } from "react-dom/client";
import { CHARTS } from "./charts";

// a chart starts when it comes into view, so that its curve is drawn in front of the reader
const seen = new IntersectionObserver(
  (entries) => {
    for (const { isIntersecting, target } of entries) {
      const Chart = CHARTS[(target as HTMLElement).dataset.chart ?? ""];
      if (!isIntersecting || !Chart) continue;
      seen.unobserve(target);
      createRoot(target).render(<Chart />);
    }
  },
  { rootMargin: "0px 0px -12% 0px" },
);
for (const box of document.querySelectorAll("[data-chart]")) seen.observe(box);

for (const button of document.querySelectorAll<HTMLButtonElement>("[data-copy]")) {
  button.addEventListener("click", async () => {
    const text = button.parentElement?.querySelector("pre")?.innerText ?? "";
    await navigator.clipboard.writeText(text);
    button.textContent = "Copied";
    setTimeout(() => {
      button.textContent = "Copy";
    }, 1500);
  });
}

// the contents list follows the reader
const links = new Map([...document.querySelectorAll<HTMLAnchorElement>(".toc a")].map((a) => [a.hash.slice(1), a]));
const here = new IntersectionObserver(
  (entries) => {
    for (const { isIntersecting, target } of entries) {
      if (!isIntersecting) continue;
      for (const a of links.values()) a.removeAttribute("aria-current");
      links.get(target.id)?.setAttribute("aria-current", "true");
    }
  },
  { rootMargin: "-10% 0px -80% 0px" },
);
for (const section of document.querySelectorAll("main section[id]")) here.observe(section);
