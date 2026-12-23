import { useState } from "react";

type Report = {
  trials: number;
  seed: number;
  example: { cost: number; weight: number; awards: number[] }[];
  mean_arrivals: number;
  results: {
    policy: string;
    delta: number;
    unspent: number;
    unfunded: number;
    wins: number;
    losses: number;
    weight: number;
    complete: number;
    utilization: number;
  }[];
};
const names = [
  "Arrival order",
  "Constrained max-min",
  "Most completions",
  "Highest weight",
  "Adaptive reserve",
];
function cents(v: FormDataEntryValue | null) {
  const [rm, fraction = ""] = String(v).split(".");
  return Number(rm + fraction.padEnd(2, "0"));
}
export function Lab({
  simulate,
}: {
  simulate: (body: unknown) => Promise<Report>;
}) {
  const [report, setReport] = useState<Report>(),
    [busy, setBusy] = useState(false),
    [error, setError] = useState(""),
    [lines, setLines] = useState([15, 30, 10, 45, 20]);
  return (
    <details className="lab">
      <summary>Fundraising intelligence lab</summary>
      <p>
        Explore a day of hypothetical requests. These inputs never change a
        fund. Define one or more example milestones. Larger cohorts repeat the
        list in order.
      </p>
      <form
        onChange={() => {
          setReport(undefined);
          setError("");
        }}
        onSubmit={async (e) => {
          e.preventDefault();
          const f = new FormData(e.currentTarget);
          setBusy(true);
          setError("");
          try {
            setReport(
              await simulate({
                budget: cents(f.get("labBudget")),
                cap: cents(f.get("labCap")),
                count: Number(f.get("count")),
                partial: f.has("partial"),
                minimum: cents(f.get("minimum")),
                arrivals: Number(f.get("rate")),
                items: f.getAll("cost").map((v, i) => ({
                  cost: cents(v),
                  weight: Number(f.getAll("priority")[i]),
                })),
              }),
            );
          } catch {
            setError("Could not calculate. Check the values and try again.");
          } finally {
            setBusy(false);
          }
        }}
      >
        <fieldset disabled={busy} className="labfields">
          <label>
            Scenario budget (MYR)
            <input
              type="number"
              required
              min=".01"
              max="1000000"
              step=".01"
              defaultValue="50"
              name="labBudget"
            />
          </label>
          <label>
            Case count
            <input
              type="number"
              required
              min="1"
              max="50"
              defaultValue="5"
              name="count"
            />
          </label>
          <label>
            Match ceiling (MYR)
            <input
              type="number"
              required
              min=".01"
              max="1000000"
              step=".01"
              defaultValue="50"
              name="labCap"
            />
          </label>
          <label>
            Minimum grant (MYR)
            <input
              type="number"
              required
              min=".01"
              max="1000000"
              step=".01"
              defaultValue="1"
              name="minimum"
            />
          </label>
          <label>
            Expected requests per case daily
            <input
              type="number"
              required
              min="0"
              max="20"
              step=".1"
              defaultValue="3"
              name="rate"
            />
          </label>
          <label>
            <input type="checkbox" name="partial" defaultChecked /> Allow
            partial grants
          </label>
          {lines.map((n, i) => (
            <div key={i}>
              <label>
                Cost {i + 1} (MYR)
                <input
                  name="cost"
                  type="number"
                  required
                  min=".01"
                  step=".01"
                  max="1000000"
                  defaultValue={n}
                />
              </label>
              <label>
                Priority {i + 1}
                <input
                  name="priority"
                  type="number"
                  required
                  min="1"
                  max="5"
                  defaultValue={[2, 4, 1, 5, 3][i] ?? 1}
                />
              </label>
            </div>
          ))}
          <div>
            {lines.length < 10 && (
              <button
                type="button"
                className="back"
                onClick={() => {
                  setLines([...lines, 10]);
                  setReport(undefined);
                }}
              >
                Add example
              </button>
            )}
            {lines.length > 1 && (
              <button
                type="button"
                className="back"
                onClick={() => {
                  setLines(lines.slice(0, -1));
                  setReport(undefined);
                }}
              >
                Remove last
              </button>
            )}
          </div>
        </fieldset>
        <button disabled={busy}>
          {busy ? "Computing…" : "Compare five policies"}
        </button>
      </form>
      {error && <p role="alert">{error}</p>}
      {report && (
        <section aria-live="polite">
          <h3>Average daily allocations</h3>
          <p>
            {report.mean_arrivals.toFixed(2)} cases requested a match on average
            across {report.trials} seeded trials. The first request per case
            counts. A2–A4 see all arrivals. A1 and A5 see only the current and
            earlier requests.
          </p>
          <div className="reports">
            <strong>What changes if you wait for the full batch?</strong>
            <p>
              {report.mean_arrivals === 0 ? (
                "No requests arrived. Increase the arrival rate to compare policies."
              ) : report.results[2].complete === 0 ? (
                "No item could be completed. Check the match ceiling, budget and item costs. Partial awards can still reduce gaps."
              ) : (
                <>
                  A3 completes {report.results[2].delta.toFixed(2)} more items
                  per day on average than immediate matching. It wins on{" "}
                  {report.results[2].wins} of {report.trials} simulated days and
                  ties on{" "}
                  {report.trials -
                    report.results[2].wins -
                    report.results[2].losses}
                  . It leaves {report.results[2].unfunded.toFixed(2)} requests
                  without an award on average.
                </>
              )}
            </p>
            <p>
              A3 favors affordable items and cannot build up partial awards. In
              a separate 14-day simulation with daily caps, immediate matching
              closed 7.79 gaps compared with 3.67 for A3.{" "}
              <a
                href="https://github.com/gnshx/PawImpact/blob/main/docs/longitudinal.json"
                target="_blank"
                rel="noopener"
              >
                Review the rolling study
              </a>
            </p>
          </div>
          <div className="grid">
            {report.results.map((r, i) => (
              <article key={r.policy}>
                <small>
                  {r.policy} · {names[i]}
                </small>
                <h2>{r.complete.toFixed(2)} completed</h2>
                <progress
                  max={1}
                  value={r.utilization}
                  aria-label={names[i] + " budget utilization"}
                />
                <p>
                  {(100 * r.utilization).toFixed(1)}% spent ·{" "}
                  {r.weight.toFixed(2)} total priority of completed items
                </p>
                <p>
                  {r.unfunded.toFixed(2)} requests received nothing · RM{" "}
                  {(r.unspent / 100).toFixed(2)} unused on average
                </p>
                {i !== 0 && (
                  <small>
                    Compared with A1 by completions · {r.wins} wins,{" "}
                    {report.trials - r.wins - r.losses} ties, {r.losses} losses
                  </small>
                )}
              </article>
            ))}
          </div>
          <details className="reports">
            <summary>Inspect the first simulated day</summary>
            <p>
              Seed {report.seed}. Requests appear in arrival order. Each column
              is an alternative use of the same budget. A check means full
              coverage. All amounts in MYR.
            </p>
            {report.example.length === 0 ? (
              <p>No requests on this day.</p>
            ) : (
              <div
                className="allocations"
                tabIndex={0}
                role="region"
                aria-label="Scroll to compare allocations"
              >
                <table>
                  <caption>Daily awards by request</caption>
                  <thead>
                    <tr>
                      <th scope="col">Cost</th>
                      <th scope="col">Weight</th>
                      {report.results.map((r) => (
                        <th scope="col" key={r.policy}>
                          {r.policy}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {report.example.map((row, i) => (
                      <tr key={i}>
                        <th scope="row">{(row.cost / 100).toFixed(2)}</th>
                        <td>{row.weight}</td>
                        {row.awards.map((n, j) => (
                          <td
                            key={j}
                            className={n === row.cost ? "covered" : ""}
                          >
                            {n === row.cost ? "✓ " : ""}
                            {(n / 100).toFixed(2)}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </details>
          <p>
            Completion means the listed amount was covered. It does not verify
            treatment or recovery. Priorities are hypothetical. Use reviewed
            items in the matching preview for your actual exercise.
          </p>
        </section>
      )}
    </details>
  );
}
