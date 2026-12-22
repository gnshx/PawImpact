"""Scoped summaries for sandbox reporting. No donor fields or private evidence."""

from fastapi import APIRouter

from .main import DB, Actor, check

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
