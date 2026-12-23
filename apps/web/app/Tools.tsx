import { useEffect, useState, useRef } from "react";

const money = (n: number) => "RM " + (n / 100).toFixed(2);
type Line = { amount: number; label: string };
type Summary = {
  id: string;
  animal: string;
  weekly: number;
  sponsor_weekly: number;
  matched: number;
  matched_gifts: number;
  measured: string;
  deadline: string;
  status: string;
  last_gift?: string;
  reviewed: string;
  goal: number;
  raised: number;
  update_count: number;
  milestones: Line[];
};
function nextItem(c: Summary) {
  let paid = c.raised;
  for (const line of c.milestones) {
    paid -= line.amount;
    if (paid < 0) return line.label + " · " + money(-paid) + " still needed";
  }
  return c.raised === c.goal ? "Funding goal reached" : "No item breakdown";
}
export function Reports({
  load,
  sponsor = false,
}: {
  load: () => Promise<Summary[]>;
  sponsor?: boolean;
}) {
  const [rows, setRows] = useState<Summary[]>(),
    [busy, setBusy] = useState(false),
    [error, setError] = useState(false);
  const total =
    rows?.reduce((a, r) => a + (sponsor ? r.sponsor_weekly : r.weekly), 0) ?? 0;
  const matched = rows?.filter((c) => c.matched_gifts > 0).length ?? 0;
  return (
    <details className="reports">
      <summary>
        {sponsor
          ? "Sponsor impact report"
          : "Weekly progress and attention report"}
      </summary>
      <p>
        Rolling seven days · Confirmed simulations less refunds. Exercises last
        up to 24 hours, so this covers only the available history.
      </p>
      <button
        disabled={busy}
        onClick={async () => {
          setBusy(true);
          setError(false);
          try {
            setRows(await load());
          } catch {
            setError(true);
          } finally {
            setBusy(false);
          }
        }}
      >
        {busy ? "Reading ledger…" : "Generate report"}
      </button>
      {error && <p role="alert">Report unavailable. Retry when connected.</p>}
      {rows &&
        (rows.length === 0 ? (
          <p>Publish a case first.</p>
        ) : (
          <>
            <h3>
              {money(total)} net {sponsor ? "sponsor matches" : "funding"}
            </h3>
            <p>
              As of {new Date(rows[0].measured).toLocaleString()} · {matched}{" "}
              cases with active matched gifts. Financial progress only. No care
              outcome is inferred.
            </p>
            {rows.map((c) => {
              const near =
                Date.parse(c.deadline) - Date.parse(c.measured) <= 86400000;
              const quiet =
                Date.parse(c.measured) -
                  Date.parse(c.last_gift || c.reviewed) >=
                12 * 3600000;
              return (
                <article key={c.id}>
                  <b>
                    {c.animal} · {c.status}
                  </b>
                  <p>
                    {sponsor
                      ? money(c.matched) +
                        " matched on " +
                        c.matched_gifts +
                        " confirmed gifts"
                      : money(c.raised) + " confirmed of " + money(c.goal)}{" "}
                    · {money(sponsor ? c.sponsor_weekly : c.weekly)} net this
                    week
                  </p>
                  <p>Next item in budget order · {nextItem(c)}</p>
                  {!sponsor && c.status === "published" && (
                    <ul>
                      {near && (
                        <li>
                          Deadline within a day. Verify the remaining need.
                        </li>
                      )}
                      {quiet && (
                        <li>
                          No active gift in 12 hours. Review your outreach plan.
                        </li>
                      )}
                      {c.raised < c.goal / 4 && (
                        <li>
                          Over 75% remains. Explain what the next item covers.
                        </li>
                      )}
                      {!c.update_count && (
                        <li>
                          No published update. Share verified progress when
                          available.
                        </li>
                      )}
                    </ul>
                  )}
                  <small>Source · approved case {c.id} and net postings</small>
                </article>
              );
            })}
            <button
              onClick={() => {
                const text = rows
                  .map((c) =>
                    [
                      c.animal,
                      c.id,
                      c.measured,
                      money(sponsor ? c.sponsor_weekly : c.weekly),
                      nextItem(c),
                    ].join(" · "),
                  )
                  .join("\n");
                const a = document.createElement("a");
                a.href = URL.createObjectURL(
                  new Blob(
                    [
                      "PawImpact · simulated seven-day " +
                        (sponsor ? "matching" : "funding") +
                        " report, net of refunds\n" +
                        text,
                    ],
                    { type: "text/plain" },
                  ),
                );
                a.download = "pawimpact-report.txt";
                a.click();
                setTimeout(() => URL.revokeObjectURL(a.href), 1000);
              }}
            >
              Download report
            </button>
          </>
        ))}
    </details>
  );
}
type TranslatorAPI = {
  availability: (pair: {
    sourceLanguage: string;
    targetLanguage: string;
  }) => Promise<string>;
  create: (pair: {
    sourceLanguage: string;
    targetLanguage: string;
  }) => Promise<{
    translate: (s: string) => Promise<string>;
    destroy: () => void;
  }>;
};
export function DraftTools() {
  const generation = useRef(0);
  const [download, allow] = useState(false);
  const [text, set] = useState(""),
    [note, notify] = useState(""),
    [lang, language] = useState("en");
  return (
    <details className="reports">
      <summary>Shelter Copilot · draft from facts</summary>
      <p>
        Uses the animal name, beneficiary, care plan and funding goal. Check
        every claim before saving. Estimates stay out of the draft.
      </p>
      <label>
        Draft language
        <select
          value={lang}
          onChange={(e) => {
            generation.current++;
            language(e.target.value);
            set("");
            notify("");
          }}
        >
          <option value="en">English</option>
          <option value="ms">Bahasa Melayu</option>
          <option value="es">Español</option>
          <option value="fr">Français</option>
          <option value="hi">हिन्दी</option>
        </select>
      </label>
      {lang !== "en" && (
        <label>
          <input
            type="checkbox"
            checked={download}
            onChange={(e) => allow(e.target.checked)}
          />{" "}
          Allow browser language pack download
        </label>
      )}
      <button
        className="back"
        type="button"
        onClick={async (e) => {
          const request = ++generation.current;
          const f = new FormData(e.currentTarget.form!);
          const field = (k: string) => String(f.get(k) || "").trim();
          const a = field("animal"),
            org = field("beneficiary"),
            purpose = field("purpose"),
            goal = field("goal");
          if (
            !a ||
            !org ||
            purpose.length < 3 ||
            !Number.isFinite(Number(goal)) ||
            Number(goal) <= 0
          ) {
            set("");
            notify(
              "Supply an animal, beneficiary, plan and positive goal first.",
            );
            return;
          }
          const draft =
            org + " is seeking RM " + goal + " for " + a + ". " + purpose;
          set(draft);
          notify(
            "Draft based on form fields. If available, add a clear, recent rights-cleared photo with an accurate description.",
          );
          if (lang !== "en") {
            const summaries: Record<string, string> = {
              ms: `${org} memerlukan RM ${goal} untuk ${a}.`,
              es: `${org} solicita RM ${goal} para ${a}.`,
              fr: `${org} sollicite RM ${goal} pour ${a}.`,
              hi: `${org} को ${a} के लिए RM ${goal} की आवश्यकता है।`,
            };
            set(summaries[lang] + " · " + purpose);
            notify(
              "Partial translation. The original care plan is preserved unless an on-device English translation model for this language is installed.",
            );
            try {
              const [translated] = await translateFields(
                [purpose],
                "en",
                lang,
                download,
              );
              if (request !== generation.current) return;
              set(summaries[lang] + " " + translated);
              notify("On-device translation. Verify details before saving.");
            } catch (e) {
              if (request === generation.current)
                notify(
                  "Partial translation. Original plan retained. " +
                    (e instanceof Error ? e.message : ""),
                );
            }
          }
        }}
      >
        Prepare draft
      </button>
      <p role="status">{note}</p>
      {text && (
        <>
          <p lang={lang}>{text}</p>
          <button
            type="button"
            onClick={(e) => {
              const box = e.currentTarget.form!.elements.namedItem(
                "story",
              ) as HTMLTextAreaElement;
              if (
                !box.value ||
                confirm("Replace your current rescue story with this draft?")
              ) {
                box.value = text;
                box.focus();
              }
            }}
          >
            Use as editable story
          </button>
        </>
      )}
    </details>
  );
}

