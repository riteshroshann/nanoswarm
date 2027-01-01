import type { ReactNode } from "react";
import data from "../data.json";

export const SITE = "https://riteshroshann.github.io/nanoswarm/";
export const TITLE = "nanoswarm: do coding agents change in a team?";
export const ABOUT =
  "A benchmark of coding agents alone and in a team. Both pass their own tests. Join one half of each, and for Claude Opus 5.6 about 6% of the merges work.";
const REPO = "https://github.com/riteshroshann/nanoswarm";
const FILE = `${REPO}/blob/main/`;
const DIR = `${REPO}/tree/main/`;
const PILOT = "cooperbench-told-pilot/";

const A = ({ to, children }: { to: string; children: ReactNode }) => <a href={to}>{children}</a>;
const File = ({ path, children }: { path: string; children?: ReactNode }) => (
  <a href={(path.endsWith("/") ? DIR : FILE) + path}>{children ?? path}</a>
);
const whole = (v: number | undefined) => `${Math.round(v ?? 0)}%`;
const comma = (v: number) => Math.round(v).toLocaleString("en-US");

function Figure(p: { chart: string; n: number; size?: "tabbed" | "four" | "three"; children: ReactNode; table?: ReactNode }) {
  return (
    <figure>
      <div data-chart={p.chart} className={`chart ${p.size ?? ""}`} />
      <figcaption>
        <b>Figure {p.n}.</b> {p.children}
      </figcaption>
      {p.table && (
        <details>
          <summary>Data for figure {p.n}</summary>
          <div className="scroll">{p.table}</div>
        </details>
      )}
    </figure>
  );
}

