import { useEffect, useState } from "react";
const categories = ["General", "Food", "Veterinary", "Shelter", "Transport"];
export function Category({
  value = "General",
  all = false,
  onSelect,
}: {
  value?: string;
  all?: boolean;
  onSelect?: (value: string) => void;
}) {
  return (
    <label>
      Category
      <select
        name="category"
        onChange={(e) => onSelect?.(e.target.value)}
        defaultValue={value}
      >
        {all && <option>All</option>}
        {categories.map((x) => (
          <option key={x}>{x}</option>
        ))}
      </select>
    </label>
  );
}
export function Budget({
  initial = [],
}: {
  initial?: {
    label: string;
    amount: number;
    weight?: number;
    minimum?: number;
    partial?: boolean;
  }[];
}) {
  const [lines, set] = useState(
    initial.map((item, index) => ({ ...item, id: String(index) })),
  );
  return (
    <section>
      <strong>Itemized budget</strong>
      <p>Optional. Line items must add up to the funding goal.</p>
      {lines.map((line, i) => (
        <div className="line" key={line.id}>
          <label>
            Item {i + 1}
            <input
              name="line"
              required
              minLength={2}
              maxLength={80}
              defaultValue={line.label}
            />
          </label>
          <label>
            Cost (MYR)
            <input
              required
              inputMode="decimal"
              name="cost"
              pattern="[0-9]{1,7}([.][0-9]{1,2})?"
              defaultValue={line.amount ? (line.amount / 100).toFixed(2) : ""}
            />
          </label>
          <label>
            Planning weight (1–5)
            <input
              required
              name="weight"
              type="number"
              min="1"
              max="5"
              defaultValue={line.weight ?? 1}
            />
          </label>
          <label>
            Minimum match (MYR)
            <input
              name="minimum"
              required
              pattern="[0-9]{1,7}([.][0-9]{1,2})?"
              defaultValue={((line.minimum ?? 1) / 100).toFixed(2)}
            />
          </label>
          <label>
            Partial match
            <select
              name="partial"
              defaultValue={line.partial === false ? "no" : "yes"}
            >
              <option value="yes">Allowed</option>
              <option value="no">Complete only</option>
            </select>
          </label>
          <button
            type="button"
            className="back"
            aria-label={"Remove item " + (i + 1)}
            onClick={() => set(lines.filter((x) => x !== line))}
          >
            Remove
          </button>
        </div>
      ))}
      {lines.length < 10 && (
        <button
          type="button"
          className="back"
          onClick={() =>
            set([...lines, { label: "", amount: 0, id: crypto.randomUUID() }])
          }
        >
          Add budget item
        </button>
      )}
    </section>
  );
}
export function Picture({
  token,
  id,
  alt,
}: {
  token: string;
  id: string;
  alt: string;
}) {
  const [src, set] = useState("");
  useEffect(() => {
    let url = "",
      active = true;
    fetch("/v1/assets/photos/" + id, {
      headers: { Authorization: "Bearer " + token },
      cache: "no-store",
    })
      .then(async (r) => {
        if (!r.ok) return;
        const blob = await r.blob();
        if (active) {
          url = URL.createObjectURL(blob);
          set(url);
        }
      })
      .catch(() => set(""));
    return () => {
      active = false;
      if (url) URL.revokeObjectURL(url);
    };
  }, [token, id]);
  return src ? <img className="photo" src={src} alt={alt} /> : <p>{alt}</p>;
}
export function LinkPanel({ id, revoke }: { id: string; revoke: () => void }) {
  const url = location.origin + "/#share=" + id;
  const [message, set] = useState("");
  return (
    <section className="link">
      <label>
        Donor link
        <input readOnly value={url} onFocus={(e) => e.target.select()} />
      </label>
      <p>
        Anyone with this link can simulate a contribution until expiry or
        revocation. Share this link only with intended testers.
      </p>
      <details>
        <summary>Embed campaign widget</summary>
        <label>
          HTML for a trusted sandbox page
          <textarea
            readOnly
            value={
              '<script defer src="' +
              location.origin +
              '/pawimpact.js"></script>\n<pawimpact-campaign campaign-id="' +
              id +
              '" currency="MYR" theme="light"></pawimpact-campaign>'
            }
          />
        </label>
        <p>
          Embedding makes this link accessible to every page visitor. Revocation
          stops future reads.
        </p>
      </details>
      <a href={url} target="_blank" rel="noopener noreferrer">
        Open as donor
      </a>{" "}
      <button
        onClick={async () => {
          try {
            await navigator.clipboard.writeText(url);
            set("Copied");
          } catch {
            set("Select and copy the link above.");
          }
        }}
      >
        Copy link
      </button>
      <button className="back" onClick={revoke}>
        Revoke link
      </button>
      <span role="status">{message}</span>
    </section>
  );
}
export function terms(
  f: FormData,
  sen: (v: FormDataEntryValue | null) => number,
) {
  return {
    budget: sen(f.get("budget")),
    cap: sen(f.get("cap")),
    ratio: Number(f.get("ratio")),
    category: f.get("category"),
    hours: Number(f.get("hours")),
    campaign_cap: f.get("campaign_cap") ? sen(f.get("campaign_cap")) : null,
  };
}