type Profile = {
  id: string;
  animal: string;
  goal: number;
  raised: number;
  reviewed: string;
  updates?: { text: string; date: string }[];
  photo_alt?: string;
  purpose: string;
  share_id?: string;
};
export function Journey({
  c,
  account,
}: {
  c: Profile;
  account?: React.ReactNode;
}) {
  const key = "follow:" + c.id;
  const [seen, setSeen] = useState<string | null>(null);
  useEffect(() => setSeen(sessionStorage.getItem(key)), [key]);
  const latest = c.updates?.[0]?.date || c.reviewed;
  return (
    <section className="reports">
      <strong>Rescue journey</strong>
      <RecordSearch key={c.id} c={c} />
      <p>
        Approved {new Date(c.reviewed).toLocaleDateString()} ·{" "}
        {c.updates?.length || 0} published updates
      </p>
      {account ?? (
        <>
          {" "}
          {seen && latest !== seen && (
            <p role="status">New update since you last checked.</p>
          )}
          <button
            className="back"
            onClick={() => {
              if (seen) {
                sessionStorage.removeItem(key);
                setSeen(null);
              } else {
                sessionStorage.setItem(key, latest);
                setSeen(latest);
              }
            }}
          >
            {seen ? "Unfollow" : "Follow in this tab"}
          </button>
          {seen && (
            <small>
              Reopen this case to check for new updates. No emails or tracking.
            </small>
          )}
          {seen && latest !== seen && (
            <button
              onClick={() => {
                sessionStorage.setItem(key, latest);
                setSeen(latest);
              }}
            >
              Mark read
            </button>
          )}
        </>
      )}{" "}
    </section>
  );
}
export function Advice({ c }: { c: Profile }) {
  return (
    <details>
      <summary>Review preparation</summary>
      <p>
        {c.photo_alt
          ? "Check the image against its description · " + c.photo_alt
          : "No photo attached. Consider a well-lit image without private details."}
      </p>
      <p>
        {c.purpose.length < 40
          ? "Your plan is short. Add a verified quantity or duration if known."
          : "Check quantities, cost and timeframe against your estimate."}
      </p>
      <small>
        Based on the plan length and photo description. Image contents have not
        been assessed.
      </small>
    </details>
  );
}

