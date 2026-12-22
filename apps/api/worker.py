"""Local in-process delivery and UTC reconciliation. No external notifications."""

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import APIRouter

from .main import connect

log = logging.getLogger("uvicorn.error")


def tick(conn):
    # Concurrent workers may select the same events. The unique index arbitrates.
    delivered = conn.execute("""insert into activity_log(intent,outcome,occurred)
        select * from (
          select intent,outcome,created from outbox
          union all select intent,'refunded',created from refunds
          union all select intent,'returned',recorded from simulated_returns
        ) src where not exists(select from activity_log a
          where a.intent=src.intent and a.outcome=src.outcome)
        order by created,intent,outcome limit 500 on conflict do nothing""").rowcount
    result = conn.execute("""insert into daily_checks(day,events,postings,net,committed,flags)
        select (now() at time zone 'UTC')::date,
          (select count(*) from events),(select count(*) from postings),
          coalesce((select sum(sen) from journal where account='restricted'),0),
          coalesce((select sum(budget-available) from funds),0),
          (select count(*) from open_issues)
        where not exists(select from daily_checks where day=(now() at time zone 'UTC')::date)
        on conflict do nothing returning flags""").fetchone()
    if result and result["flags"]:
        log.warning("Daily sandbox reconciliation flagged %d items", result["flags"])
    return delivered


def poll():
    with connect() as conn:
        tick(conn)


async def monitor():
    while True:
        try:
            await asyncio.to_thread(poll)
        except Exception:
            log.exception("Sandbox reconciliation failed. Retrying in 60 seconds.")
        await asyncio.sleep(60)


@asynccontextmanager
async def lifespan(app):
    task = asyncio.create_task(monitor())
    try:
        yield
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)


router = APIRouter(lifespan=lifespan)
