"""Scoped summaries for sandbox reporting. No donor fields or private evidence."""

import re
from collections import Counter
from math import log, sqrt
from uuid import UUID

from fastapi import APIRouter
from pydantic import Field

from .main import DB, Actor, Input, check, require
from .semantic import related

router = APIRouter(prefix="/v1")


@router.get("/insights")
def report(conn: DB, user: Actor):
    check(user["role"] in ("sponsor", "shelter"), "Private", 403)
    return conn.execute(
        """
    with totals as (
      select i.campaign,
        count(*) filter(where r.intent is null and p.matched>0) matched_gifts,
        sum(case when r.intent is null then p.matched else 0 end) matched,
        max(p.posted) filter(where r.intent is null) last_gift,
        sum(((p.posted>=now()-interval '7 days')::int -
             coalesce((r.created>=now()-interval '7 days')::int,0))*(p.direct+p.matched)) weekly,
        sum(((p.posted>=now()-interval '7 days')::int -
             coalesce((r.created>=now()-interval '7 days')::int,0))*p.matched) sponsor_weekly
      from intents i join postings p on p.intent=i.id left join refunds r on r.intent=i.id
      where i.room=%s group by i.campaign
    )
    select c.id,c.animal,c.status,c.reviewed,c.deadline,c.goal,c.raised,
      c.milestones,coalesce(t.weekly,0) weekly,coalesce(t.sponsor_weekly,0) sponsor_weekly,
      coalesce(t.matched,0) matched,coalesce(t.matched_gifts,0) matched_gifts,
      t.last_gift,coalesce(json_array_length(c.updates),0) update_count,now() as measured
    from published_cases c left join totals t on t.campaign=c.id
    where c.room=%s order by c.deadline,c.id""",
        (user["room"], user["room"]),
    ).fetchall()


def retrieve(query, records):
    """Rank approved excerpts by TF-IDF cosine. Suppress unsupported terms."""

    def words(text):
        return Counter(
            w
            for w in re.findall(r"[^\W_]+", text.casefold())
            if w
            not in {
                "a",
                "and",
                "for",
                "the",
                "of",
                "to",
                "in",
                "on",
                "is",
                "was",
                "are",
                "how",
                "what",
                "when",
                "with",
                "did",
                "has",
            }
        )

    docs = [words(r["text"]) for r in records]
    q = words(query)
    if not q:
        return []
    freq = Counter(w for doc in docs for w in doc)

    def vector(counts):
        weighted = {
            w: (1 + log(n)) * (1 + log((1 + len(docs)) / (1 + freq[w])))
            for w, n in counts.items()
        }
        norm = sqrt(sum(x * x for x in weighted.values())) or 1
        return {w: x / norm for w, x in weighted.items()}

    target = vector(q)
    ranked = []
    for record, doc in zip(records, docs, strict=True):
        if q.keys() <= doc.keys():
            v = vector(doc)
            ranked.append((sum(v[w] * x for w, x in target.items()), record))
    if not ranked:
        for record, doc in zip(records, docs, strict=True):
            if pair := related(q, doc):
                ranked.append((1 / sqrt(len(doc)), {**record, "related": pair}))
    return [r for _, r in sorted(ranked, key=lambda pair: -pair[0])[:3]]


class Topic(Input):
    query: str = Field(min_length=2, max_length=120)


@router.post("/shelter/campaigns/{cid}/sources")
def sources(cid: UUID, data: Topic, conn: DB, user: Actor):
    require(user, "shelter")
    row = conn.execute(
        "select purpose,story,reviewed,updates from published_cases where id=%s and room=%s",
        (cid, user["room"]),
    ).fetchone()
    check(row, "Unavailable", 404)
    records = [
        {"source": "Published update", "date": u["date"], "text": u["text"]}
        for u in row["updates"] or []
    ]
    for key, label in [("purpose", "Reviewed plan"), ("story", "Reviewed story")]:
        if row[key]:
            records.append({"source": label, "date": row["reviewed"], "text": row[key]})
    return retrieve(data.query, records)
