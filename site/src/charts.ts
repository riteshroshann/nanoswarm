// what each figure shows. a figure with several views has one tab for each.
import { contests, layers, pilot, plans, repos, tokens } from "../data.json";
import { AMBER, counts, grouped, INK, lines, PALE, pairs, type Series, stacked, steps, YELLOW } from "./figures";

type Draw = (W: number) => string;
export type Chart = { views: Record<string, Draw>; legend?: Series[] };

const percent = (v: number) => `${Math.round(v)}%`;
const rate = { min: 0, max: 100, step: 25, fmt: percent, label: "Merges that pass every test" };

// one colour for each way of writing, on the whole page
const halves = (team: string): [Series, Series, Series] => [
  { name: "both alone", color: YELLOW },
  { name: team, color: AMBER },
  { name: "one of each", color: INK, bare: true },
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
        { name: "alone", color: YELLOW, points: t.curve.map((r) => [r.x, r.alone]) },
        { name: "told", color: AMBER, points: t.curve.map((r) => [r.x, r.team]) },
      ],
    });

const places: [Series, Series, Series] = [
  { name: "the unit word in the test", color: YELLOW },
  { name: "the line of code", color: AMBER },
  { name: "the spot before the number", color: INK },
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
  { name: "no team mentioned", color: YELLOW },
  { name: "told about a team", color: AMBER },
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
      all: (W) => {
        const [alone = "", told = "", mixed = ""] = contests.opus.merge.map(([mean = 0]) => percent(mean));
        return steps(W, {
          label: "One task goes to one model under two prompts. Every program is cut in two and the halves are joined in three ways.",
          heads: ["One task", "Two prompts", "Cut and join", "Pass every test"],
          task: "plan and tests",
          prompts: [
            { name: "Alone", text: "You build the whole project by yourself.", color: YELLOW },
            { name: "Told", text: "Two engineers are building it, and their modules will be mixed at the end.", color: AMBER },
          ],
          merges: [
            { name: "both alone", rate: alone, halves: [YELLOW, YELLOW] },
            { name: "one of each", rate: mixed, halves: [YELLOW, AMBER] },
            { name: "both told", rate: told, halves: [AMBER, AMBER] },
          ],
        });
      },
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
      { name: "works", color: YELLOW },
      { name: "wrong answer, no error", color: INK },
      { name: "crashes", color: PALE },
    ],
    views: {
      all: (W) =>
        stacked(W, {
          y: { ...rate, label: "Merges" },
          series: [
            { name: "works", color: YELLOW, text: INK, ribbon: "#fdeebb" },
            { name: "wrong answer, no error", color: INK, text: "#fff", ribbon: "#b4b4b9" },
            { name: "crashes", color: PALE, text: INK, ribbon: "#f6f6f7" },
          ],
          bars: plans.contract.map((r) => ({ label: r.x, parts: [r.works, r.silent, r.crash] })),
        }),
    },
  },
  tokens: {
    legend: [
      { name: "alone", color: YELLOW },
      { name: "told about a team", color: AMBER },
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
            row("writes all of it, alone", contests.search.solo, YELLOW),
            row("writes half, no team mentioned", contests.search.part, YELLOW),
            row("writes all of it, told", contests.search.told, AMBER),
            row("writes half, in a team", contests.search.fork, AMBER),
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
            row("alone", repos.open.solo, YELLOW),
            row("in a team", repos.open.fork, AMBER),
            row("in a team, names given", repos.named.fork, AMBER),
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
      { name: "not told", color: YELLOW },
      { name: "told about another agent", color: AMBER },
    ],
    views: {
      all: (W) =>
        pairs(W, {
          y: { min: 0, max: 24000, step: 6000, fmt: (v) => (v ? `${v / 1000}k` : "0"), label: "Output tokens" },
          x: "20 features, ordered by their tokens when not told",
          series: [
            { name: "not told", color: YELLOW },
            { name: "told", color: AMBER },
          ],
          cases: pilot.curve.map((r) => ({ label: r.feature, values: [r.alone, r.team] })),
        }),
    },
  },
} satisfies Record<string, Chart>;
