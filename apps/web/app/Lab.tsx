import { useState } from "react";

type Report = {
  trials: number;
  mean_arrivals: number;
  results: {
    policy: string;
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
                items: f
                  .getAll("cost")
                  .map((v, i) => ({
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
              </article>
            ))}
          </div>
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