type Card = {
  id: string;
  animal: string;
  goal: number;
  raised: number;
  matched: boolean;
  eligible: boolean;
};
export function CommunityLink({
  rows,
}: {
  rows: { share_id?: string; animal: string }[];
}) {
  const shared = rows.filter((c) => c.share_id).slice(0, 10);
  if (!shared.length) return null;
  const url =
    location.origin + "/#community=" + shared.map((c) => c.share_id).join(",");
  return (
    <details className="lab">
      <summary>Share community page</summary>
      <p>
        Anyone with this link can open the donor cards for{" "}
        {shared.map((c) => c.animal).join(", ")}. Includes up to ten links in
        this view. Revoke individual links to remove their cards on refresh.
      </p>
      <label>
        Community link
        <input readOnly value={url} onFocus={(e) => e.target.select()} />
      </label>
      <a href={url} target="_blank" rel="noopener">
        Open community page
      </a>
    </details>
  );
}

export function Community({
  links,
  resolve,
}: {
  links: string;
  resolve: (ids: string[]) => Promise<Card[]>;
}) {
  const [cards, setCards] = useState<Card[]>([]);
  const [state, setState] = useState("Loading…");
  async function refresh() {
    setState("Loading…");
    setCards([]);
    try {
      const ids = links.split(",");
      if (ids.length > 10 || ids.some((id) => !/^([a-f0-9-]{36})$/i.test(id)))
        throw Error();
      const data = await resolve(ids);
      setCards(data);
      setState(data.length ? "" : "No active links.");
    } catch {
      setState("Unable to load this community page. Check the shared link.");
    }
  }
  useEffect(() => {
    void refresh();
  }, [links]);
  return (
    <main>
      <h1>Community sponsor challenge</h1>
      <p>
        Simulation only. Aim for one confirmed sponsor match per listed case.
        Existing matches count. Refunded gifts do not count. No additional bonus
        is awarded.
      </p>
      <p role="status">
        {state ||
          cards.filter((c) => c.matched).length +
            " of " +
            cards.length +
            " cases matched"}
      </p>
      <button disabled={state === "Loading…"} onClick={refresh}>
        Refresh challenge
      </button>
      {cards.map((c) => (
        <article key={c.id}>
          <h2>{c.animal}</h2>
          <p>
            {money(c.raised)} of {money(c.goal)} confirmed
          </p>
          <p>
            {c.matched
              ? "Match confirmed"
              : c.eligible
                ? "Sponsor funds available subject to checkout"
                : "No active match available"}
          </p>
          <a href={"/#share=" + c.id} target="_blank" rel="noopener">
            Open {c.animal}’s donor card
          </a>
        </article>
      ))}
    </main>
  );
}

