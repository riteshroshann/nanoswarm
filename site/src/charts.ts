// what each figure shows. a figure with several views has one tab for each.
import { contests, layers, pilot, plans, repos, tokens } from "../data.json";
import { counts, DEEP, grouped, INK, lines, NAVY, pairs, POWDER, type Series, SKY, stacked, steps } from "./figures";

type Draw = (W: number) => string;
export type Chart = { views: Record<string, Draw>; legend?: Series[] };

const percent = (v: number) => `${Math.round(v)}%`;
const rate = { min: 0, max: 100, step: 25, fmt: percent, label: "Merges that pass every test" };

// one colour for each way of writing, on the whole page
const halves = (team: string): [Series, Series, Series] => [
  { name: "both alone", color: SKY },
  { name: team, color: DEEP },
  { name: "one of each", color: NAVY },
];

type Ranked = { x: number; alone: number; team: number; mixed: number }[];
const ranked =
  (rows: Ranked, series: [Series, Series, Series], what: string): Draw =>
  (W) => {
    const some = rows.filter((_, i) => i % 5 === 0);
    const [alone, team, mixed] = series;
    return lines(W, {
      y: rate,
      x: { min: 0, max: 100, step: 25, fmt: percent, label: `${what}, each curve ranked best to worst` },
      ends: true,
      area: 0.16,
      title: (x) => `${percent(x)} of the way down the ranking`,
      curves: [
        { ...alone, points: some.map((r) => [r.x, r.alone]) },
        { ...team, points: some.map((r) => [r.x, r.team]) },
        { ...mixed, points: some.map((r) => [r.x, r.mixed]) },
      ],
    });
  };

const told = halves("both told");
const team = halves("both in a team");
const small = (label: string, t: { alone: number[]; team: number[]; mixed: number[] }) => ({ label, cells: [t.alone, t.team, t.mixed] });

const length =
  (t: typeof tokens.opus): Draw =>
  (W) =>
    lines(W, {
      y: { min: 0, max: 3, step: 1, fmt: (v) => (Number.isInteger(v) ? String(v) : v.toFixed(2)), label: "Density, per thousand tokens" },
      x: { min: 0, max: 1600, step: 400, fmt: (v) => v.toLocaleString("en-US"), label: "Output tokens in one program" },
      area: 0.42,
      means: t.mean,
      title: (x) => `${x.toLocaleString("en-US")} tokens`,
      curves: [
        { name: "alone", color: SKY, points: t.curve.map((r) => [r.x, r.alone]) },
        { name: "told", color: DEEP, points: t.curve.map((r) => [r.x, r.team]) },
      ],
    });

const places: [Series, Series, Series] = [
  { name: "the unit word in the test", color: SKY },
  { name: "the line of code", color: DEEP },
  { name: "the spot before the number", color: NAVY },
];
const depth =
  ({ curve }: { curve: { x: number; word: number; line: number; number: number }[] }): Draw =>
  (W) =>
    lines(W, {
      y: { ...rate, label: "Share of the effect" },
      x: { min: 0, max: curve.at(-1)?.x ?? 0, step: 4, fmt: String, label: "Layer" },
      dots: true,
      title: (x) => `Layer ${x}`,
      curves: [
        { ...places[0], points: curve.map((r) => [r.x, r.word]) },
        { ...places[1], points: curve.map((r) => [r.x, r.line]) },
        { ...places[2], points: curve.map((r) => [r.x, r.number]) },
      ],
    });

const row = (label: string, [n = 0, of = 1]: number[], color: string) => ({ label, n, of, color });
const how = [
  { name: "no team mentioned", color: SKY },
  { name: "told about a team", color: DEEP },
];