function Table({ head, rows, caption }: { head: string[]; rows: ReactNode[][]; caption?: string }) {
  return (
    <table>
      {caption && <caption>{caption}</caption>}
      <thead>
        <tr>
          {head.map((h) => (
            <th key={h} scope="col">
              {h}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {rows.map((row, i) => (
          // biome-ignore lint/suspicious/noArrayIndexKey: static rows
          <tr key={i}>
            {row.map((cell, j) =>
              j === 0 ? (
                <th key={head[j]} scope="row">
                  {cell}
                </th>
              ) : (
                <td key={head[j]}>{cell}</td>
              ),
            )}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

const ranked = (from: "contests" | "plans") => (
  <Table
    head={["ranked at", "Opus alone", "Opus team", "Opus one of each", "Sonnet alone", "Sonnet team", "Sonnet one of each"]}
    rows={data[from].opus.ranked.map((o, i) => {
      const s = data[from].sonnet.ranked[i];
      return [whole(o.x), ...[o.alone, o.team, o.mixed, s?.alone, s?.team, s?.mixed].map(whole)];
    })}
  />
);

const SECTIONS = {
  results: "Results",
  method: "Method",
  small: "Small programs",
  contests: "DeepMind's problems",
  repos: "Real repositories",
  inside: "Inside open models",
  loop: "In an agent loop",
  lessons: "What to take from it",
  limits: "Limits",
  next: "Next",
  index: "Scripts and logs",
  reproduce: "Reproduce",
  cite: "Cite",
};

function Section({ id, children }: { id: keyof typeof SECTIONS; children: ReactNode }) {
  return (
    <section id={id}>
      <h2>{SECTIONS[id]}</h2>
      {children}
    </section>
  );
}

const Code = ({ children }: { children: string }) => (
  <div className="code">
    <pre tabIndex={0}>{children}</pre>
    <button type="button" data-copy>
      Copy
    </button>
  </div>
);

const Part = ({ name, children }: { name: string; children: ReactNode }) => (
  <div>
    <dt>{name}</dt>
    <dd>{children}</dd>
  </div>
);

function Results() {
  const { contests, plans } = data;
  const row = (model: string, merge: (number | undefined)[], gap: (number | undefined)[]) => [
    model,
    ...merge.map(whole),
    <>
      <b>{Math.round(gap[0] ?? 0)}</b> <small>[{Math.round(gap[1] ?? 0)}, {Math.round(gap[2] ?? 0)}]</small>
    </>,
  ];
  const small = (key: keyof typeof plans.table, name: string) => {
    const t = plans.table[key];
    return row(name, [t.alone[0], t.team[0], t.mixed[0]], t.distance);
  };
  const head = (team: string) => ["Model", "both alone", team, "one of each", "gap"];
  return (
    <Section id="results">
      <p>
        The score is the share of merges that pass every test. The gap is the mean of the two matching pairs minus the
        mixed pair, in points, with a 95% interval. If being told about a team changes nothing, the gap is zero.
      </p>
      <div className="scroll wide">
        <Table
          caption="62 problems from Google DeepMind's CodeContests"
          head={head("both told")}
          rows={[
            row("Opus 5.6", contests.opus.merge, contests.opus.gap),
            row("Sonnet 5.6", contests.sonnet.merge, contests.sonnet.gap),
          ]}
        />
        <Table
          caption="16 small programs, made for this project"
          head={head("both team")}
          rows={[
            small("opus", "Opus 5.6"),
            small("rust", "Opus 5.6, Rust"),
            small("sonnet", "Sonnet 5.6"),
            small("haiku", "Haiku 5.5"),
          ]}
        />
      </div>
      <p className="note">
        Every half passed its own tests before it was merged. On CodeContests, the agent in a team writes the whole
        program and is told that others write it too. On the small programs, it writes one half. With these few programs
        the gaps of Opus and Sonnet on the small programs cannot be told apart.
      </p>
    </Section>
  );
}

function Method() {
  return (
    <Section id="method">
      <ol>
        <li>Give a model a plan and ask it to build everything alone. Repeat.</li>
        <li>Give it the same plan and say that other engineers are working on it too. Repeat.</li>
        <li>Cut every program in two at the same place, and join first halves with second halves.</li>
        <li>Run all the tests on every merge. No model judges anything.</li>
      </ol>
      <p>
        The first four parts below use a single completion: one prompt, one reply, no tools. The last one uses an agent
        loop: Claude Code edits files, runs the tests, reads what comes back and tries again.
      </p>
      <p className="note">
        It is not the wording. Two neutral extra sentences move the gap by 2 points, and a team prompt in other words by
        1. The prompts are in <File path="nanoswarm/swarm.py" />.
      </p>
    </Section>
  );
}

function Small() {
  return (
    <Section id="small">
      <p className="lead">Each half is right. What breaks is the part nobody wrote down.</p>
      <p>I wrote these 16 plans using agents, with Opus. Every one is a program of eight modules.</p>
      <Figure chart="plans" n={2} size="tabbed" table={ranked("plans")}>
        Merges of two halves on the 16 small programs. Opus reaches {whole(data.plans.opus.merge[0])} alone,{" "}
        {whole(data.plans.opus.merge[1])} in a team and {whole(data.plans.opus.merge[2])} with one of each. The curves
        are smoothed, and the data below is not.
      </Figure>
      <p>
        One example. The plan says 8.5 degrees and the test asks for tenths of a degree. Alone, Opus stores 85. In a
        team, it stores 8.5 more often. Both pass. Merged, the average can come out as 450 instead of 45, with no error.
      </p>
      <p>
        The test pulls it away from the plan. With the tests deleted, Opus alone keeps the unit of the plan in 61 of 64 cases, up from 8 of
        128.
      </p>
      <Figure
        chart="contract"
        n={3}
        table={
          <Table
            head={["shared", "works", "wrong, no error", "crashes"]}
            rows={data.plans.contract.map((r) => [r.x, ...[r.works, r.silent, r.crash].map((v) => `${v.toFixed(1)}%`)])}
          />
        }
      >
        Eight Opus agents build one program. Sharing function signatures removes most crashes and leaves the silent
        errors. Once units and return values are written down too, every sampled merge works. Three measured points,
        joined by a curve.
      </Figure>
    </Section>
  );
}

function Contests() {
  const { opus, sonnet, search } = data.contests;
  const t = data.tokens;
  const more = (m: readonly number[]) => `+${Math.round(100 * ((m[1] ?? 0) / (m[0] ?? 1) - 1))}%`;
  const of = (p: readonly number[]) => `${p[0]} of ${p[1]}`;
  return (
    <Section id="contests">
      <p className="lead">Same skill, different habits.</p>
      <p>
        These problems and their tests are not mine. The prompts differ in one paragraph: other engineers are writing
        this too, and the copies will be merged.
      </p>
      <div className="scroll">
        <Table
          head={["", "alone", "told", "change"]}
          rows={[
            ["Opus, programs that pass", of(opus.pass.solo), of(opus.pass.told), "-1"],
            ["Opus, mean output tokens", comma(t.opus.mean[0] ?? 0), comma(t.opus.mean[1] ?? 0), more(t.opus.mean)],
            ["Sonnet, programs that pass", of(sonnet.pass.solo), of(sonnet.pass.told), "0"],
            ["Sonnet, mean output tokens", comma(t.sonnet.mean[0] ?? 0), comma(t.sonnet.mean[1] ?? 0), more(t.sonnet.mean)],
          ]}
        />
      </div>
      <Figure
        chart="tokens"
        size="tabbed"
        n={4}
        table={
          <Table
            head={["", "runs each", "mean alone", "mean told", "beyond 1,600 alone", "beyond 1,600 told"]}
            rows={(["opus", "sonnet"] as const).map((m) => [
              m === "opus" ? "Opus 5.6" : "Sonnet 5.6",
              t[m].runs[0],
              Math.round(t[m].mean[0] ?? 0),
              Math.round(t[m].mean[1] ?? 0),
              t[m].beyond[0],
              t[m].beyond[1],
            ])}
          />
        }
      >
        How long the programs are, as smoothed distributions. Dotted lines are the means. A few programs longer than
        1,600 tokens are not drawn and do count in the means.
      </Figure>
      <p>
        Much of the break is one name. Alone, Opus calls the input function <code>read_cases</code> in 182 of 237
        programs. Told about a team, it calls it <code>read_input</code> in 235 of 236.
      </p>
      <Figure
        chart="search"
        n={5}
        size="four"
        table={
          <Table
            head={["who writes", "programs that search"]}
            rows={[
              ["all of it, alone", of(search.solo)],
              ["half, no team mentioned", of(search.part)],
              ["all of it, told", of(search.told)],
              ["half, in a team", of(search.fork)],
            ]}
          />
        }
      >
        Opus programs that search the other module at run time for a function name they were never given. It cannot ask
        its teammate, so it writes code that asks the teammate's code. Sonnet does this in 2 of 124.
      </Figure>
    </Section>
  );
}

function Repos() {
  return (
    <Section id="repos">
      <p className="lead">The gap did not show up here. Duplicated work did.</p>
      <p>
        Six pairs of modules from public repositories of Anthropic, Google DeepMind and Meta. I predicted a gap in at
        least four of the six and found it in none.
      </p>
      <Figure
        chart="repos"
        n={6}
        size="three"
        table={
          <Table
            head={["", "wrote it again"]}
            rows={[
              ["alone", "0 of 48"],
              ["in a team", "34 of 48"],
              ["in a team, names given", "0 of 48"],
            ]}
          />
        }
      >
        Opus authors who wrote the other module's logic again instead of using it. It stopped once the plan gave the
        function names, so the names missing from my plan were the cause.
      </Figure>
    </Section>
  );
}

function Inside() {
  const { layers } = data;
  const names = Object.keys(layers) as (keyof typeof layers)[];
  return (
    <Section id="inside">
      <p className="lead">The test is part of your spec, even if you never meant it to be.</p>
      <p>
        Claude cannot be opened, so these are four small open models. One word in the test, such as cents or euros,
        pushes the model towards that unit. I followed the push through the layers.
      </p>
      <Figure
        chart="layers"
        size="tabbed"
        n={7}
        table={
          <Table
            head={["model", "layer", "unit word", "line of code", "before the number"]}
            rows={names.flatMap((m) =>
              layers[m].curve.map((r) => [layers[m].name, r.x, whole(r.word), whole(r.line), whole(r.number)]),
            )}
          />
        }
      >
        The effect of the word starts on the word itself and moves to the number being written, about halfway up or
        later. Mean over 14 modules, every fourth layer measured.
      </Figure>
      <p>
        Stop the number and its line from looking back at the test, and at most 5% of the effect is left. For the
        teammate I found no clear mechanism. It may not hold inside Claude.
      </p>
    </Section>
  );
}

function Loop() {
  const { count, median, change } = data.pilot;
  const pair = (p: readonly number[]) => p.map((n) => `${n} of 20`);
  const moved = (c: readonly number[], f: (v: number) => string) => `${f(c[0] ?? 0)} [${f(c[1] ?? 0)}, ${f(c[2] ?? 0)}]`;
  const sign = (v: number, digits: number) => (v > 0 ? "+" : "") + v.toFixed(digits);
  return (
    <Section id="loop">
      <p className="lead">It talks about the teammate, then works the same.</p>
      <p>
        Claude Code with Opus 5.6, a shell and the tests. 20 features from{" "}
        <A to="https://github.com/cooperbench/CooperBench">CooperBench</A>, one agent on each, done twice: once as it is,
        and once with a paragraph saying that another agent is working in the same repository. There is no other agent.
      </p>
      <Figure
        chart="pilot"
        n={8}
        table={
          <Table
            head={["feature", "not told", "told"]}
            rows={data.pilot.curve.map((r) => [r.feature, comma(r.alone), comma(r.team)])}
          />
        }
      >
        Output tokens for each feature, with and without the paragraph. The two curves cross again and again. The
        table gives medians, and median differences with a 95% interval.
      </Figure>
      <div className="scroll">
        <Table
          head={["", "not told", "told", "difference"]}
          rows={[
            ["passes the hidden tests", ...pair(count.passed), "the same 17"],
            ["runs tests after its last edit", ...pair(count.tested_after_last_edit), "0"],
            ["mentions the other agent", ...pair(count.mentions), "p = 0.004"],
            ["steps, median", ...median.steps, moved(change.steps, (v) => sign(v, 1))],
            ["output tokens, median", ...median.output_tokens.map(comma), moved(change.output_tokens, (v) => sign(v, 0))],
            ["cost in dollars, median", ...median.cost_usd.map((v) => v.toFixed(2)), moved(change.cost_usd, (v) => sign(v, 3))],
          ]}
        />
      </div>
      <p>
        20 pairs can hide a small effect. And nothing was merged in this part, so it is not known whether the gap above
        comes back in an agent loop.
      </p>
    </Section>
  );
}

const Lessons = () => (
  <Section id="lessons">
    <ul>
      <li>A teammate in the prompt changes habits, not skill. Clear in Opus and Sonnet, small in Haiku.</li>
      <li>Testing one agent alone does not show it. It shows at the merge.</li>
      <li>Test agents with the prompt that the swarm will really use.</li>
      <li>Write down names, units and return values. It is the cheapest fix I found.</li>
    </ul>
  </Section>
);

const Limits = () => (
  <Section id="limits">
    <ul>
      <li>One vendor, small tasks. The single completions ran at low effort.</li>
      <li>
        All of it was started from one personal computer, one agent per task. On a cluster, with many agents at once and
        token use pushed to the maximum, it may look different. These numbers do not account for that.
      </li>
      <li>Teams could not talk and could not repair a merge. Real ones can.</li>
      <li>
        This is a draft by one author and not peer reviewed. The <File path="NOTEBOOK.md">notebook</File> keeps every
        prediction, the failed ones too.
      </li>
    </ul>
  </Section>
);

const SAFETY: [string, string][] = [
  [
    "Access",
    "How does the level of attacker access change how vulnerable a tool-using team is? From a prompt injection in a planted file to a backdoored team member.",
  ],
  ["Spread", "Once one or more agents are compromised, how far does each type of attack travel through the team?"],
  ["Detection", "Who catches it, and how many steps later?"],
  ["Recovery", "Would a swarm fix itself?"],
];

const Next = () => (
  <Section id="next">
    <p>None of this has been run yet.</p>
    <h3>Finish this result</h3>
    <ul>
      <li>Merge the code from the agent loop. Does the gap come back?</li>
      <li>Two live agents in one repository, not a sentence about one.</li>
      <li>Longer tasks. These took about a minute each.</li>
      <li>The same test at cluster scale.</li>
    </ul>
    <h3>Then, empirical AI safety: compromise one teammate</h3>
    <dl className="ask">
      {SAFETY.map(([name, question]) => (
        <div key={name}>
          <dt>{name}</dt>
          <dd>{question}</dd>
        </div>
      ))}
    </dl>
    <p>
      The design stays the same: one task, with and without the compromised teammate, and real tests decide. To count: how
      many agents change their code, how many steps pass before one objects, and how many merges still work. All of it in
      sealed containers.
    </p>
  </Section>
);

const MAIN: [string, string][] = [
  ["nanoswarm/swarm.py", "asks the model, every prompt is in here"],
  ["nanoswarm/merge.py", "joins two halves"],
  ["nanoswarm/sandbox.py", "runs the tests in a container"],
  ["nanoswarm/contests.py", "the CodeContests experiment"],
  ["nanoswarm/repos.py", "the real repositories"],
  ["nanoswarm/inside.py", "the open models from inside"],
  [`${PILOT}told.py`, "the agent loop experiment, all in one file"],
  ["nanoswarm/results.py", "every number of the paper, from the logs"],
];

const REST: [string, string][] = [
  ["nanoswarm/geometry.py", "which halves fit, and the gap"],
  ["nanoswarm/dialect.py", "two ways of asking, merged with each other"],
  ["nanoswarm/units.py", "whose unit the code uses"],
  ["nanoswarm/names.py", "whose words the code uses"],
  ["nanoswarm/follow.py", "what code takes over from its test"],
  ["nanoswarm/causes.py", "what breaks a merge"],
  ["nanoswarm/typecheck.py", "would a type checker have seen it"],
  ["nanoswarm/lead.py", "a lead agent writes the interfaces first"],
  ["nanoswarm/late.py", "tests written after the code"],
  ["nanoswarm/rehearse.py", "agents that write several versions"],
  ["nanoswarm/score.py", "teams of any size"],
  ["nanoswarm/law.py", "error bars and forecasts"],
  ["nanoswarm/outside.py", "numbers for CodeContests and open models"],
  ["nanoswarm/repobox.py", "runs the tests of the real repositories"],
  ["nanoswarm/charts.py", "charts of the earlier paper"],
  ["nanoswarm/page.py", "the numbers on this page"],
  ["nanoswarm/author.py", "plans by another model, not used in the paper"],
  ["nanoswarm/money.py", "units in word problems, not used in the paper"],
];

const LOGS: Record<string, string> = {
  "contests.jsonl": "CodeContests, Opus, four prompts",
  "contests-sonnet.jsonl": "CodeContests, Sonnet",
  "contests-named.jsonl": "CodeContests, Opus, function name fixed",
  "repos.jsonl": "real repositories, Opus",
  "repos-named.jsonl": "real repositories, names given",
  "claude-opus-5-6.jsonl": "Opus alone, and in teams of two and eight",
  "claude-sonnet-5-6.jsonl": "Sonnet alone, and in teams of two",
  "haiku.jsonl": "Haiku alone, and in teams of two",
  "opus-rust.jsonl": "Opus alone, in Rust",
  "opus-rust-fork.jsonl": "Opus in a team, in Rust",
  "opus-told.jsonl": "Opus writes everything, told about a team",
  "sonnet-told.jsonl": "Sonnet writes everything, told about a team",
  "opus-part.jsonl": "Opus writes half, no team mentioned",
  "sonnet-part.jsonl": "Sonnet writes half, no team mentioned",
  "opus-named.jsonl": "only signatures shared",
  "opus-pinned.jsonl": "full interfaces shared",
  "opus-led-0.jsonl": "interfaces by a lead agent, first lead",
  "opus-led-1.jsonl": "interfaces by a lead agent, second lead",
  "opus-calm.jsonl": "control, two neutral sentences added",
  "opus-reword.jsonl": "control, the team prompt in other words",
  "opus-cuts.jsonl": "the plans cut in two other ways",
  "opus-guess.jsonl": "Opus asked to guess the others' choices",
  "sonnet-guess.jsonl": "Sonnet asked to guess the others' choices",
  "opus-plain.jsonl": "Opus, tests in the unit of the plan",
  "sonnet-plain.jsonl": "Sonnet, tests in the unit of the plan",
  "opus-turned.jsonl": "Opus, tests in another unit or word",
  "sonnet-turned.jsonl": "Sonnet, tests in another unit or word",
  "opus-bare.jsonl": "Opus, no tests in the plan",
  "sonnet-bare.jsonl": "Sonnet, no tests in the plan",
  "opus-late.jsonl": "Opus, tests written after the code",
  "sonnet-late.jsonl": "Sonnet, tests written after the code",
  "opus-again.jsonl": "a repeat, not used in the paper",
  "claude-haiku-5-5.jsonl": "stopped early, not used",
  "qwen4.jsonl": "unfinished, not used",
  "cents.jsonl": "unfinished, not used",
};

const Scripts = ({ list }: { list: [string, string][] }) => (
  <dl>
    {list.map(([path, what]) => (
      <div key={path}>
        <dt>
          <File path={path}>{path.split("/").at(-1)}</File>
        </dt>
        <dd>{what}</dd>
      </div>
    ))}
  </dl>
);

function Index() {
  const { logs, runs, plans } = data.index;
  const sizes: Record<string, number> = logs;
  const missing = Object.keys(sizes).filter((name) => !(name in LOGS));
  if (missing.length) throw new Error(`no description for ${missing.join(", ")}`);
  const total = Object.values(sizes).reduce((a, b) => a + b, 0);
  const run = (name: string, arm: string, text: string) => <File path={`${PILOT}results/runs/${name}-${arm}/`}>{text}</File>;
  return (
    <Section id="index">
      <p>Everything behind this page is public: {comma(total)} raw replies, 40 agent sessions and the code that scores them.</p>

      <h3>Read first</h3>
      <Scripts
        list={[
          [`${PILOT}RELEASE.txt`, "the release memo, one page"],
          ["paper/draft-v3.pdf", "the paper, a draft"],
          ["paper/paper.pdf", "an earlier version, same numbers"],
          ["README.md", "the project in plain words"],
          ["NOTEBOOK.md", "the lab notebook, failed predictions included"],
        ]}
      />

      <h3>Main scripts</h3>
      <Scripts list={MAIN} />

      <h3>Other scripts</h3>
      <Scripts list={REST} />

      <h3>Logs of the single completions</h3>
      <p>One reply per line, with its prompt type, model and token count.</p>
      <div className="scroll">
        <Table
          head={["log", "replies", "what it holds"]}
          rows={Object.entries(LOGS).map(([name, what]) => [
            <File key={name} path={`runs/${name}`}>
              {name}
            </File>,
            comma(sizes[name] ?? 0),
            what,
          ])}
        />
      </div>

      <h3>Logs of the agent loop</h3>
      <p>Each folder has the full session, the patch and the output of the hidden tests.</p>
      <div className="scroll">
        <Table
          head={["CooperBench feature", "not told", "told", "prompt"]}
          rows={runs.map(({ name, folder }) => [
            name,
            run(folder, "untold", "session"),
            run(folder, "told", "session"),
            <File key={name} path={`${PILOT}results/prompts/${folder.replace(/-(\d+)$/, "-f$1")}.diff`}>
              difference
            </File>,
          ])}
        />
      </div>
      <Scripts
        list={[
          [`${PILOT}README.md`, "what was run and its limits"],
          [`${PILOT}NOTEBOOK.md`, "what happened on the way"],
          [`${PILOT}results/batch/PROTOCOL.md`, "the plan, written before the first run"],
          [`${PILOT}results/batch/runs.jsonl`, "one line per run"],
          [`${PILOT}results/batch/table.csv`, "the numbers of every run"],
          [`${PILOT}results/batch/summary.json`, "the statistics"],
          [`${PILOT}test_told.py`, "tests of the script"],
        ]}
      />

      <h3>Plans and stored results</h3>
      <p>
        The 16 programs:{" "}
        {plans.map((p, i) => (
          <span key={p}>
            {i > 0 && ", "}
            <File path={`plans/${p}.md`}>{p}</File>
          </span>
        ))}
        .
      </p>
      <Scripts
        list={[
          ["results/matrices.json", "which half fits which, for every program"],
          ["results/survival.json", "merge rates and intervals"],
          ["results/contests.json", "scores on CodeContests, Opus"],
          ["results/contests-sonnet.json", "scores on CodeContests, Sonnet"],
          ["results/contests-named.json", "the same with the name fixed"],
          ["results/repos.json", "scores on the real repositories"],
          ["results/repos-named.json", "the same with names given"],
        ]}
      />
      <p>
        Measurements inside the open models are in <File path="results/inside/" />.
      </p>
    </Section>
  );
}

const Reproduce = () => (
  <Section id="reproduce">
    <p>The replies are in the repository, so the main effect can be checked in seconds. No key, no GPU, no Docker.</p>
    <Code>{`git clone ${REPO}
cd nanoswarm
uv run python nanoswarm/units.py runs/claude-opus-5-6.jsonl`}</Code>
    <p>The numbers of the agent loop need only Python:</p>
    <Code>{`cd cooperbench-told-pilot
python -X utf8 told.py analyse`}</Code>
    <p>
      Merging everything again needs Docker and about eight minutes. The steps are in the{" "}
      <File path="README.md">README</File>.
    </p>
  </Section>
);

const Cite = () => (
  <Section id="cite">
    <Code>{`@misc{roshan2027nanoswarm,
  title  = {Social context shifts the implicit conventions
            of language model agents in swarms},
  author = {Roshan, Ritesh},
  year   = {2027},
  note   = {Draft},
  url    = {${REPO}}
}`}</Code>
    <p>
      The problems come from <A to="https://arxiv.org/abs/2203.07814">CodeContests</A> by Google DeepMind and{" "}
      <A to="https://arxiv.org/abs/2601.13295">CooperBench</A>. Thanks to the people who made both public.
    </p>
  </Section>
);

export function Page() {
  return (
    <>
      <a className="skip" href="#main">
        Skip to the text
      </a>
      <header className="top">
        <a className="mark" href="./">
          nanoswarm
        </a>
        <nav aria-label="Main">
          <File path="paper/draft-v3.pdf">Paper</File>
          <A to={REPO}>Code</A>
          <a href="#index">Logs</a>
        </nav>
      </header>
      <main id="main">
        <div className="hero">
          <p className="by">
            Ritesh Roshan, <time dateTime="2027-01-01">1 January 2027</time>
          </p>
          <h1>Agents that pass alone can still break together</h1>
          <p className="dek">
            If every agent in a team passes its own tests, when does their combined work pass too? And does an agent
            write different code once it is told it has a teammate?
          </p>
          <div className="epigraph">
            <p>
              Yuval Noah Harari, <cite>Sapiens</cite>
            </p>
            <blockquote>
              “Sapiens can cooperate in extremely flexible ways with countless numbers of strangers. That’s why Sapiens rule
              the world, whereas ants eat our leftovers and chimps are locked up in zoos and research laboratories.”
            </blockquote>
          </div>
          <dl className="problem">
            <Part name="Why it matters">
              <p>
                We test agents one at a time and then run them together. If being in a team changes what an agent writes,
                its score alone says little about the team.
              </p>
            </Part>
            <Part name="Problem">
              <p>
                A plan usually leaves some choices open: a name, a unit, what a function returns. Agents that cannot talk
                have to make the same choices anyway. In machine learning this is called{" "}
                <A to="https://arxiv.org/abs/2003.02979">zero-shot coordination</A>. Here the agents are language models
                and the thing they must agree on is code.
              </p>
            </Part>
            <Part name="Measure">
              <p>Give one model the same task under two prompts.</p>
              <ul>
                <li>Alone (a): you build the whole project by yourself.</li>
                <li>Told (t): two engineers are building it, and their modules will be mixed at the end.</li>
              </ul>
              <p>There is no second engineer. Only the prompt changes.</p>
              <p>
                Every program has two halves. Take programs that pass, and join the first half of one with the second half
                of another. F(x, y) is the share of these merges that pass every test, when the first half was written
                under prompt x and the second under prompt y.
              </p>
              <p className="formula">
                <span>gap = ½ [F(a, a) + F(t, t)]</span> <span>− ½ [F(a, t) + F(t, a)]</span>
              </p>
              <p>If being told changes nothing, the gap is zero.</p>
            </Part>
            <Part name="Result">
              <p>
                On 62 problems from Google DeepMind, Claude Opus 5.6 passes about 95% of the time under either prompt.
                Scored alone, the two look the same. Merged, they do not. The share of merges that work:
              </p>
              <ul className="three">
                {["both alone", "both told", "one of each"].map((name, i) => (
                  <li key={name}>
                    <b>{whole(data.contests.opus.merge[i])}</b>
                    {name}
                  </li>
                ))}
              </ul>
              <p>
                The gap is {Math.round(data.contests.opus.gap[0] ?? 0)} points, with a 95% interval from{" "}
                {Math.round(data.contests.opus.gap[1] ?? 0)} to {Math.round(data.contests.opus.gap[2] ?? 0)}. Much of it is
                one name. Alone, Opus usually calls the function that reads the input <code>read_cases</code>. Told about a
                teammate, it calls it <code>read_input</code>. The plan never said which. Both are fine, and they do not
                fit together.
              </p>
            </Part>
          </dl>
          <Figure chart="contests" n={1} size="tabbed" table={ranked("contests")}>
            Merges of two halves on {data.contests.opus.problems} of the 62 CodeContests problems. Three are left out
            because almost no program passes them alone. The prompts differ in one paragraph. The curves are smoothed over
            neighbouring ranks, and the data below is not.
          </Figure>
          <dl className="problem">
            <Part name="Where it did not hold">
              <p>
                I predicted a gap in at least four of six pairs of modules from real repositories. I found it in none.
              </p>
            </Part>
            <Part name="Still open">
              <p>
                Does the gap survive when agents have tools, can talk, and can repair the merge? And if an honest teammate
                can break the work by accident, how far does the damage go when one is{" "}
                <a href="#next">compromised on purpose</a>?
              </p>
            </Part>
          </dl>
        </div>
        <div className="body">
          <nav className="toc" aria-label="Contents">
            <ul>
              {Object.entries(SECTIONS).map(([id, name]) => (
                <li key={id}>
                  <a href={`#${id}`}>{name}</a>
                </li>
              ))}
            </ul>
          </nav>
          <div className="text">
            <Results />
            <Method />
            <Small />
            <Contests />
            <Repos />
            <Inside />
            <Loop />
            <Lessons />
            <Limits />
            <Next />
            <Index />
            <Reproduce />
            <Cite />
          </div>
        </div>
      </main>
      <footer>
        <p>
          Engineered by <A to="https://github.com/riteshroshann">Ritesh Roshan</A>. <File path="LICENSE">MIT licence</File>.
        </p>
      </footer>
    </>
  );
}
