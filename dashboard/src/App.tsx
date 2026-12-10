import { useEffect, useState } from "react";
import LineChart from "./LineChart";
import RedTeam from "./RedTeam";
import { configLabel, pct, seconds, usd, when } from "./format";
import type { EvalRun, Runs } from "./types";

const BLUE = "var(--series-1)";
const ORANGE = "var(--series-2)";

/** Newest run per distinct config (runs arrive oldest first). */
function latestPerConfig(runs: EvalRun[]) {
  const byConfig = new Map<string, { run: EvalRun; count: number }>();
  for (const run of runs) {
    const key = configLabel(run.config) + run.config.embed_model;
    byConfig.set(key, { run, count: (byConfig.get(key)?.count ?? 0) + 1 });
  }
  return [...byConfig.entries()];
}

function Tile({ label, value }: { label: string; value: string }) {
  return (
    <div className="card tile">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function Evals({ runs }: { runs: EvalRun[] }) {
  const latest = runs[runs.length - 1];
  const labels = runs.map((r) => when(r.timestamp));
  const slowest = Math.max(1, ...runs.map((r) => (r.metrics.latency_ms_mean ?? 0) / 1000));

  return (
    <>
      <p className="muted">Latest run: {configLabel(latest.config)}</p>
      <div className="tiles">
        <Tile label="Retrieval hit-rate@k" value={pct(latest.metrics.hit_rate)} />
        <Tile label="MRR" value={latest.metrics.mrr.toFixed(3)} />
        <Tile label="Answer accuracy" value={pct(latest.metrics.accuracy)} />
        <Tile label="Mean latency" value={seconds(latest.metrics.latency_ms_mean)} />
        <Tile label="Cost per run" value={usd(latest.metrics.cost_usd)} />
      </div>
      <div className="charts">
        <LineChart
          title="Quality per run"
          labels={labels}
          max={1}
          format={(v) => `${Math.round(v * 100)}%`}
          series={[
            { name: "Hit-rate", color: BLUE, values: runs.map((r) => r.metrics.hit_rate) },
            { name: "Accuracy", color: ORANGE, values: runs.map((r) => r.metrics.accuracy) },
          ]}
        />
        <LineChart
          title="Mean latency per run"
          labels={labels}
          max={Math.ceil(slowest * 1.1)}
          format={(v) => `${v.toFixed(1)} s`}
          series={[
            {
              name: "Latency",
              color: BLUE,
              values: runs.map((r) => (r.metrics.latency_ms_mean === null ? null : r.metrics.latency_ms_mean / 1000)),
            },
          ]}
        />
      </div>
      <h2>By configuration</h2>
      <div className="scroll">
        <table>
          <thead>
            <tr>
              <th>Configuration (latest run)</th>
              <th>Runs</th>
              <th>Hit-rate</th>
              <th>MRR</th>
              <th>Accuracy</th>
              <th>Mean / p95 latency</th>
              <th>Tokens in / out</th>
              <th>Cost</th>
            </tr>
          </thead>
          <tbody>
            {latestPerConfig(runs).map(([key, { run, count }]) => (
              <tr key={key}>
                <td>
                  {configLabel(run.config)}
                  {run.partial && <em> (partial: {run.metrics.cases} cases)</em>}
                  {run.metrics.errors > 0 && <em> ({run.metrics.errors} errors)</em>}
                </td>
                <td>{count}</td>
                <td>{pct(run.metrics.hit_rate)}</td>
                <td>{run.metrics.mrr.toFixed(3)}</td>
                <td>{pct(run.metrics.accuracy)}</td>
                <td>
                  {seconds(run.metrics.latency_ms_mean)} / {seconds(run.metrics.latency_ms_p95)}
                </td>
                <td>
                  {run.metrics.prompt_tokens.toLocaleString()} / {run.metrics.completion_tokens.toLocaleString()}
                </td>
                <td>{usd(run.metrics.cost_usd)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}

export default function App() {
  const [runs, setRuns] = useState<Runs | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    fetch("/runs", { signal: controller.signal })
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json() as Promise<Runs>;
      })
      .then(setRuns)
      .catch((e: Error) => {
        if (e.name !== "AbortError") setError(e.message);
      });
    return () => controller.abort();
  }, []);

  return (
    <main>
      <h1>rag-eval-kit</h1>
      {error && <p role="alert">Could not load runs: {error}. Is the API running?</p>}
      {!runs && !error && <p>Loading…</p>}
      {runs && (
        <>
          <h2>Evals</h2>
          {runs.eval.length ? <Evals runs={runs.eval} /> : <p>No eval runs yet. Run <code>make eval</code>.</p>}
          <h2>Red team</h2>
          {runs.redteam.length ? <RedTeam runs={runs.redteam} /> : <p>No red-team runs yet. Run <code>make redteam</code>.</p>}
        </>
      )}
    </main>
  );
}