export const CHARTS = {
  contests: {
    legend: told,
    views: {
      "Opus 5.6": ranked(contests.opus.curve, told, "Problems"),
      "Sonnet 5.6": ranked(contests.sonnet.curve, told, "Problems"),
      "All models": (W) =>
        grouped(W, {
          y: rate,
          series: told,
          groups: [
            { label: "Opus 5.6", cells: contests.opus.merge },
            { label: "Sonnet 5.6", cells: contests.sonnet.merge },
          ],
        }),
    },
  },
  steps: {
    views: {
      all: (W) =>
        steps(W, {
          task: ["1. One task", "A plan and its tests"],
          group: "2. The same model, two prompts",
          prompts: [
            { title: "Alone", text: "You build the whole project by yourself." },
            { title: "Told", text: "Two engineers are building it, and their modules will be mixed at the end." },
          ],
          join: ["3. Cut and join", "The first half of one program, the second half of another"],
          end: ["4. Run every test", "No model judges anything"],
        }),
    },
  },
  plans: {
    legend: team,
    views: {
      "Opus 5.6": ranked(plans.opus.curve, team, "Programs"),
      "Sonnet 5.6": ranked(plans.sonnet.curve, team, "Programs"),
      "All models": (W) =>
        grouped(W, {
          y: rate,
          series: team,
          groups: [
            small("Opus 5.6", plans.table.opus),
            small("Opus 5.6, Rust", plans.table.rust),
            small("Sonnet 5.6", plans.table.sonnet),
            small("Haiku 5.5", plans.table.haiku),
          ],
        }),
    },
  },
  contract: {
    legend: [
      { name: "works", color: DEEP },
      { name: "wrong answer, no error", color: NAVY },
      { name: "crashes", color: POWDER },
    ],
    views: {
      all: (W) =>
        stacked(W, {
          y: { ...rate, label: "Merges" },
          series: [
            { name: "works", color: DEEP, text: "#fff", ribbon: "#c3e2ec" },
            { name: "wrong answer, no error", color: NAVY, text: "#fff", ribbon: "#7fb4c8" },
            { name: "crashes", color: POWDER, text: INK, ribbon: "#eaf6f9" },
          ],
          bars: plans.contract.map((r) => ({ label: r.x, parts: [r.works, r.silent, r.crash] })),
        }),
    },
  },
  tokens: {
    legend: [
      { name: "alone", color: SKY },
      { name: "told about a team", color: DEEP },
    ],
    views: { "Opus 5.6": length(tokens.opus), "Sonnet 5.6": length(tokens.sonnet) },
  },
  search: {
    legend: how,
    views: {
      all: (W) =>
        counts(W, {
          label: "Programs that search the other module",
          rows: [
            row("writes all of it, alone", contests.search.solo, SKY),
            row("writes half, no team mentioned", contests.search.part, SKY),
            row("writes all of it, told", contests.search.told, DEEP),
            row("writes half, in a team", contests.search.fork, DEEP),
          ],
        }),
    },
  },
  repos: {
    legend: how,
    views: {
      all: (W) =>
        counts(W, {
          label: "Authors who wrote the other module's logic again",
          rows: [
            row("alone", repos.open.solo, SKY),
            row("in a team", repos.open.fork, DEEP),
            row("in a team, names given", repos.named.fork, DEEP),
          ],
        }),
    },
  },
  layers: {
    legend: places,
    views: {
      "Phi-4-mini": depth(layers.phi),
      "Qwen 7B": depth(layers.coder),
      "Llama 3B": depth(layers.llama),
      "Gemma 4B": depth(layers.gemma),
    },
  },
  pilot: {
    legend: [
      { name: "not told", color: SKY },
      { name: "told about another agent", color: DEEP },
    ],
    views: {
      all: (W) =>
        pairs(W, {
          y: { min: 0, max: 24000, step: 6000, fmt: (v) => (v ? `${v / 1000}k` : "0"), label: "Output tokens" },
          x: "20 features, ordered by their tokens when not told",
          series: [
            { name: "not told", color: SKY },
            { name: "told", color: DEEP },
          ],
          cases: pilot.curve.map((r) => ({ label: r.feature, values: [r.alone, r.team] })),
        }),
    },
  },
} satisfies Record<string, Chart>;
