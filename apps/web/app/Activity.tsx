import { useState } from "react";
type Item = {
  id: string;
  kind: string;
  animal: string;
  body: string;
  paused: boolean;
  campaign: string;
  decision: string;
  reason: string;
  status: string;
  amount: number;
  matched: number;
  cases: number;
  total: number;
  gap: number;
};
type Write = (path: string, body: unknown, message: string) => void;
const rm = (value: number) => "RM " + (value / 100).toFixed(2);
export function Activity({
  role,
  items,
  write,
  issues,
  openReceipt,
}: {
  role: string;
  items: Item[];
  openReceipt?: (id: string, campaign: string) => void;
  write: Write;
  issues: { issue: string; id: string }[];
}) {
  if (role === "reviewer")
    return (
      <>
        <details>
          <summary>Reconciliation · {issues.length} flagged</summary>
          {issues.length === 0
            ? "No discrepancies in this exercise."
            : issues.map((x, i) => (
                <div key={i}>
                  <p>
                    {x.issue} · {x.id}
                  </p>
                  {x.issue === "manual review" && (
                    <form
                      onSubmit={(e) => {
                        e.preventDefault();
                        write(
                          "review/returns/" + x.id,
                          Object.fromEntries(new FormData(e.currentTarget)),
                          "Simulated return recorded. No funds posted.",
                        );
                      }}
                    >
                      <label>
                        Reason for returning unposted payment
                        <input
                          required
                          name="reason"
                          minLength={3}
                          maxLength={200}
                        />
                      </label>
                      <button>Record simulated return</button>
                    </form>
                  )}
                </div>
              ))}
        </details>
        {items.map((x) => (
          <article key={x.id}>
            <small>
              {x.kind} · {x.animal} {x.paused ? "· Paused" : ""}
            </small>
            <p>{x.body}</p>
            {x.decision ? (
              <>
                <p>
                  {x.decision} · {x.reason}
                </p>
                {x.paused && x.decision === "pause" && (
                  <form
                    onSubmit={(e) => {
                      e.preventDefault();
                      write(
                        "review/resume/" + x.campaign,
                        {
                          decision: "resume",
                          reason: new FormData(e.currentTarget).get("reason"),
                        },
                        "Campaign resumed.",
                      );
                    }}
                  >
                    <label>
                      Reason to resume
                      <input name="reason" required minLength={3} />
                    </label>
                    <button>Resume campaign</button>
                  </form>
                )}
              </>
            ) : (
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  write(
                    "review/messages/" + x.id,
                    Object.fromEntries(new FormData(e.currentTarget)),
                    "Decision saved.",
                  );
                }}
              >
                <label>
                  Action
                  <select name="decision">
                    <option value="dismiss">Dismiss</option>
                    {x.kind === "update" ? (
                      <option value="publish">Publish update</option>
                    ) : (
                      <option value="pause">Pause contributions</option>
                    )}
                  </select>
                </label>
                <label>
                  Moderation reason
                  <input name="reason" required minLength={3} maxLength={200} />
                </label>
                <button>Resolve</button>
              </form>
            )}
          </article>
        ))}
      </>
    );
  if (!items.length) return null;
  if (role === "shelter")
    return (
      <p>
        {items[0].cases} published · {rm(items[0].total)} net confirmed ·{" "}
        {rm(items[0].gap)} remaining
      </p>
    );
  if (role === "sponsor")
    return (
      <details>
        <summary>Net matches by campaign</summary>
        {items.map((x, i) => (
          <p key={i}>
            {x.animal} · {rm(x.matched)}
          </p>
        ))}
      </details>
    );
  return (
    <details>
      <summary>Contribution history · {items.length}</summary>
      {items.map((x) => (
        <p key={x.id}>
          {x.animal} · {x.status} · {rm(x.amount)} requested ·{" "}
          {rm(x.status === "confirmed" ? x.matched : 0)} net match · {x.id}{" "}
          <button
            className="back"
            onClick={() => openReceipt?.(x.id, x.campaign)}
          >
            Open receipt
          </button>
        </p>
      ))}
    </details>
  );
}
type Source = {
  related?: string[];
  text: string;
  date: string;
  source: string;
};
export function Message({
  retrieve,
  id,
  shelter,
  summary,
  write,
}: {
  id: string;
  shelter: boolean;
  retrieve?: (query: string) => Promise<Source[]>;
  summary: string;
  write: Write;
}) {
  const [query, change] = useState(""),
    [sources, show] = useState<Source[]>([]),
    [note, notify] = useState(""),
    [busy, wait] = useState(false);
  return (
    <details>
      <summary>{shelter ? "Share an update" : "Report concern"}</summary>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          write(
            "campaigns/" + id + "/messages",
            {
              kind: shelter ? "update" : "report",
              body: new FormData(e.currentTarget).get("body"),
            },
            "Sent for review.",
          );
        }}
      >
        <label>
          {shelter ? "Factual update" : "Private report"}
          <textarea name="body" minLength={5} required maxLength={400} />
        </label>
        {shelter && (
          <button
            type="button"
            className="back"
            onClick={(e) => {
              const f = e.currentTarget.form!.elements.namedItem(
                "body",
              ) as HTMLTextAreaElement;
              if (
                !f.value ||
                confirm("Replace your text with the current ledger summary?")
              ) {
                f.value = summary;
                f.focus();
              }
            }}
          >
            Draft funding update
          </button>
        )}
        {shelter && retrieve && (
          <details className="reports">
            <summary>Copilot · cite a reviewed record</summary>
            <p>
              Search this campaign’s approved plan, story and published updates.
              Check the excerpt before submitting.
            </p>
            <label>
              Topic keywords
              <input
                value={query}
                disabled={busy}
                maxLength={120}
                onChange={(e) => {
                  change(e.target.value);
                  show([]);
                  notify("");
                }}
              />
            </label>
            <button
              type="button"
              disabled={busy || query.trim().length < 2}
              onClick={async () => {
                wait(true);
                show([]);
                notify("");
                try {
                  const found = await retrieve(query.trim());
                  show(found);
                  if (!found.length)
                    notify("No approved source supports these keywords.");
                } catch {
                  notify("Source search unavailable. Please retry.");
                } finally {
                  wait(false);
                }
              }}
            >
              {busy ? "Searching…" : "Find sources"}
            </button>
            <p role="status">{note}</p>
            {sources.map((s, i) => {
              const citation =
                s.source + " · " + new Date(s.date).toISOString().slice(0, 10);
              const draft = citation + " — “" + s.text + "” " + summary;
              return (
                <blockquote key={i}>
                  <strong>{citation}</strong>
                  {s.related && (
                    <p>
                      Related words · “{s.related[0]}” matched “{s.related[1]}”.
                      Check that the meaning fits before quoting.
                    </p>
                  )}
                  <p>{s.text}</p>
                  {draft.length > 400 ? (
                    <small>
                      Too long for a 400-character update. Review and summarize
                      manually.
                    </small>
                  ) : (
                    <button
                      type="button"
                      onClick={(e) => {
                        const field = e.currentTarget.form!.elements.namedItem(
                          "body",
                        ) as HTMLTextAreaElement;
                        if (
                          !field.value ||
                          confirm(
                            "Replace this draft with the source and funding summary?",
                          )
                        ) {
                          field.value = draft;
                          field.focus();
                        }
                      }}
                    >
                      Draft cited update
                    </button>
                  )}
                </blockquote>
              );
            })}
          </details>
        )}
        <button>Send to reviewer</button>
      </form>
    </details>
  );
}
