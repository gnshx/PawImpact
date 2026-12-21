"use client";
import { useEffect, useState, FormEvent } from "react";
import {
  PawPrint,
  HeartHandshake,
  ClipboardCheck,
  House,
  Compass,
  ArrowRight,
} from "lucide-react";
import { Activity, Message } from "./Activity";
import Companions from "./Companions";

const roles = {
  donor: "Discover",
  shelter: "Shelter",
  reviewer: "Review",
  sponsor: "Sponsor",
};
type Role = keyof typeof roles;
type Keys = Record<Role, string>;
type Case = {
  paused?: boolean;
  updates?: { text: string; date: string }[];
  version: number;
  id: string;
  animal: string;
  species: string;
  purpose: string;
  goal: number;
  raised: number;
  status: string;
  reviewed: string;
  why: string;
  evidence?: string;
  reason?: string;
};
type Fund = { budget: number; cap: number; available: number; expires: string };
type Receipt = {
  id: string;
  amount: number;
  estimate: number;
  matched: number;
  status: string;
  campaign: string;
};
const money = (n: number) => "RM " + (n / 100).toFixed(2);
function sen(value: FormDataEntryValue | null) {
  const [whole, fraction = ""] = String(value).split(".");
  return Number(whole + fraction.padEnd(2, "0"));
}
async function api(
  path: string,
  token?: string,
  data?: unknown,
  key?: string,
  method?: string,
) {
  const response = await fetch("/v1/" + path, {
    method: method ?? (data ? "POST" : "GET"),
    cache: "no-store",
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: "Bearer " + token } : {}),
      ...(key ? { "Idempotency-Key": key } : {}),
    },
    body: data ? JSON.stringify(data) : undefined,
  });
  const result = await response.json();
  if (!response.ok)
    throw Error(
      typeof result.detail === "string"
        ? result.detail
        : "Check your entries and try again.",
    );
  return result;
}
function Amount({
  name,
  label,
  value,
}: {
  name: string;
  label: string;
  value: string;
}) {
  return (
    <label>
      {label} (MYR)
      <input
        required
        inputMode="decimal"
        pattern="[0-9]{1,7}([.][0-9]{1,2})?"
        title="Enter a positive amount with up to two decimals"
        name={name}
        defaultValue={value}
      />
    </label>
  );
}
let creating: Promise<Keys> | undefined;
export default function Page() {
  const [keys, setKeys] = useState<Keys>(),
    [role, setRole] = useState<Role>("donor"),
    [editing, setEditing] = useState<Case>(),
    [generation, bump] = useState(0),
    [search, setSearch] = useState(""),
    [items, setItems] = useState([]),
    [issues, setIssues] = useState([]),
    [mixed, setMixed] = useState(false),
    [estimate, setEstimate] = useState<{
      estimate: number;
      arrival: number[];
      balanced: number[];
    }>(),
    [rows, setRows] = useState<Case[]>([]),
    [fund, setFund] = useState<Fund>(),
    [selected, select] = useState<Case>(),
    [receipt, setReceipt] = useState<Receipt>(),
    [pref, setPref] = useState(""),
    [busy, setBusy] = useState(true),
    [error, setError] = useState(""),
    [notice, setNotice] = useState("");
  async function run(fn: () => Promise<void>) {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await fn();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Please retry");
    } finally {
      setBusy(false);
    }
  }
  async function load(k: Keys, r: Role, p = pref, m = mixed) {
    setItems(await api("dashboard", k[r]));
    if (r === "reviewer")
      setIssues(await api("review/reconciliation/run", k[r], {}));
    if (r === "sponsor") setFund(await api("sponsor/funds", k[r]));
    else
      setRows(
        await api(
          r === "donor" ? "campaigns?preference=" + p + "&mixed=" + m : "work",
          k[r],
        ),
      );
  }
  useEffect(() => {
    run(async () => {
      const saved = sessionStorage.getItem("demo");
      const k: Keys = saved
        ? JSON.parse(saved)
        : await (creating ??= api("demo", undefined, {}));
      sessionStorage.setItem("demo", JSON.stringify(k));
      setKeys(k);
      await load(k, "donor");
      const pending = sessionStorage.getItem("checkout");
      if (pending) {
        const c = JSON.parse(pending);
        const result = await api("contributions/" + c.id, k.donor);
        select(c.row);
        setReceipt(result);
      }
    });
  }, []);
  function go(r: Role) {
    if (!keys) return;
    setEditing(undefined);
    setSearch("");
    setItems([]);
    setIssues([]);
    setEstimate(undefined);
    setRole(r);
    setRows([]);
    select(undefined);
    setReceipt(undefined);
    run(() => load(keys, r));
  }
  function write(path: string, data: unknown, message: string) {
    run(async () => {
      await api(path, keys![role], data);
      await load(keys!, role);
      setNotice(message);
    });
  }
  function draft(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const fields = new FormData(e.currentTarget);
    run(async () => {
      const body = Object.fromEntries(fields);
      delete body.file;
      const file = fields.get("file");
      if (file instanceof File && file.name) {
        if (file.size > 2000 || !file.name.toLowerCase().endsWith(".txt"))
          throw Error("Use a .txt estimate under 2,001 bytes.");
        const headers = { Authorization: "Bearer " + keys!.shelter };
        const response = await fetch("/v1/assets/uploads", {
          method: "POST",
          headers: { ...headers, "Content-Type": "text/plain" },
          body: file,
        });
        if (!response.ok)
          throw Error("Estimate rejected. Use 5–500 plain text characters.");
        const stored = await fetch("/v1/assets/" + (await response.json()).id, {
          headers,
          cache: "no-store",
        });
        if (!stored.ok) throw Error("Estimate expired.");
        body.evidence = await stored.text();
      }
      await api(
        "shelter/campaigns" + (editing ? "/" + editing.id + "/draft" : ""),
        keys!.shelter,
        { ...body, goal: sen(fields.get("goal")), version: editing?.version },
        undefined,
        editing ? "PATCH" : "POST",
      );
      setEditing(undefined);
      bump((n) => n + 1);
      await load(keys!, "shelter");
      setNotice("Draft saved. Check the estimate and submit below.");
    });
  }
  function checkout(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const amount = sen(new FormData(e.currentTarget).get("amount"));
    run(async () => {
      const body = { campaign: selected!.id, amount };
      const name = JSON.stringify(body);
      const key = sessionStorage.getItem(name) || crypto.randomUUID();
      sessionStorage.setItem(name, key);
      const result = await api("contributions/intents", keys!.donor, body, key);
      sessionStorage.setItem(
        "checkout",
        JSON.stringify({ id: result.id, row: selected }),
      );
      sessionStorage.removeItem(name);
      setReceipt(result);
    });
  }
  function simulate(action = "simulate") {
    run(async () => {
      const result = await api(
        "contributions/" + receipt!.id + "/" + action,
        keys!.donor,
        {},
      );
      if (result.status === "conflict")
        throw Error("Conflicting event recorded for review.");
      setReceipt(result);
      await load(keys!, "donor");
    });
  }
  function finish() {
    sessionStorage.removeItem("checkout");
    go("donor");
  }
  const visible = rows.filter((c) =>
    (c.animal + " " + c.purpose)
      .toLowerCase()
      .includes(search.trim().toLowerCase()),
  );
  return (
    <>
      <header>
        <div>
          <b>
            <PawPrint /> PawImpact
          </b>
          <nav aria-label="Demo roles">
            {(Object.keys(roles) as Role[]).map((r, i) => {
              const Icon = [Compass, House, ClipboardCheck, HeartHandshake][i];
              return (
                <button
                  key={r}
                  disabled={busy || !keys}
                  aria-pressed={r === role}
                  onClick={() => go(r)}
                >
                  <Icon size={18} />
                  {roles[r]}
                </button>
              );
            })}
          </nav>
        </div>
      </header>
      <main>
        <aside>
          Independent sandbox · Synthetic cases only · No real money or fees
        </aside>
        {role === "donor" && !selected && (
          <section className="hero">
            <div>
              <h1>Help rescue animals get the care they need.</h1>
              <p>
                Follow a shelter’s care plan from private review to a simulated
                contribution.
              </p>
              <button disabled={busy || !keys} onClick={() => go("shelter")}>
                Start a fundraiser <ArrowRight size={18} />
              </button>
            </div>
            <Companions />
          </section>
        )}
        {error && (
          <p role="alert">
            {error} <button onClick={() => location.reload()}>Retry</button>
            {error === "Open a new demo" && (
              <button
                onClick={() => {
                  sessionStorage.clear();
                  location.reload();
                }}
              >
                New exercise
              </button>
            )}
          </p>
        )}
        <div role="status">{busy ? "Loading…" : notice}</div>
        <fieldset disabled={busy || !keys}>
          {selected && <h1>Care plan</h1>}
          {role === "shelter" && (
            <>
              <h1>Plan a rescue</h1>
              <form key={editing?.id ?? generation} onSubmit={draft}>
                <h2>Demo shelter · {editing ? "Edit draft" : "New case"}</h2>
                <label>
                  Animal name
                  <input
                    required
                    maxLength={60}
                    name="animal"
                    defaultValue={editing?.animal}
                  />
                </label>
                <label>
                  Species
                  <select name="species" defaultValue={editing?.species}>
                    <option>Cat</option>
                    <option>Dog</option>
                  </select>
                </label>
                <label>
                  Care plan and single budget item
                  <textarea
                    name="purpose"
                    defaultValue={editing?.purpose}
                    required
                    minLength={3}
                    maxLength={400}
                  />
                </label>
                <Amount
                  name="goal"
                  label="Funding goal"
                  value={editing ? (editing.goal / 100).toFixed(2) : "100"}
                />
                <label>
                  Private estimate · fictional text only
                  <textarea
                    name="evidence"
                    defaultValue={editing?.evidence}
                    minLength={5}
                    maxLength={500}
                  />
                </label>
                <label>
                  Or replace the estimate with a fictional .txt file (5–500
                  characters)
                  <input type="file" name="file" accept=".txt" />
                </label>
                <button>{editing ? "Save changes" : "Save draft"}</button>
                {editing && (
                  <button
                    type="button"
                    className="back"
                    onClick={() => setEditing(undefined)}
                  >
                    Cancel editing
                  </button>
                )}
              </form>
              <h2>Your campaigns</h2>
              <Activity
                role={role}
                items={items}
                issues={issues}
                write={write}
              />
            </>
          )}
          {role === "reviewer" && (
            <>
              <h1>Review queue</h1>
              <Activity
                role={role}
                items={items}
                issues={issues}
                write={write}
              />
            </>
          )}
          {role === "sponsor" && (
            <>
              <h1>Matching fund</h1>
              <Activity
                role={role}
                items={items}
                issues={issues}
                write={write}
              />
              {fund ? (
                <article>
                  <h2>{money(fund.available)} available</h2>
                  <p>
                    {money(fund.budget - fund.available)} settled of{" "}
                    {money(fund.budget)} committed
                  </p>
                  <p>
                    1:1 up to {money(fund.cap)} per contribution · Ends{" "}
                    {new Date(fund.expires).toLocaleString()}
                  </p>
                </article>
              ) : (
                <form
                  onChange={() => setEstimate(undefined)}
                  onSubmit={(e) => {
                    e.preventDefault();
                    const f = new FormData(e.currentTarget);
                    write(
                      "sponsor/funds",
                      { budget: sen(f.get("budget")), cap: sen(f.get("cap")) },
                      "Simulated fund active",
                    );
                  }}
                >
                  <p>
                    Match all approved cases 1:1 for 24 hours, limited by the
                    remaining goal and budget. One simulated fund per exercise.
                  </p>
                  <Amount name="budget" label="Budget" value="50" />
                  <Amount name="cap" label="Cap per contribution" value="10" />
                  <button
                    type="button"
                    className="back"
                    onClick={(e) => {
                      const form = e.currentTarget.form!;
                      if (!form.reportValidity()) return;
                      const f = new FormData(form);
                      run(async () =>
                        setEstimate(
                          await api("sponsor/preview", keys!.sponsor, {
                            budget: sen(f.get("budget")),
                            cap: sen(f.get("cap")),
                          }),
                        ),
                      );
                    }}
                  >
                    Preview match
                  </button>
                  {estimate !== undefined && (
                    <p>
                      For RM 20 against a RM 100 gap, the estimated match is{" "}
                      {money(estimate.estimate)}. No budget reserved.
                      <br />
                      Ten identical synthetic cases would receive the following
                      matches in MYR.
                      <br />
                      Arrival order ·{" "}
                      {estimate.arrival
                        .map((v) => (v / 100).toFixed(2))
                        .join(", ")}
                      <br />
                      Max-min preview only ·{" "}
                      {estimate.balanced
                        .map((v) => (v / 100).toFixed(2))
                        .join(", ")}
                    </p>
                  )}
                  <button>Activate simulated fund</button>
                </form>
              )}
            </>
          )}
          {role === "donor" && !selected && (
            <>
              <Activity
                role={role}
                items={items}
                issues={issues}
                write={write}
              />
              <div className="bar">
                <h2>Open campaigns</h2>
                <label>
                  <input
                    style={{ width: 22 }}
                    type="checkbox"
                    checked={mixed}
                    onChange={(e) => {
                      const m = e.target.checked;
                      setMixed(m);
                      run(() => load(keys!, "donor", pref, m));
                    }}
                  />
                  Show both species in top five
                </label>
                <label>
                  Search
                  <input
                    type="search"
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                  />
                </label>
                <label>
                  Prefer
                  <select
                    value={pref}
                    onChange={(e) => {
                      const p = e.target.value;
                      setPref(p);
                      run(() => load(keys!, "donor", p));
                    }}
                  >
                    <option value="">All animals</option>
                    <option>Dog</option>
                    <option>Cat</option>
                  </select>
                </label>
              </div>
            </>
          )}
          {role !== "sponsor" &&
            !selected &&
            !busy &&
            !visible.length &&
            !error && (
              <article>
                {role === "donor"
                  ? search
                    ? "No matching cases. Clear your search to see all campaigns."
                    : "No open campaigns yet. Save a case in Shelter, submit it, then approve it in Review."
                  : role === "reviewer"
                    ? "No estimates waiting for review."
                    : "No drafts yet."}
              </article>
            )}
          <div className="grid">
            {(role === "sponsor" ? [] : selected ? [selected] : visible).map(
              (c) => (
                <article key={c.id}>
                  <small>
                    Demo shelter · {c.species} · {c.status || "Published"}
                  </small>
                  <h2>{c.animal}</h2>
                  <p>{c.purpose}</p>
                  {c.paused && <p>Paused for review</p>}
                  {c.updates?.map((update, i) => (
                    <p key={i}>
                      Update · {new Date(update.date).toLocaleDateString()} ·{" "}
                      {update.text}
                    </p>
                  ))}
                  {((role === "shelter" && c.status === "published") ||
                    (role === "donor" && !selected)) && (
                    <Message
                      id={c.id}
                      shelter={role === "shelter"}
                      write={write}
                    />
                  )}
                  {c.reviewed && (
                    <p>
                      Evidence reviewed on{" "}
                      {new Date(c.reviewed).toLocaleDateString()}
                    </p>
                  )}
                  {!receipt && (
                    <>
                      <progress
                        value={c.raised}
                        max={c.goal}
                        aria-label="Simulated funding"
                      />
                      <p>
                        {money(c.raised)} confirmed of {money(c.goal)} ·{" "}
                        {money(c.goal - c.raised)} left
                      </p>
                    </>
                  )}
                  {c.evidence && <p>Private estimate · {c.evidence}</p>}
                  {c.reason && <p>Review · {c.reason}</p>}
                  {role === "shelter" && c.status === "draft" && !editing && (
                    <>
                      <button
                        className="back"
                        onClick={() => {
                          setEditing(c);
                          window.scrollTo(0, 0);
                        }}
                      >
                        Edit draft
                      </button>
                      <button
                        className="back"
                        onClick={() => {
                          if (confirm("Discard this draft?"))
                            run(async () => {
                              await api(
                                "shelter/campaigns/" +
                                  c.id +
                                  "/draft?version=" +
                                  c.version,
                                keys!.shelter,
                                undefined,
                                undefined,
                                "DELETE",
                              );
                              await load(keys!, role);
                            });
                        }}
                      >
                        Discard draft
                      </button>
                      <button
                        onClick={() =>
                          write(
                            "shelter/campaigns/" + c.id + "/submit",
                            {},
                            "Submitted. Switch to Review.",
                          )
                        }
                      >
                        Submit for review
                      </button>
                    </>
                  )}
                  {role === "reviewer" && (
                    <form
                      onSubmit={(e) => {
                        e.preventDefault();
                        const f = new FormData(e.currentTarget);
                        write(
                          "review/revisions/" + c.id + "/decision",
                          Object.fromEntries(f),
                          "Decision recorded.",
                        );
                      }}
                    >
                      <label>
                        Decision
                        <select name="decision">
                          <option value="published">Approve and publish</option>
                          <option value="rejected">Reject</option>
                        </select>
                      </label>
                      <label>
                        Reason
                        <input
                          name="reason"
                          minLength={3}
                          required
                          maxLength={200}
                        />
                      </label>
                      <button>Record decision</button>
                    </form>
                  )}
                  {role === "donor" && !selected && (
                    <>
                      <p>Why recommended? {c.why}</p>
                      <button onClick={() => select(c)}>View care plan</button>
                    </>
                  )}
                  {selected && !receipt && (
                    <form onSubmit={checkout}>
                      <Amount
                        name="amount"
                        label="Simulated contribution"
                        value="20"
                      />
                      <button>Review contribution</button>
                    </form>
                  )}
                  {receipt && (
                    <>
                      <h3>
                        {receipt.status === "pending"
                          ? "Review simulation"
                          : receipt.status === "review"
                            ? "Manual review required · No funding posted"
                            : receipt.status === "failed"
                              ? "Simulation declined · Nothing posted"
                              : receipt.status === "refunded"
                                ? "Simulation refunded · Contribution and match reversed"
                                : "Confirmed simulation"}
                      </h3>
                      <p>Reference {receipt.id}</p>
                      <p>Contribution {money(receipt.amount)}</p>
                      {receipt.status === "pending" && (
                        <p>
                          Estimated match {money(receipt.estimate)} · Unreserved
                          until confirmation. Limited by sponsor budget, cap and
                          remaining need.
                        </p>
                      )}
                      {receipt.status === "confirmed" && (
                        <p>
                          Settled match {money(receipt.matched)} · Total{" "}
                          {money(receipt.amount + receipt.matched)}
                        </p>
                      )}
                      {receipt.status === "confirmed" && (
                        <button
                          className="back"
                          onClick={() => simulate("refund")}
                        >
                          Simulate full refund
                        </button>
                      )}
                      {receipt.status === "pending" && (
                        <button
                          className="back"
                          onClick={() => simulate("decline")}
                        >
                          Simulate decline
                        </button>
                      )}
                      {["confirmed", "pending"].includes(receipt.status) && (
                        <button onClick={() => simulate()}>
                          {receipt.status === "pending"
                            ? "Confirm simulation"
                            : "Replay confirmation"}
                        </button>
                      )}
                    </>
                  )}
                  {selected && (
                    <button className="back" onClick={finish}>
                      Back to campaigns
                    </button>
                  )}
                </article>
              ),
            )}
          </div>
        </fieldset>
      </main>
    </>
  );
}
