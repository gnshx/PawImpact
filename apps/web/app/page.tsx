"use client";
import { Account } from "./Account";
import {
  Community,
  CommunityLink,
  Advice,
  DraftTools,
  Journey,
  CampaignTranslation,
  Reports,
} from "./Tools";
import { Impact } from "./Impact";
import { Lab } from "./Lab";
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
import { Picture, LinkPanel, Category, Budget, terms } from "./Campaign";
import Companions from "./Companions";

const standalone = process.env.NEXT_PUBLIC_BROWSER_DEMO === "1";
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
  photo_alt?: string;
  share_id?: string;
  revision_id?: string;
  availability?: string;
  beneficiary: string;
  story: string;
  category: string;
  days: number;
  deadline?: string;
  milestones: {
    label: string;
    amount: number;
    weight?: number;
    minimum?: number;
    partial?: boolean;
  }[];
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
type Fund = {
  ratio: number;
  campaign_cap?: number;
  category: string;
  budget: number;
  cap: number;
  available: number;
  expires: string;
};
type Receipt = {
  stripe_test?: boolean;
  terms?: Pick<Fund, "cap" | "ratio" | "category" | "campaign_cap" | "expires">;
  returned_at?: string;
  posted?: string;
  refunded_at?: string;
  expires: string;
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
  if (standalone)
    return (await import("./browser")).simulate(path, token, data, key, method);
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
let joining: Promise<{ token: string; campaign: string }> | undefined;
let creating: Promise<Keys> | undefined;
export default function Page() {
  const [following, setFollowing] = useState<
    {
      id: string;
      animal: string;
      unread: boolean;
      status: string;
      latest?: { text: string; date: string };
    }[]
  >([]);
  function updateFollow(id?: string, action?: string) {
    run(async () =>
      setFollowing(
        await api(
          "following" + (id ? "/" + id + "/" + action : ""),
          keys!.donor,
          id ? {} : undefined,
        ),
      ),
    );
  }
  const [unfundedOnly, setUnfundedOnly] = useState(false);
  const [guest, setGuest] = useState(""),
    [sort, setSort] = useState("recommended"),
    [filter, setFilter] = useState("All");
  const [approved, setApproved] = useState(false);
  const [member, setMember] = useState<Role | null>(null);
  const checkoutKey = member ? "pilot-receipt" : "checkout-v2" + guest;
  const [keys, setKeys] = useState<Keys>(),
    [role, setRole] = useState<Role>("donor"),
    [editing, setEditing] = useState<Case>(),
    [generation, bump] = useState(0),
    [search, setSearch] = useState(""),
    [items, setItems] = useState([]),
    [audit, setAudit] = useState<
      {
        id: string;
        at: string;
        action: string;
        animal: string;
        reason?: string;
      }[]
    >([]),
    [issues, setIssues] = useState([]),
    [mixed, setMixed] = useState(false),
    [estimate, setEstimate] = useState<{
      estimate: number;
      arrival: number[];
      balanced: number[];
      cases: number;
      plans: {
        policy: string;
        completed: number;
        spent: number;
        weight: number;
      }[];
    }>(),
    [rows, setRows] = useState<Case[]>([]),
    [fund, setFund] = useState<Fund>(),
    [selected, select] = useState<Case>(),
    [receipt, setReceipt] = useState<Receipt>(),
    [pref, setPref] = useState(""),
    [busy, setBusy] = useState(true),
    [error, setError] = useState(""),
    [notice, setNotice] = useState("");
  const followed = following.find((item) => item.id === selected?.id);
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
    await Promise.all([
      api("dashboard", k[r]).then(setItems),
      r === "reviewer"
        ? api("review/reconciliation/run", k[r], {}).then(setIssues)
        : null,
      r === "reviewer" ? api("review/audit", k[r]).then(setAudit) : null,
      (async () => {
        if (r === "sponsor") setFund(await api("sponsor/funds", k[r]));
        else if (r !== "donor") setRows(await api("work", k[r]));
        else if (guest) select(await api("campaigns/" + selected!.id, k.donor));
        else {
          if (!standalone) setFollowing(await api("following", k.donor));
          const all: Case[] = [];
          for (;;) {
            const page = await api(
              "campaigns?preference=" +
                p +
                "&mixed=" +
                m +
                "&offset=" +
                all.length,
              k.donor,
            );
            all.push(...page);
            if (page.length < 50) break;
          }
          setRows(all);
        }
      })(),
    ]);
  }
  async function reopen(id: string, campaign: string, k: Keys, key: string) {
    const row = await api("campaigns/" + campaign, k.donor);
    const result = await api("contributions/" + id, k.donor);
    sessionStorage.setItem(key, JSON.stringify({ id, campaign }));
    select(row);
    setReceipt(result);
  }
  const [community, setCommunity] = useState("");
  useEffect(() => {
    if (location.search === "?stripe=return") {
      const saved = sessionStorage.getItem("stripe-guest");
      window.history.replaceState(
        null,
        "",
        saved && /^[a-f0-9-]{36}$/i.test(saved) ? "/#share=" + saved : "/",
      );
      sessionStorage.removeItem("stripe-guest");
    }
    const reload = () => location.reload();
    window.addEventListener("hashchange", reload);
    if (!standalone && location.hash.startsWith("#community=")) {
      setCommunity(location.hash.slice(11) || "invalid");
      return () => window.removeEventListener("hashchange", reload);
    }
    const link =
      !standalone && location.hash.startsWith("#share=")
        ? location.hash.slice(7) || "invalid"
        : "";
    setGuest(link);
    run(async () => {
      let k: Keys;
      const pilot = !standalone && !link && sessionStorage.getItem("pilot");
      if (pilot) {
        const { role: r, token }: { role: Role; token: string } =
          JSON.parse(pilot);
        setRole(r);
        setMember(r);
        if (r === "sponsor")
          setApproved((await api("accounts/sponsor", token)).approved);
        k = { donor: "", reviewer: "", shelter: "", sponsor: "", [r]: token };
        await load(k, r);
        setKeys(k);
        const pending = sessionStorage.getItem("pilot-receipt");
        if (r === "donor" && pending) {
          const c = JSON.parse(pending);
          await reopen(c.id, c.campaign, k, "pilot-receipt");
        }
        return;
      }
      if (link) {
        if (!/^[a-f0-9-]{36}$/i.test(link)) throw Error("Invalid donor link.");
        const saved = sessionStorage.getItem("supporter" + link);
        const info = saved
          ? JSON.parse(saved)
          : await (joining ??= api("shared/" + link, undefined, {}));
        sessionStorage.setItem("supporter" + link, JSON.stringify(info));
        k = { donor: info.token, sponsor: "", reviewer: "", shelter: "" };
        const detail = await api("campaigns/" + info.campaign, k.donor);
        setItems(await api("dashboard", k.donor));
        select(detail);
      } else {
        const saved = sessionStorage.getItem("demo-v2");
        k = saved
          ? JSON.parse(saved)
          : await (creating ??= api("demo", undefined, {}));
        sessionStorage.setItem("demo-v2", JSON.stringify(k));
        await load(k, "donor");
      }
      setKeys(k);
      const pending = sessionStorage.getItem("checkout-v2" + link);
      if (pending) {
        const c = JSON.parse(pending);
        await reopen(c.id, c.campaign ?? c.row.id, k, "checkout-v2" + link);
      }
    });
    return () => window.removeEventListener("hashchange", reload);
  }, []);
  const [planning, planImpact] = useState(false);
  function go(r: Role, explore = false) {
    planImpact(explore);
    if (!keys) return;
    setEditing(undefined);
    setSearch("");
    setSort("recommended");
    setFilter("All");
    setUnfundedOnly(false);
    setItems([]);
    setIssues([]);
    setAudit([]);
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
      delete body.line;
      delete body.cost;
      delete body.weight;
      delete body.partial;
      delete body.minimum;
      const milestones = fields.getAll("line").map((label, i) => ({
        label,
        amount: sen(fields.getAll("cost")[i]),
        weight: Number(fields.getAll("weight")[i]),
        minimum: sen(fields.getAll("minimum")[i]),
        partial: fields.getAll("partial")[i] === "yes",
      }));
      if (
        milestones.length &&
        milestones.reduce((n, m) => n + m.amount, 0) !== sen(fields.get("goal"))
      )
        throw Error("Budget items must add up to the funding goal.");
      const file = fields.get("file");
      if (file instanceof File && file.name) {
        if (file.size > 2000 || !file.name.toLowerCase().endsWith(".txt"))
          throw Error("Use a .txt estimate under 2,001 bytes.");
        if (standalone) {
          body.evidence = await file.text();
        } else {
          const headers = { Authorization: "Bearer " + keys!.shelter };
          const response = await fetch("/v1/assets/uploads", {
            method: "POST",
            headers: { ...headers, "Content-Type": "text/plain" },
            body: file,
          });
          if (!response.ok)
            throw Error("Estimate rejected. Use 5–500 plain text characters.");
          const stored = await fetch(
            "/v1/assets/" + (await response.json()).id,
            {
              headers,
              cache: "no-store",
            },
          );
          if (!stored.ok) throw Error("Estimate expired.");
          body.evidence = await stored.text();
        }
      }
      await api(
        "shelter/campaigns" + (editing ? "/" + editing.id + "/draft" : ""),
        keys!.shelter,
        {
          ...body,
          milestones,
          days: Number(fields.get("days")),
          goal: sen(fields.get("goal")),
          version: editing?.version,
        },
        undefined,
        editing ? "PATCH" : "POST",
      );
      setEditing(undefined);
      setUnfundedOnly(false);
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
        checkoutKey,
        JSON.stringify({ id: result.id, campaign: selected!.id }),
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
    sessionStorage.removeItem(checkoutKey);
    if (guest) {
      setReceipt(undefined);
      run(() => load(keys!, "donor"));
      return;
    }
    go("donor");
  }
  if (community)
    return (
      <Community
        links={community}
        resolve={(ids) => api("community", undefined, ids)}
      />
    );
  const unfunded = (c: Case) =>
    c.availability === "published" && c.raised === 0;
  const visible = rows.filter(
    (c) =>
      (!unfundedOnly || unfunded(c)) &&
      (filter === "All" || filter === c.category) &&
      (c.animal + " " + c.purpose + " " + c.beneficiary)
        .toLowerCase()
        .includes(search.trim().toLowerCase()),
  );
  if (sort === "gap")
    visible.sort((a, b) => b.goal - b.raised - (a.goal - a.raised));
  if (sort === "newest")
    visible.sort((a, b) => Date.parse(b.reviewed) - Date.parse(a.reviewed));
  const history = (
    <Activity
      role={role}
      items={items}
      issues={issues}
      write={write}
      openReceipt={(id, campaign) =>
        run(() => reopen(id, campaign, keys!, checkoutKey))
      }
    />
  );
  return (
    <>
      <header>
        <div>
          <b>
            <PawPrint /> PawImpact
          </b>
          {!guest && !member && keys && (
            <nav aria-label="Demo roles">
              {(Object.keys(roles) as Role[]).map((r, i) => {
                const Icon = [Compass, House, ClipboardCheck, HeartHandshake][
                  i
                ];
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
          )}
        </div>
      </header>
      <main>
        <aside>
          {standalone
            ? "Browser demo · All roles share this tab · Data stays in this tab"
            : "Independent sandbox"}{" "}
          · Synthetic cases only · No real money or fees
        </aside>
        {!standalone && !guest && (
          <Account
            member={member || ""}
            call={(path, data) => api(path, undefined, data)}
            logout={async () => {
              if (keys && member)
                await api("accounts/logout", keys[member], {});
              sessionStorage.removeItem("pilot");
              sessionStorage.removeItem("pilot-receipt");
              location.reload();
            }}
          />
        )}
        {!member && role === "donor" && !guest && !selected && (
          <section className="hero">
            <div>
              <h1>Make a matching fund go further.</h1>
              <p>
                Try a fictional rescue from review to receipt, or compare five
                ways to share a sponsor’s budget across care plans.
              </p>
              <div className="hero-actions">
                <button disabled={busy || !keys} onClick={() => go("shelter")}>
                  Start a fundraiser <ArrowRight size={18} />
                </button>
                {!standalone && (
                  <button
                    disabled={busy || !keys}
                    className="back"
                    onClick={() => go("sponsor", true)}
                  >
                    Explore sponsor impact
                  </button>
                )}
              </div>
            </div>
            <Companions />
          </section>
        )}
        {error && (
          <p role="alert">
            {guest && error === "Open a new demo"
              ? "This link is unavailable or expired."
              : error}{" "}
            <button onClick={() => location.reload()}>Retry</button>
            {!guest && error === "Open a new demo" && (
              <button
                onClick={() => {
                  sessionStorage.removeItem("pilot");
                  sessionStorage.removeItem("pilot-receipt");
                  sessionStorage.removeItem("demo-v2");
                  sessionStorage.removeItem("checkout-v2");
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
          {guest && history}
          {role === "shelter" && (
            <>
              <h1>Plan a rescue</h1>
              <form key={editing?.id ?? generation} onSubmit={draft}>
                <h2>Demo shelter · {editing ? "Edit draft" : "New case"}</h2>
                {!editing && !member && (
                  <details className="reports">
                    <summary>Try a fictional case</summary>
                    <p>
                      Load Clover’s RM100 meal plan. Save the draft, submit it,
                      then open Review to check the private estimate. After
                      approval, activate a fund in Sponsor and open Discover to
                      try a gift.
                    </p>
                    <button
                      type="button"
                      className="back"
                      onClick={(e) => {
                        const form = e.currentTarget.form!;
                        const values = {
                          animal: "Clover",
                          purpose:
                            "Two weeks of recovery meals at the shelter.",
                          evidence:
                            "Fictional estimate for fourteen meal packs, RM100 total.",
                          category: "Food",
                          goal: "100",
                          species: "Cat",
                          beneficiary: "Demo shelter",
                        };
                        if (
                          form.querySelector('[name="line"]') ||
                          Object.entries({
                            goal: "100",
                            category: "General",
                            species: "Cat",
                            beneficiary: "Demo shelter",
                          }).some(
                            ([key, value]) =>
                              (form.elements.namedItem(key) as HTMLInputElement)
                                .value !== value,
                          ) ||
                          [
                            "animal",
                            "purpose",
                            "story",
                            "evidence",
                            "file",
                          ].some(
                            (k) =>
                              (form.elements.namedItem(k) as HTMLInputElement)
                                .value,
                          )
                        ) {
                          setNotice(
                            "Use a blank draft to load the sample. Your work is unchanged.",
                          );
                          return;
                        }
                        for (const [k, v] of Object.entries(values))
                          (
                            form.elements.namedItem(k) as HTMLInputElement
                          ).value = v;
                        setNotice(
                          "Fictional example loaded. Check the fields before saving.",
                        );
                      }}
                    >
                      Load Clover’s meal plan
                    </button>
                  </details>
                )}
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
                  Beneficiary
                  <input
                    name="beneficiary"
                    defaultValue={editing?.beneficiary ?? "Demo shelter"}
                    required
                    minLength={2}
                    maxLength={80}
                  />
                </label>
                <Category value={editing?.category} />
                <label>
                  Days after approval
                  <input
                    name="days"
                    type="number"
                    min="1"
                    max="90"
                    required
                    defaultValue={editing?.days ?? 30}
                  />
                </label>
                <label>
                  Rescue story (optional)
                  <textarea
                    name="story"
                    maxLength={1200}
                    defaultValue={editing?.story}
                  />
                </label>
                <label>
                  Care plan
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
                <Budget initial={editing?.milestones} />
                <DraftTools />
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
              {!standalone && <CommunityLink rows={visible} />}
              {!standalone && (
                <Reports load={() => api("insights", keys!.shelter)} />
              )}
              <label>
                <input
                  type="checkbox"
                  checked={unfundedOnly}
                  onChange={(e) => setUnfundedOnly(e.target.checked)}
                />{" "}
                Only open cases with zero net funding (
                {rows.filter(unfunded).length})
              </label>
              {unfundedOnly && (
                <p>
                  Includes fully refunded cases. Pending contributions do not
                  count. The CSV includes only the cases shown.
                </p>
              )}
              {visible.length > 0 && (
                <button
                  className="back"
                  onClick={() => {
                    const csv = [
                      [
                        "Case",
                        "Animal",
                        "Beneficiary",
                        "Category",
                        "Status",
                        "Goal (sen)",
                        "Raised (sen)",
                      ],
                      ...visible.map((c) => [
                        c.id,
                        c.animal,
                        c.beneficiary,
                        c.category,
                        c.availability || c.status,
                        c.goal,
                        c.raised,
                      ]),
                    ]
                      .map((row) =>
                        row
                          .map((value) => {
                            const raw = String(value);
                            return (
                              '"' +
                              (/^[\s]*[=+@-]/.test(raw) ? "'" : "") +
                              raw.replaceAll('"', '""') +
                              '"'
                            );
                          })
                          .join(","),
                      )
                      .join("\r\n");
                    const a = document.createElement("a");
                    a.href = URL.createObjectURL(
                      new Blob([csv], { type: "text/csv;charset=utf-8" }),
                    );
                    a.download = "pawimpact-sandbox.csv";
                    a.click();
                    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
                  }}
                >
                  Export campaigns CSV
                </button>
              )}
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
              <details>
                <summary>Recent decisions and payments</summary>
                <p>
                  Payment events sync each minute. Reopen Review to refresh the
                  latest 100 actions.
                </p>
                {audit.map((event, i) => (
                  <p key={i}>
                    {new Date(event.at).toLocaleString()} · {event.animal} ·{" "}
                    {event.action} {event.reason} · {event.id}
                  </p>
                ))}
              </details>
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
              {!standalone && (
                <>
                  <button
                    className="back"
                    aria-expanded={planning}
                    onClick={() => planImpact(!planning)}
                  >
                    {planning
                      ? "Hide monthly planner"
                      : "Plan a month of matching"}
                  </button>
                  {planning && (
                    <>
                      <Impact />
                      <p>
                        Next, open the fundraising intelligence lab to see which
                        care items a limited daily budget could cover. Monthly
                        assumptions stay separate from the lab and checkout.
                      </p>
                    </>
                  )}
                </>
              )}
              {member === "sponsor" && (
                <section className="reports">
                  <h2>Pilot sponsor review</h2>
                  <p>
                    {approved
                      ? "Approved for simulated fund activation."
                      : "Awaiting operator approval. You can preview allocations while the operator checks your organization and authorization."}
                  </p>
                  <button
                    className="back"
                    onClick={() =>
                      run(async () =>
                        setApproved(
                          (await api("accounts/sponsor", keys!.sponsor))
                            .approved,
                        ),
                      )
                    }
                  >
                    Refresh approval
                  </button>
                </section>
              )}
              {!standalone && (
                <Reports sponsor load={() => api("insights", keys!.sponsor)} />
              )}
              {!standalone && (
                <Lab
                  simulate={(body) => api("sponsor/lab", keys!.sponsor, body)}
                />
              )}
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
                    {fund.category} · {fund.ratio / 100}%{" "}
                    {fund.campaign_cap &&
                      "· " + money(fund.campaign_cap) + " per case"}{" "}
                    · up to {money(fund.cap)} per contribution · Ends{" "}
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
                      terms(f, sen),
                      "Simulated fund active",
                    );
                  }}
                >
                  <p>
                    Matches are limited by the remaining goal and budget. One
                    simulated fund per exercise.
                  </p>
                  <Category all value="All" />
                  <label>
                    Match rate
                    <select name="ratio" defaultValue="10000">
                      <option value="10000">100%</option>
                      <option value="5000">50%</option>
                      <option value="2500">25%</option>
                    </select>
                  </label>
                  <label>
                    Duration in hours
                    <input
                      type="number"
                      name="hours"
                      min="1"
                      max="24"
                      required
                      defaultValue={24}
                    />
                  </label>
                  <label>
                    Optional cap per case (MYR)
                    <input
                      name="campaign_cap"
                      inputMode="decimal"
                      pattern="[0-9]{1,7}([.][0-9]{1,2})?"
                    />
                  </label>
                  <Amount name="budget" label="Budget" value="50" />
                  <Amount name="cap" label="Cap per contribution" value="10" />
                  <button
                    type="button"
                    className="back"
                    onClick={(e) => {
                      const form = e.currentTarget.form!;
                      if (!form.reportValidity()) return;
                      const f = new FormData(form);
                      run(async () => {
                        const body = terms(f, sen);
                        const [example, batch] = await Promise.all([
                          api("sponsor/preview", keys!.sponsor, body),
                          standalone
                            ? { cases: 0, plans: [] }
                            : api("sponsor/milestones", keys!.sponsor, body),
                        ]);
                        setEstimate({ ...example, ...batch });
                      });
                    }}
                  >
                    Preview match
                  </button>
                  {estimate !== undefined && (
                    <p>
                      For an eligible RM 20 against a RM 100 gap, the estimated
                      match is {money(estimate.estimate)}. No budget reserved.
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
                  {!standalone && estimate && (
                    <section>
                      <h3>Reviewed milestone comparison</h3>
                      <p>
                        Assume one RM20 gift per eligible itemized case, in
                        approval order. Compare the next incomplete item across{" "}
                        {estimate.cases} cases. These plans never change
                        checkout.
                      </p>
                      {estimate.plans.map((row, i) => (
                        <p key={row.policy}>
                          <b>
                            {row.policy} ·{" "}
                            {
                              [
                                "Arrival",
                                "Max-min",
                                "Most completions",
                                "Highest total weight",
                                "Adaptive reserve",
                              ][i]
                            }
                          </b>
                          {row.completed} complete · weight {row.weight} ·{" "}
                          {money(row.spent)} allocated
                        </p>
                      ))}
                    </section>
                  )}
                  <button disabled={member === "sponsor" && !approved}>
                    Activate simulated fund
                  </button>
                </form>
              )}
            </>
          )}
          {role === "donor" && !guest && !selected && (
            <>
              {history}
              {!standalone && following.length > 0 && (
                <section className="reports">
                  <h2>
                    Following · {following.filter((f) => f.unread).length}{" "}
                    unread
                  </h2>
                  <button className="back" onClick={() => updateFollow()}>
                    Check for updates
                  </button>
                  {following.map((f) => (
                    <article key={f.id}>
                      <h3>
                        {f.animal} · {f.status}
                      </h3>
                      {f.latest ? (
                        <p>
                          {new Date(f.latest.date).toLocaleDateString()} ·{" "}
                          {f.latest.text}
                        </p>
                      ) : (
                        <p>Waiting for the first approved update.</p>
                      )}
                      {f.unread && (
                        <button onClick={() => updateFollow(f.id, "read")}>
                          Mark read
                        </button>
                      )}
                      <button
                        className="back"
                        onClick={() => updateFollow(f.id, "unfollow")}
                      >
                        Unfollow {f.animal}
                      </button>
                    </article>
                  ))}
                </section>
              )}
              <div className="bar">
                <h2>Open campaigns</h2>
                <label>
                  Sort
                  <select
                    value={sort}
                    onChange={(e) => setSort(e.target.value)}
                  >
                    <option value="recommended">Recommended</option>
                    <option value="gap">Largest gap</option>
                    <option value="newest">Newest</option>
                  </select>
                </label>
                <Category all value={filter} onSelect={setFilter} />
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
            !guest &&
            !visible.length &&
            !error && (
              <article>
                {role === "donor"
                  ? search || filter !== "All"
                    ? "No matching cases. Clear your search to see all campaigns."
                    : "No open campaigns yet. Save a case in Shelter, submit it, then approve it in Review."
                  : role === "reviewer"
                    ? "No estimates waiting for review."
                    : unfundedOnly
                      ? "No open cases with zero net funding."
                      : "No drafts yet."}
              </article>
            )}
          <div className="grid">
            {(role === "sponsor" ? [] : selected ? [selected] : visible).map(
              (c) => (
                <article key={c.id}>
                  <small>
                    {c.beneficiary} · {c.species} · {c.category} ·{" "}
                    {c.availability || c.status}
                  </small>
                  {keys && c.photo_alt && (
                    <Picture
                      key={c.version}
                      id={c.id}
                      alt={c.photo_alt}
                      token={keys![role]}
                    />
                  )}
                  <h2>{c.animal}</h2>
                  {c.story && <p>{c.story}</p>}
                  {role === "donor" && selected && !receipt && (
                    <CampaignTranslation key={c.id} c={c} />
                  )}
                  {c.deadline ? (
                    <small>
                      Deadline · {new Date(c.deadline).toLocaleString()}
                    </small>
                  ) : (
                    <small>{c.days} days from approval</small>
                  )}
                  {c.milestones.map((item, i) => (
                    <p className="cost" key={i}>
                      {item.label}
                      {role !== "donor" && (
                        <small>
                          Planning weight {item.weight ?? 1} ·{" "}
                          {item.partial === false
                            ? "Complete only"
                            : "Minimum " + money(item.minimum ?? 1)}
                        </small>
                      )}
                      <strong>{money(item.amount)}</strong>
                    </p>
                  ))}
                  <p>{c.purpose}</p>
                  {role === "donor" && selected && !receipt && (
                    <Journey
                      c={c}
                      account={
                        !guest && !standalone ? (
                          <>
                            <button
                              className="back"
                              onClick={() =>
                                updateFollow(
                                  c.id,
                                  followed ? "unfollow" : "follow",
                                )
                              }
                            >
                              {followed ? "Unfollow" : "Follow updates"}
                            </button>
                            <small>
                              Approved updates appear in your workspace until it
                              expires. No emails.
                            </small>
                          </>
                        ) : undefined
                      }
                    />
                  )}
                  {role === "shelter" && c.status === "draft" && (
                    <Advice c={c} />
                  )}
                  {c.paused && <p>Paused for review</p>}
                  {c.updates?.map((update, i) => (
                    <p key={i}>
                      Update · {new Date(update.date).toLocaleDateString()} ·{" "}
                      {update.text}
                    </p>
                  ))}
                  {((role === "shelter" && c.status === "published") ||
                    (role === "donor" &&
                      (!selected || (guest && !receipt)))) && (
                    <Message
                      retrieve={
                        !standalone && role === "shelter"
                          ? (query) =>
                              api(
                                "shelter/campaigns/" + c.id + "/sources",
                                keys!.shelter,
                                { query },
                              )
                          : undefined
                      }
                      id={c.id}
                      shelter={role === "shelter"}
                      summary={
                        money(c.raised) +
                        " confirmed toward " +
                        money(c.goal) +
                        ". Remaining need is " +
                        money(c.goal - c.raised) +
                        ". This is a funding update only."
                      }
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
                  {!standalone &&
                    role === "shelter" &&
                    c.status === "published" &&
                    (c.share_id ? (
                      <LinkPanel
                        id={c.share_id}
                        revoke={() =>
                          write(
                            "shelter/campaigns/" + c.id + "/revoke",
                            {},
                            "Donor link revoked.",
                          )
                        }
                      />
                    ) : (
                      c.availability === "published" && (
                        <button
                          onClick={() =>
                            write(
                              "shelter/campaigns/" + c.id + "/share",
                              {},
                              "Donor link created.",
                            )
                          }
                        >
                          Create donor link
                        </button>
                      )
                    ))}
                  {role === "shelter" &&
                    c.status === "rejected" &&
                    !c.revision_id && (
                      <button
                        onClick={() =>
                          write(
                            "shelter/campaigns/" + c.id + "/revise",
                            {},
                            "Revision ready. Edit the new draft and resubmit.",
                          )
                        }
                      >
                        Create revision
                      </button>
                    )}
                  {!standalone &&
                    role === "shelter" &&
                    c.status === "draft" &&
                    !editing && (
                      <details>
                        <summary>Add or replace photo</summary>
                        <form
                          onSubmit={(e) => {
                            e.preventDefault();
                            const f = new FormData(e.currentTarget);
                            run(async () => {
                              const file = f.get("picture") as File;
                              if (file.size > 2097152)
                                throw Error("Use a photo up to 2 MiB.");
                              const res = await fetch(
                                "/v1/assets/photos/" +
                                  c.id +
                                  "?version=" +
                                  c.version +
                                  "&consent=true",
                                {
                                  method: "PUT",
                                  body: file,
                                  headers: {
                                    Authorization: "Bearer " + keys!.shelter,
                                    "Content-Type": file.type,
                                    "X-Alt-Text": encodeURIComponent(
                                      String(f.get("alt")),
                                    ),
                                  },
                                },
                              );
                              if (!res.ok)
                                throw Error(
                                  "Photo rejected. Refresh and use a still JPEG or PNG under 8 megapixels.",
                                );
                              await load(keys!, "shelter");
                              setNotice(
                                [
                                  "Photo saved.",
                                  ...(await res.json()).suggestions,
                                ].join(" "),
                              );
                            });
                          }}
                        >
                          <label>
                            JPEG or PNG · 2 MiB maximum
                            <input
                              required
                              type="file"
                              name="picture"
                              accept="image/png,image/jpeg"
                            />
                          </label>
                          <label>
                            Image description
                            <input
                              required
                              name="alt"
                              minLength={3}
                              maxLength={160}
                            />
                          </label>
                          <label>
                            <input type="checkbox" required /> I have permission
                            to share this photo
                          </label>
                          <button>Save photo</button>
                        </form>
                      </details>
                    )}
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
                  {role === "donor" && !guest && !selected && (
                    <>
                      <p>Why recommended? {c.why}</p>
                      <button onClick={() => select(c)}>View care plan</button>
                    </>
                  )}
                  {selected && c.status === "published" && !receipt && (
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
                            ? receipt.returned_at
                              ? "Simulation returned · No funding posted"
                              : "Manual review required · No funding posted"
                            : receipt.status === "failed"
                              ? "Simulation declined · Nothing posted"
                              : receipt.status === "refunded"
                                ? "Simulation refunded · Contribution and match reversed"
                                : "Confirmed simulation"}
                      </h3>
                      <p>Reference {receipt.id}</p>
                      {receipt.posted && (
                        <p>
                          Posted · {new Date(receipt.posted).toLocaleString()}
                        </p>
                      )}
                      {receipt.refunded_at && (
                        <p>
                          Refunded ·{" "}
                          {new Date(receipt.refunded_at).toLocaleString()}
                        </p>
                      )}
                      {receipt.status === "pending" && (
                        <>
                          <p>
                            Confirm by{" "}
                            {new Date(receipt.expires).toLocaleString()}
                          </p>
                          {receipt.terms ? (
                            <p>
                              Matching terms · {receipt.terms.category} ·{" "}
                              {receipt.terms.ratio / 100}% up to{" "}
                              {money(receipt.terms.cap)} per gift{" "}
                              {receipt.terms.campaign_cap &&
                                "and " +
                                  money(receipt.terms.campaign_cap) +
                                  " per case"}{" "}
                              · Ends{" "}
                              {new Date(receipt.terms.expires).toLocaleString()}
                            </p>
                          ) : (
                            <p>No sponsor fund currently active.</p>
                          )}
                        </>
                      )}
                      {["confirmed", "refunded"].includes(receipt.status) && (
                        <button onClick={() => window.print()}>
                          Print receipt
                        </button>
                      )}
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
                      {receipt.stripe_test ? (
                        <>
                          <p>
                            Stripe sandbox · Use a test card only. A verified
                            payment event updates this receipt. A cancelled
                            checkout remains pending until expiry.
                          </p>
                          {receipt.status === "pending" && (
                            <>
                              <button
                                onClick={() =>
                                  run(async () => {
                                    const session = await api(
                                      "stripe/checkout/" + receipt.id,
                                      keys!.donor,
                                      {},
                                    );
                                    sessionStorage.setItem(
                                      "stripe-guest",
                                      guest,
                                    );
                                    location.assign(session.url);
                                  })
                                }
                              >
                                Open Stripe test checkout
                              </button>
                              <button
                                className="back"
                                onClick={() =>
                                  run(() =>
                                    reopen(
                                      receipt.id,
                                      selected!.id,
                                      keys!,
                                      checkoutKey,
                                    ),
                                  )
                                }
                              >
                                Refresh payment status
                              </button>
                            </>
                          )}
                        </>
                      ) : (
                        <>
                          {" "}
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
                          {["confirmed", "pending"].includes(
                            receipt.status,
                          ) && (
                            <button onClick={() => simulate()}>
                              {receipt.status === "pending"
                                ? "Confirm simulation"
                                : "Replay confirmation"}
                            </button>
                          )}
                        </>
                      )}{" "}
                    </>
                  )}
                  {selected && (!guest || receipt) && (
                    <button className="back" onClick={finish}>
                      {guest ? "Return to case" : "Back to campaigns"}
                    </button>
                  )}
                </article>
              ),
            )}
          </div>
        </fieldset>
        {keys && !guest && !member && (
          <footer>
            <details>
              <summary>How this sandbox works</summary>
              <p>
                Save a fictional case in Shelter and submit it. Switch to Review
                to check the evidence. Optionally activate a Sponsor fund.
                Contribute through Discover. Receipts stay in the current
                browser tab.
              </p>
              <button
                disabled={busy}
                className="back"
                onClick={() => {
                  if (confirm("End this exercise and reset the sandbox?"))
                    run(async () => {
                      const fresh = await api("demo/reset", keys.shelter, {});
                      sessionStorage.setItem("demo-v2", JSON.stringify(fresh));
                      sessionStorage.removeItem("checkout-v2");
                      location.reload();
                    });
                }}
              >
                Reset exercise
              </button>
            </details>
          </footer>
        )}
      </main>
    </>
  );
}
