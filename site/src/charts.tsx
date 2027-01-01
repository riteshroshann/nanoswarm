// the charts. page.tsx leaves an empty box for each one and client.tsx fills it in.
import { type ReactNode, useId, useState } from "react";
import {
  Area,
  Bar,
  BarChart,
  CartesianGrid,
  ComposedChart,
  LabelList,
  Line,
  ReferenceLine,
  ResponsiveContainer,
  Text,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import data from "../data.json";

const INK = "#111111";
const BLUE = "#2563eb";
const RED = "#e5432d";
const GREY = "#6b6b6b";
const HAIR = "#ececec";

type Row = Record<string, number | string>;
type Series = { key: string; name: string; mean?: string; color: string; fill?: boolean; dots?: boolean };

const still = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
const narrow = () => matchMedia("(max-width: 640px)").matches;
const tick = { fill: GREY, fontSize: 12, fontFamily: "monospace" };

function Legend({ series }: { series: Series[] }) {
  return (
    <ul className="legend">
      {series.map((s) => (
        <li key={s.key}>
          <svg width="22" height="8" aria-hidden="true">
            <line x1="1" y1="4" x2="21" y2="4" stroke={s.color} strokeWidth="3" strokeLinecap="round" />
          </svg>
          {s.mean ? `${s.name}, ${s.mean}` : s.name}
        </li>
      ))}
    </ul>
  );
}

function Tabs<T extends string>(p: { names: Record<T, string>; on: T; pick: (t: T) => void; label: string }) {
  return (
    <div className="tabs" role="group" aria-label={p.label}>
      {(Object.keys(p.names) as T[]).map((t) => (
        <button key={t} type="button" aria-pressed={t === p.on} onClick={() => p.pick(t)}>
          {p.names[t]}
        </button>
      ))}
    </div>
  );
}

// the first and the last name of a category axis stay inside the plot
function EndsIn(p: { x: number | string; y: number | string; index: number; visibleTicksCount: number; payload: { value: string } }) {
  const anchor = p.index === 0 ? "start" : p.index === p.visibleTicksCount - 1 ? "end" : "middle";
  return (
    <text x={p.x} y={Number(p.y) + 9} textAnchor={anchor} {...tick}>
      {p.payload.value}
    </text>
  );
}

type Tip = {
  active?: boolean;
  label?: number | string;
  payload?: ReadonlyArray<{ dataKey?: unknown; value?: unknown; payload?: Row }>;
};

function Curves(p: {
  rows: Row[];
  series: Series[];
  title: (x: number | string | undefined, row: Row | undefined) => string;
  value: (v: number) => string;
  x: { label: string; ticks?: number[]; format?: (v: number) => string; category?: boolean };
  y: { label: string; domain: [number, number | "auto"]; ticks?: number[]; format?: (v: number) => string };
  stacked?: boolean;
  marks?: { x: number; color: string }[];
  height?: number;
}) {
  const move = !still();
  const id = useId();
  const tip = ({ active, label, payload }: Tip): ReactNode => {
    if (!active || !payload?.length) return null;
    const row = payload[0]?.payload;
    return (
      <div className="tip">
        <p>{p.title(label, row)}</p>
        {p.series.map((s) => (
          <p key={s.key}>
            <i style={{ background: s.color }} />
            {s.name}
            <b>{p.value(Number(row?.[s.key]))}</b>
          </p>
        ))}
      </div>
    );
  };
  return (
    <>
      <Legend series={p.series} />
      <p className="axis">{p.y.label}</p>
      <ResponsiveContainer width="100%" height={p.height ?? (narrow() ? 260 : 420)}>
        <ComposedChart data={p.rows} margin={{ top: 10, right: 14, bottom: 4, left: 0 }}>
          <defs>
            {p.series.map((s) => (
              <linearGradient key={s.key} id={`${id}${s.key}`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor={s.color} stopOpacity={0.24} />
                <stop offset="100%" stopColor={s.color} stopOpacity={0} />
              </linearGradient>
            ))}
          </defs>
          <CartesianGrid vertical={false} stroke={HAIR} syncWithTicks />
          <XAxis
            dataKey="x"
            type={p.x.category ? "category" : "number"}
            domain={["dataMin", "dataMax"]}
            ticks={p.x.ticks}
            tickFormatter={p.x.format}
            tickLine={false}
            axisLine={{ stroke: "#cfcfcf" }}
            tick={p.x.category ? EndsIn : tick}
            tickMargin={10}
                        interval={p.x.category ? 0 : "preserveStartEnd"}
          />
          <YAxis
            domain={p.y.domain}
            ticks={p.y.ticks}
            tickFormatter={p.y.format}
            tickLine={false}
            axisLine={false}
            tick={tick}
            width={48}
          />
          <Tooltip content={tip} cursor={{ stroke: "#bdbdbd", strokeWidth: 1 }} isAnimationActive={false} />
          {p.marks?.map((m) => (
            <ReferenceLine key={m.color} x={m.x} stroke={m.color} strokeDasharray="2 5" strokeLinecap="round" />
          ))}
          {p.series
            .filter((s) => s.fill || p.stacked)
            .map((s) => (
              <Area
                key={`area ${s.key}`}
                dataKey={s.key}
                type={p.stacked ? "bumpX" : "monotone"}
                stackId={p.stacked ? "all" : undefined}
                stroke={p.stacked && s.fill ? s.color : "none"}
                strokeWidth={3}
                fill={p.stacked && !s.fill ? s.color : `url(#${id}${s.key})`}
                fillOpacity={p.stacked && !s.fill ? (s.key === "crash" ? 0.45 : 0.85) : 1}
                activeDot={false}
                isAnimationActive={move}
                animationDuration={1100}
              />
            ))}
          {!p.stacked &&
            p.series.map((s) => (
              <Line
                key={s.key}
                dataKey={s.key}
                type="monotone"
                stroke={s.color}
                strokeWidth={3}
                strokeLinecap="round"
                strokeLinejoin="round"
                dot={s.dots ? { r: 3.5, fill: s.color, stroke: "#fff", strokeWidth: 1.5 } : false}
                activeDot={{ r: 6, fill: s.color, stroke: "#fff", strokeWidth: 3 }}
                isAnimationActive={move}
                animationDuration={1100}
                animationEasing="ease-in-out"
              />
            ))}
        </ComposedChart>
      </ResponsiveContainer>
      <p className="axis below">{p.x.label}</p>
    </>
  );
}

const percent = (v: number) => `${Math.round(v)}%`;
const quarters = [0, 25, 50, 75, 100];
const merges = (mean: number[], team: string): Series[] => [
  { key: "alone", name: "both alone", mean: percent(mean[0] ?? 0), color: INK },
  { key: "team", name: team, mean: percent(mean[1] ?? 0), color: BLUE },
  { key: "mixed", name: "one of each", mean: percent(mean[2] ?? 0), color: RED, fill: true },
];
const CLAUDE = { opus: "Opus 5.6", sonnet: "Sonnet 5.6" };

function Ranked({ from, what }: { from: "contests" | "plans"; what: string }) {
  const [model, pick] = useState<"opus" | "sonnet">("opus");
  return (
    <>
      <Tabs names={CLAUDE} on={model} pick={pick} label="Model" />
      <Curves
        key={model}
        rows={data[from][model].curve}
        series={merges(data[from][model].merge, from === "contests" ? "both told" : "both in a team")}
        title={(x) => `${percent(Number(x))} of the way down the ranking`}
        value={percent}
        x={{ label: `${what}, each curve ranked best to worst`, ticks: quarters, format: percent }}
        y={{ label: "merges that pass every test", domain: [0, 100], ticks: quarters, format: percent }}
      />
    </>
  );
}

function Contract() {
  return (
    <Curves
      stacked
      rows={data.plans.contract}
      series={[
        { key: "works", name: "works", color: BLUE, fill: true },
        { key: "silent", name: "wrong answer, no error", color: RED },
        { key: "crash", name: "crashes", color: "#dcdcdc" },
      ]}
      title={(x) => `shared: ${x}`}
      value={(v) => `${v.toFixed(v % 1 ? 1 : 0)}%`}
      x={{ label: "what the eight agents share before they start", category: true }}
      y={{ label: "merges", domain: [0, 100], ticks: quarters, format: percent }}
    />
  );
}

function Tokens() {
  const [model, pick] = useState<"opus" | "sonnet">("opus");
  const t = data.tokens[model];
  return (
    <>
      <Tabs names={CLAUDE} on={model} pick={pick} label="Model" />
      <Curves
        key={model}
        rows={t.curve}
        series={[
          { key: "alone", name: "alone", mean: `mean ${Math.round(t.mean[0] ?? 0)}`, color: INK, fill: true },
          { key: "team", name: "told about a team", mean: `mean ${Math.round(t.mean[1] ?? 0)}`, color: BLUE, fill: true },
        ]}
        marks={[
          { x: t.mean[0] ?? 0, color: INK },
          { x: t.mean[1] ?? 0, color: BLUE },
        ]}
        title={(x) => `${x} tokens`}
        value={(v) => v.toFixed(2)}
        x={{ label: "output tokens in one program", ticks: [0, 400, 800, 1200, 1600] }}
        y={{ label: "density, per thousand tokens", domain: [0, 3], ticks: [0, 1, 2, 3] }}
      />
    </>
  );
}

const OPEN = { coder: "Qwen 7B", llama: "Llama 3B", phi: "Phi-4-mini", gemma: "Gemma 4B" };

function Layers() {
  const [model, pick] = useState<keyof typeof OPEN>("phi");
  const rows = data.layers[model].curve;
  return (
    <>
      <Tabs names={OPEN} on={model} pick={pick} label="Open model" />
      <Curves
        key={model}
        rows={rows}
        series={[
          { key: "word", name: "the unit word in the test", color: INK, dots: true },
          { key: "line", name: "the line of code", color: RED, dots: true },
          { key: "number", name: "the spot before the number", color: BLUE, dots: true },
        ]}
        title={(x) => `layer ${x}`}
        value={percent}
        x={{ label: "layer", ticks: rows.map((r) => r.x) }}
        y={{ label: "share of the effect that sits there", domain: [-5, 105], ticks: quarters, format: percent }}
      />
    </>
  );
}

function Pilot() {
  return (
    <Curves
      rows={data.pilot.curve}
      series={[
        { key: "alone", name: "not told", color: INK, dots: true },
        { key: "team", name: "told about another agent", color: BLUE, dots: true },
      ]}
      title={(_, row) => String(row?.feature ?? "")}
      value={(v) => v.toLocaleString("en-US")}
      x={{ label: "20 features, ordered by their tokens when not told", ticks: [1, 5, 10, 15, 20] }}
      y={{ label: "output tokens", domain: [0, 24000], ticks: [0, 6000, 12000, 18000, 24000], format: (v) => (v ? `${v / 1000}k` : "0") }}
    />
  );
}

type Count = { name: string; n: number; of: number; color: string };

function Counts({ rows }: { rows: Count[] }) {
  const shown = rows.map((r) => ({ ...r, share: (100 * r.n) / r.of, text: `${r.n} of ${r.of}` }));
  return (
    <ResponsiveContainer width="100%" height={rows.length * 58 + 8}>
      <BarChart data={shown} layout="vertical" margin={{ top: 0, right: 96, bottom: 0, left: 0 }} barSize={14}>
        <XAxis type="number" domain={[0, 100]} hide />
        <YAxis
          type="category"
          dataKey="name"
          width={narrow() ? 130 : 290}
          tickLine={false}
          axisLine={{ stroke: "#cfcfcf" }}
          tick={({ y, payload }: { y: number | string; payload: { value: string } }) => (
            <Text x={0} y={Number(y)} width={narrow() ? 120 : 280} verticalAnchor="middle" {...tick} fill={INK} fontSize={narrow() ? 12 : 14}>
              {payload.value}
            </Text>
          )}
        />
        <Bar
          dataKey="share"
          radius={[0, 7, 7, 0]}
          isAnimationActive={!still()}
          animationDuration={1100}
          shape={(b: { x?: number; y?: number; width?: number; height?: number; payload?: Count }) => {
            const { x = 0, y = 0, width = 0, height = 0 } = b;
            if (width < 1) return <g />;
            const r = Math.min(7, width);
            const d = `M${x},${y}h${width - r}a${r},${r} 0 0 1 0,${height}h${r - width}z`;
            return <path d={d} fill={b.payload?.color} />;
          }}
        >
          <LabelList dataKey="text" position="right" offset={10} fill={INK} fontSize={14} fontFamily="monospace" />
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}

const { search } = data.contests;
const { open, named } = data.repos;
const count = (name: string, pair: number[], color: string): Count => ({ name, n: pair[0] ?? 0, of: pair[1] ?? 1, color });

export const CHARTS: Record<string, () => ReactNode> = {
  contests: () => <Ranked from="contests" what="problems" />,
  plans: () => <Ranked from="plans" what="programs" />,
  contract: Contract,
  tokens: Tokens,
  layers: Layers,
  pilot: Pilot,
  search: () => (
    <Counts
      rows={[
        count("writes all of it, alone", search.solo, INK),
        count("writes half, no team mentioned", search.part, INK),
        count("writes all of it, told", search.told, BLUE),
        count("writes half, in a team", search.fork, BLUE),
      ]}
    />
  ),
  repos: () => (
    <Counts
      rows={[
        count("alone", open.solo, INK),
        count("in a team", open.fork, BLUE),
        count("in a team, names given", named.fork, BLUE),
      ]}
    />
  ),
};