function RecordSearch({ c }: { c: Profile }) {
  const [query, change] = useState("");
  const terms = (s: string) =>
    new Set(
      s
        .normalize("NFKC")
        .toLowerCase()
        .match(/[\p{L}\p{N}\p{M}]+/gu) ?? [],
    );
  const records = [
    { source: "Care plan", text: c.purpose },
    ...(c.updates || []).map((u, i) => ({
      source:
        "Approved update " +
        (i + 1) +
        " · " +
        new Date(u.date).toLocaleDateString(),
      text: u.text,
    })),
  ];
  const words = [...terms(query)];
  const results = words.length
    ? records.filter((r) => {
        const tokens = terms(r.text);
        return words.every((w) => tokens.has(w));
      })
    : [];
  return (
    <details>
      <summary>Find supporting details</summary>
      <label>
        Search approved records
        <input
          maxLength={120}
          value={query}
          onChange={(e) => change(e.target.value)}
        />
      </label>
      <small>
        Enter keywords to find exact words in the care plan and published
        updates.
      </small>
      {query.trim() && !results.length && (
        <p role="status">No matching approved record.</p>
      )}
      {results.map((r) => (
        <blockquote key={r.source}>
          {r.text}
          <footer>Source · {r.source}</footer>
        </blockquote>
      ))}
    </details>
  );
}

const languages = {
  en: "English",
  ms: "Bahasa Melayu",
  es: "Español",
  fr: "Français",
  hi: "हिन्दी",
};
function LanguageOptions() {
  return (
    <>
      {Object.entries(languages).map(([code, name]) => (
        <option key={code} value={code}>
          {name}
        </option>
      ))}
    </>
  );
}

async function translateFields(
  fields: string[],
  sourceLanguage: string,
  targetLanguage: string,
  download: boolean,
) {
  const api = (window as Window & { Translator?: TranslatorAPI }).Translator;
  if (!api) throw Error("This browser has no on-device translator.");
  const pair = { sourceLanguage, targetLanguage };
  const state = await api.availability(pair);
  if (state === "unavailable")
    throw Error("This language pair is unavailable on this device.");
  if (state !== "available" && !download)
    throw Error(
      "Enable the language pack download to translate on this device.",
    );
  const model = await api.create(pair);
  try {
    const out: string[] = [];
    for (const text of fields) {
      if (!text) {
        out.push("");
        continue;
      }
      const translated = await model.translate(text);
      const numbers = (s: string) =>
        JSON.stringify(s.match(/\p{N}+(?:[.,]\p{N}+)*/gu) || []);
      if (!translated.trim() || numbers(text) !== numbers(translated))
        throw Error(
          "The translation was incomplete or changed a number. Read the original.",
        );
      out.push(translated);
    }
    return out;
  } finally {
    model.destroy();
  }
}

export function CampaignTranslation({
  c,
}: {
  c: Profile & { beneficiary: string; story: string; milestones: Line[] };
}) {
  const [from, source] = useState("en"),
    [to, target] = useState("es"),
    [download, allow] = useState(false),
    [busy, wait] = useState(false),
    [note, notify] = useState(""),
    [result, set] = useState<string[]>([]);
  const fields = [
    c.purpose,
    c.story,
    ...c.milestones.map((m) => m.label),
    ...(c.updates || []).map((u) => u.text),
  ];
  return (
    <details className="reports">
      <summary>Translate this campaign</summary>
      <p>
        Choose the language of the original text. Translation runs on your
        device. Check the original for medical details and names.
      </p>
      <label>
        Original language
        <select
          disabled={busy}
          value={from}
          onChange={(e) => {
            source(e.target.value);
            set([]);
            notify("");
          }}
        >
          <LanguageOptions />
        </select>
      </label>
      <label>
        Reading language
        <select
          disabled={busy}
          value={to}
          onChange={(e) => {
            target(e.target.value);
            set([]);
            notify("");
          }}
        >
          <LanguageOptions />
        </select>
      </label>
      <label>
        <input
          type="checkbox"
          checked={download}
          onChange={(e) => allow(e.target.checked)}
        />{" "}
        Allow browser language pack download
      </label>
      <button
        type="button"
        disabled={busy || from === to}
        onClick={async () => {
          wait(true);
          notify("");
          set([]);
          try {
            set(await translateFields(fields, from, to, download));
            notify("Machine translation · original text remains visible.");
          } catch (e) {
            notify(e instanceof Error ? e.message : "Translation unavailable.");
          } finally {
            wait(false);
          }
        }}
      >
        {busy ? "Preparing translation…" : "Translate full campaign"}
      </button>
      <p role="status">{note}</p>
      {result.length > 0 && (
        <article lang={to}>
          <strong>
            {c.animal} · {c.beneficiary}
          </strong>
          <p>
            {money(c.raised)} / {money(c.goal)}
          </p>
          <p>{result[0]}</p>
          <p>{result[1]}</p>
          {c.milestones.map((m, i) => (
            <p key={i}>
              {result[i + 2]} · {money(m.amount)}
            </p>
          ))}
          {c.updates?.map((u, i) => (
            <p key={i}>
              {new Date(u.date).toLocaleDateString(to)} ·{" "}
              {result[i + 2 + c.milestones.length]}
            </p>
          ))}
        </article>
      )}
    </details>
  );
}
