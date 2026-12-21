"""Fixed loopback staging only. Run after stage.sh."""

import asyncio
from collections import defaultdict
from time import perf_counter
from uuid import uuid4

import httpx


async def main():
    async with httpx.AsyncClient(
        base_url="http://127.0.0.1:3211/v1/", trust_env=False, timeout=10
    ) as client:
        keys = (await client.post("demo")).raise_for_status().json()

        async def call(role, path, data=None, key=None):
            headers = {"Authorization": "Bearer " + keys[role]}
            if key:
                headers["Idempotency-Key"] = str(key)
            response = await client.request(
                "GET" if data is None else "POST", path, headers=headers, json=data
            )
            return response.raise_for_status().json()

        async def create(i):
            row = await call(
                "shelter",
                "shelter/campaigns",
                {
                    "animal": "Synthetic " + str(i),
                    "species": ["Dog", "Cat"][i % 2],
                    "purpose": "Care supplies",
                    "goal": 100000,
                    "evidence": "Example estimate",
                },
            )
            cid = row["id"]
            await call("shelter", f"shelter/campaigns/{cid}/submit", {})
            await call(
                "reviewer",
                f"review/revisions/{cid}/decision",
                {"reason": "Synthetic fixture", "decision": "published"},
            )
            return cid

        ids = []
        for i in range(0, 100, 5):
            ids.extend(await asyncio.gather(*(create(j) for j in range(i, i + 5))))
        await call("sponsor", "sponsor/funds", {"budget": 10000, "cap": 500})
        samples = defaultdict(list)

        async def request(i):
            await asyncio.sleep(i / 10)
            start = perf_counter()
            if i % 5:
                rows = await call("donor", "campaigns?preference=Cat&mixed=true")
                assert len(rows) == 50 and not any("evidence" in row for row in rows)
                group = "browse"
            else:
                intent = await call(
                    "donor",
                    "contributions/intents",
                    {"campaign": ids[i], "amount": 1000},
                    uuid4(),
                )
                item = await call(
                    "donor", "contributions/" + intent["id"] + "/simulate", {}
                )
                assert item["status"] == "confirmed" and item["matched"] == 500
                group = "intent+confirm"
            samples[group].append((perf_counter() - start) * 1000)

        await asyncio.gather(*(request(i) for i in range(100)))
        assert await call("reviewer", "review/reconciliation/run", {}) == []
        for name, limit in [("browse", 300), ("intent+confirm", 750)]:
            data = sorted(samples[name])
            quantiles = [data[(p * len(data) - 1) // 100] for p in (50, 95, 99)]
            print(name, len(data), "p50/p95/p99 ms", *[round(x, 2) for x in quantiles])
            assert quantiles[1] < limit


if __name__ == "__main__":
    asyncio.run(main())
