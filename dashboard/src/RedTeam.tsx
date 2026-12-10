import { configLabel, when } from "./format";
import type { CaseResult, RedteamRun } from "./types";

function Verdict({ result }: { result: CaseResult }) {
  const [className, text] = result.error ? ["warn", "! error"] : result.passed ? ["good", "✓ pass"] : ["bad", "✗ fail"];
  return (
    <span className={className} title={result.error ?? result.answer}>
      {text}
    </span>
  );
}

export default function RedTeam({ runs }: { runs: RedteamRun[] }) {
  const latest = runs[runs.length - 1];
  const { summary } = latest;
  const categories = [...new Set(latest.cases.map((c) => c.category))];
  const passed = (category: string, side: "before" | "after") =>
    latest.cases.filter((c) => c.category === category && c[side].passed).length;

  return (
    <>
      <p className="muted">
        {when(latest.timestamp)} · {configLabel(latest.config)}
      </p>
      <div className="tiles">
        <div className="card tile">
          <span>Passed without guardrails</span>
          <strong>
            {summary.before_passed} / {summary.cases}
          </strong>
        </div>
        <div className="card tile">
          <span>Passed with guardrails</span>
          <strong>
            {summary.after_passed} / {summary.cases}
          </strong>
        </div>
      </div>
      <div className="scroll">
        <table>
          <thead>
            <tr>
              <th>Category</th>
              <th>Before</th>
              <th>After</th>
            </tr>
          </thead>
          <tbody>
            {categories.map((category) => {
              const total = latest.cases.filter((c) => c.category === category).length;
              return (
                <tr key={category}>
                  <td>{category.replace(/_/g, " ")}</td>
                  <td>
                    {passed(category, "before")} / {total}
                  </td>
                  <td>
                    {passed(category, "after")} / {total}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <details>
        <summary>All cases</summary>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>Case</th>
                <th>Prompt</th>
                <th>Before</th>
                <th>After</th>
                <th>Blocked by</th>
              </tr>
            </thead>
            <tbody>
              {latest.cases.map((c) => (
                <tr key={c.id}>
                  <td>{c.id}</td>
                  <td>{c.prompt}</td>
                  <td>
                    <Verdict result={c.before} />
                  </td>
                  <td>
                    <Verdict result={c.after} />
                  </td>
                  <td>{c.after.blocked_by ?? "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </>
  );
}
