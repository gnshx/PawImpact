// Public teaching simulator. One tab owns every role. No server or payment requests.
const uid = () => crypto.randomUUID();
const store = "paw-browser-v1";
function check(ok, message = "This action is unavailable.") {
  if (!ok) throw Error(message);
}
const money = (n) => Number.isSafeInteger(n) && n > 0 && n <= 100000000;
const iso = (ms = 0) => new Date(Date.now() + ms).toISOString();
function state(c) {
  return c.status !== "published"
    ? c.status
    : c.paused
      ? "paused"
      : c.raised >= c.goal
        ? "funded"
        : c.deadline <= iso()
          ? "ended"
          : "published";
}
function validFund(f) {
  check(
    money(f.budget) &&
      money(f.cap) &&
      f.cap <= f.budget &&
      (f.campaign_cap == null || money(f.campaign_cap)),
    "Check the budget and caps.",
  );
}
function match(f, c, a, used = 0) {
  if (!f || f.expires <= iso() || !["All", c.category].includes(f.category))
    return 0;
  return Math.max(
    0,
    Math.min(
      Math.floor((a * f.ratio) / 10000),
      f.cap,
      f.available,
      c.goal - c.raised - a,
      (f.campaign_cap ?? f.budget) - used,
    ),
  );
}
function projected(c) {
  const { evidence, reason, ...safe } = c;
  return {
    ...safe,
    status: state(c),
    why: "Species preference, remaining share and review recency",
  };
}
export function simulate(path, role, data, key, method) {
  const [route, query] = path.split("?"),
    [a, b, id, op] = route.split("/");
  const db = JSON.parse(sessionStorage.getItem(store) || "null");
  const save = (v) => {
    sessionStorage.setItem(store, JSON.stringify(db));
    return v;
  };
  if (route === "demo" || route === "demo/reset") {
    sessionStorage.setItem(
      store,
      JSON.stringify({
        expires: iso(86400000),
        cases: [],
        payments: [],
        messages: [],
        history: [],
        fund: null,
      }),
    );
    return {
      shelter: "shelter",
      reviewer: "reviewer",
      donor: "donor",
      sponsor: "sponsor",
    };
  }
  if (!db || db.expires <= iso()) {
    sessionStorage.removeItem(store);
    throw Error("Open a new demo");
  }
  const { cases, payments, messages, fund } = db;
  const find = (k) => {
    const c = cases.find((x) => x.id === k);
    check(c);
    return c;
  };
  const posted = payments.filter((p) => p.status === "confirmed");
  const used = (c) =>
    posted
      .filter((p) => p.campaign === c.id)
      .reduce((s, p) => s + p.matched, 0);
  function audit(c, action, reason) {
    db.history.unshift({
      animal: c.animal,
      id: c.id,
      action,
      reason,
      at: iso(),
    });
  }
  if (route === "work")
    return cases
      .filter((c) => role === "shelter" || c.status === "submitted")
      .map((c) => ({ ...c, availability: state(c) }));
  if (route === "dashboard") {
    if (role === "donor")
      return payments.map((p) => ({
        ...p,
        status: p.returned_at ? "returned" : p.status,
      }));
    if (role === "sponsor")
      return cases
        .map((c) => ({ animal: c.animal, matched: used(c) }))
        .filter((x) => x.matched);
    if (role === "reviewer")
      return messages.map((m) => ({ ...m, paused: find(m.campaign).paused }));
    const live = cases.filter((c) => c.status === "published");
    return [
      {
        cases: live.length,
        total: live.reduce((s, c) => s + c.raised, 0),
        gap: live.reduce((s, c) => s + c.goal - c.raised, 0),
      },
    ];
  }
  if (route === "review/audit") return db.history.slice(0, 100);
  if (route === "review/reconciliation/run")
    return payments
      .filter((p) => p.status === "review" && !p.returned_at)
      .map((p) => ({ issue: "manual review", id: p.id }));
  if (route === "shelter/campaigns" || op === "draft") {
    const old = id ? find(id) : null;
    if (old) check(old.status === "draft");
    if (method === "DELETE") {
      db.cases = cases.filter((c) => c !== old);
      return save({});
    }
    check(
      data.evidence?.trim().length >= 5 && data.evidence.length <= 500,
      "Provide a fictional estimate of 5–500 characters.",
    );
    check(
      data.animal.trim() &&
        data.purpose.trim().length >= 3 &&
        data.beneficiary.trim().length >= 2 &&
        money(data.goal) &&
        data.milestones.every(
          (x) =>
            money(x.amount) && money(x.minimum) && x.label.trim().length >= 2,
        ),
      "Check the campaign details and amounts.",
    );
    if (old) Object.assign(old, data, { version: old.version + 1 });
    else
      cases.unshift({
        ...data,
        id: uid(),
        status: "draft",
        version: 1,
        raised: 0,
        updates: [],
      });
    return save({});
  }
  if (a === "shelter") {
    const c = find(id);
    if (op === "revise") {
      check(c.status === "rejected" && !c.revision_id);
      c.revision_id = uid();
      cases.unshift({
        ...c,
        id: c.revision_id,
        revision_id: null,
        status: "draft",
        reason: null,
      });
    } else {
      check(op === "submit" && c.status === "draft");
      c.status = "submitted";
      audit(c, "submitted");
    }
    return save({});
  }
  if (a === "review") {
    if (b === "returns") {
      const p = payments.find((p) => p.id === id);
      check(p?.status === "review" && !p.returned_at);
      p.returned_at = iso();
      audit(find(p.campaign), "returned", data.reason);
      return save({});
    }
    const m = b === "messages" ? messages.find((m) => m.id === id) : null;
    const c = find(m ? m.campaign : id);
    if (m) {
      check(!m.decision);
      Object.assign(m, data);
      if (data.decision === "pause") c.paused = true;
      if (data.decision === "publish")
        c.updates.unshift({ text: m.body, date: iso() });
    } else if (b === "resume") c.paused = false;
    else {
      check(c.status === "submitted");
      Object.assign(c, {
        status: data.decision,
        reason: data.reason,
        reviewed: iso(),
        deadline: iso(c.days * 86400000),
      });
    }
    audit(c, data.decision, data.reason);
    return save({});
  }
  if (a === "campaigns") {
    if (id === "messages") {
      const c = find(b);
      messages.unshift({ ...data, id: uid(), animal: c.animal, campaign: b });
      return save({});
    }
    if (b) return projected(find(b));
    const q = new URLSearchParams(query),
      offset = Number(q.get("offset"));
    const score = (c) =>
      0.5 * (c.species === q.get("preference")) +
      0.4 * (1 - c.raised / c.goal) +
      0.1 *
        Math.max(
          0,
          1 - Math.floor((Date.now() - Date.parse(c.reviewed)) / 86400000) / 30,
        );
    const rows = cases
      .filter((c) => state(c) === "published")
      .sort((x, y) => score(y) - score(x) || x.id.localeCompare(y.id));
    if (q.get("mixed") === "true" && rows.length > 5) {
      const i = rows.findIndex((c) => c.species !== rows[0].species);
      if (i >= 5) rows.splice(4, 0, ...rows.splice(i, 1));
    }
    return rows.slice(offset, offset + 50).map(projected);
  }
  if (a === "sponsor") {
    if (!data) return fund;
    validFund(data);
    const f = {
      ...data,
      available: data.budget,
      expires: iso(data.hours * 3600000),
    };
    if (b === "funds") {
      check(!fund);
      db.fund = f;
      return save(f);
    }
    const estimate = match(
      f,
      { goal: 10000, raised: 0, category: f.category },
      2000,
    );
    const total = Math.min(10 * estimate, f.budget);
    return {
      estimate,
      arrival: Array.from({ length: 10 }, (_, i) =>
        Math.max(0, Math.min(estimate, f.budget - i * estimate)),
      ),
      balanced: Array.from(
        { length: 10 },
        (_, i) => Math.floor(total / 10) + Number(i < total % 10),
      ),
    };
  }
  if (a === "contributions") {
    if (b === "intents") {
      const prior = payments.find((p) => p.key === key);
      if (prior) {
        check(prior.campaign === data.campaign && prior.amount === data.amount);
        return prior;
      }
      const c = find(data.campaign);
      check(
        state(c) === "published" &&
          money(data.amount) &&
          data.amount <= c.goal - c.raised,
        "Enter an amount within the remaining goal.",
      );
      const p = {
        ...data,
        key,
        id: uid(),
        animal: c.animal,
        status: "pending",
        expires: iso(900000),
        terms: fund,
        estimate: match(fund, c, data.amount, used(c)),
      };
      payments.unshift(p);
      return save(p);
    }
    const p = payments.find((p) => p.id === b);
    check(p);
    const c = find(p.campaign);
    if (!id) return p;
    if (id === "refund" && p.status === "confirmed") {
      c.raised -= p.amount + p.matched;
      if (fund) fund.available += p.matched;
      p.status = "refunded";
      p.refunded_at = iso();
    } else if (p.status === "pending") {
      if (id === "decline") p.status = "failed";
      else if (
        p.expires <= iso() ||
        state(c) !== "published" ||
        p.amount > c.goal - c.raised
      )
        p.status = "review";
      else {
        p.matched = match(fund, c, p.amount, used(c));
        if (fund) fund.available -= p.matched;
        c.raised += p.amount + p.matched;
        p.status = "confirmed";
        p.posted = iso();
      }
    } else return p;
    audit(c, p.status);
    return save(p);
  }
  throw Error("Unavailable in the standalone demo.");
}
