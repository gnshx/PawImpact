import { useState } from "react";

const fields = [
  ["Donors per 1,000 visitors", "50", 1000],
  ["Gift per donor (RM)", "20", 100000],
  ["Sponsor budget (RM)", "250", 1000000],
  ["Match cap per gift (RM)", "10", 100000],
  ["Processing fee (%)", "3", 100],
  ["Fixed fee per gift (RM)", "0", 1000],
  ["Hosting and inference (RM)", "50", 1000000],
] as const;
const rm = (sen: number) =>
  "RM " +
  (sen / 100).toLocaleString("en-MY", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });

export function Impact() {
  const [values, set] = useState<string[]>(fields.map((f) => f[1]));
  const valid = values.every(
    (s, i) =>
      (i === 0 ? /^\d+$/ : /^\d+(\.\d{1,2})?$/).test(s) &&
      Number(s) <= fields[i][2] &&
      (i !== 1 || Number(s) > 0),
  );
  const [count, gift, budget, cap, rate, fixed, overhead] = values.map((v, i) =>
    Math.round(Number(v) * (i ? 100 : 1)),
  );
  const fee = Math.round((gift * rate) / 10000) + fixed;
  const match = Math.min(cap, gift);
  function calculate(n: number) {
    const direct = n * gift,
      sponsor = Math.min(budget, n * match),
      cost = n * fee + overhead;
    return { direct, sponsor, cost, net: direct + sponsor - cost };
  }
  const { direct, sponsor, cost, net } = calculate(count);
  const minimum = Array.from({ length: 1001 }, (_, i) => i).find(
    (n) => calculate(n).net >= 0,
  );
  const threshold = Array.from({ length: 1001 }, (_, i) => i).find(
    (n) => calculate(n).net >= direct - cost,
  );
  const stress =
    gift <= fee
      ? "Processing consumes each gift. Lower the fees before relying on donor growth."
      : count === 0
        ? "Add donors to compare the matched and unmatched plans."
        : threshold === undefined
          ? ""
          : `With the sponsor, ${threshold} donors would leave ${rm(calculate(threshold).net)}. That reaches the ${rm(direct - cost)} net from ${count} donors without matching. With one fewer donor, the matched plan would leave ${rm(calculate(threshold - 1).net)}.`;
  const brief = [
    "PawImpact · Hypothetical monthly matching plan",
    ...fields.map(([name], i) => name + " = " + values[i]),
    "Direct gifts " + rm(direct),
    "Sponsor contribution " + rm(sponsor),
    "Remaining commitment " + rm(budget - sponsor),
    "Processing " + rm(count * fee),
    "Infrastructure " + rm(overhead),
    "Net without sponsor " + rm(direct - cost),
    "Net with sponsor " + rm(net),
    "Donor sensitivity: " + stress,
    "One gift per donor. Match 1:1 until cap or budget. All gifts eligible with sufficient remaining need. Base comparison holds donor count fixed. No conversion lift assumed. Fees on direct gifts only, rounded per gift. Excludes labor, refunds, tax and sponsor transfer fees. No funds collected.",
  ];
  return (
    <section className="impact" aria-labelledby="impact-title">
      <div className="bar">
        <h2 id="impact-title">What could a match fund?</h2>
        <button
          className="back"
          type="button"
          onClick={() => set(fields.map((f) => f[1]))}
        >
          Reset assumptions
        </button>
      </div>
      <p>
        Plan one month for 1,000 visitors. Change any assumption to see how much
        could remain for care. These are examples, not observed donations or
        provider prices.
      </p>
      <div className="impact-layout">
        <div className="impact-fields">
          {fields.map(([label, , max], i) => (
            <label key={label}>
              {label}
              <input
                inputMode={i ? "decimal" : "numeric"}
                value={values[i]}
                onChange={(e) =>
                  set(values.map((v, j) => (i === j ? e.target.value : v)))
                }
                maxLength={11}
                title={"Maximum " + max}
              />
            </label>
          ))}
        </div>
        {valid ? (
          <div className="projection">
            <div aria-live="polite">
              <small>
                {net >= 0 ? "Available for care" : "Uncovered costs"}
              </small>
              <h2>{rm(Math.abs(net))}</h2>
              <p>Without matching · {rm(direct - cost)} net</p>
            </div>
            <div className="split" aria-hidden="true">
              <span
                style={{
                  width: (100 * direct) / Math.max(1, direct + sponsor) + "%",
                }}
              />
              <span
                style={{
                  width: (100 * sponsor) / Math.max(1, direct + sponsor) + "%",
                }}
              />
            </div>
            <dl>
              {[
                ["Direct gifts", rm(direct)],
                ["Sponsor match", rm(sponsor)],
                ["Unused sponsor budget", rm(budget - sponsor)],
                ["Processing costs", rm(count * fee)],
                ["Infrastructure", rm(overhead)],
              ].map(([key, value]) => (
                <div key={key}>
                  <dt>{key}</dt>
                  <dd>{value}</dd>
                </div>
              ))}
            </dl>
            <p>
              {minimum === undefined
                ? "Costs are not covered at any donor count up to 1,000."
                : "First break-even point · " + minimum + " donors"}
            </p>
            <button
              type="button"
              onClick={() => {
                const a = document.createElement("a");
                a.href = URL.createObjectURL(
                  new Blob([brief.join("\n")], { type: "text/plain" }),
                );
                a.download = "pawimpact-scenario.txt";
                a.click();
                setTimeout(() => URL.revokeObjectURL(a.href), 1000);
              }}
            >
              Save sponsor brief
            </button>
          </div>
        ) : (
          <p role="alert">
            Use 0–1,000 whole donors, a positive gift, a percentage up to 100
            and nonnegative amounts with up to two decimals. Check each field’s
            limit.
          </p>
        )}
      </div>
      {valid && (
        <div className="reports">
          <strong>What if fewer people give?</strong>
          <p>{stress}</p>
          <small>Only the donor count changes in this comparison.</small>
        </div>
      )}
      <details>
        <summary>How the estimate works</summary>
        <p>
          Each donor gives once. The sponsor matches each eligible gift one for
          one until the per-gift cap or fund limit binds. We assume enough
          eligible need. Both scenarios use the same donors, so any increase
          comes from the sponsor. Processing fees apply to direct gifts and
          round to the nearest sen per gift. We subtract infrastructure once.
          Labor, refunds, tax and sponsor transfer costs are excluded.
        </p>
      </details>
    </section>
  );
}
