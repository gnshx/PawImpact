"""Build and execute a dependency-free, synthetic research notebook."""

import sys
from pathlib import Path

import nbformat as nb
from nbclient import NotebookClient


def source(path):
    text = Path(path).read_text().split("if __name__")[0]
    return "\n".join(
        line
        for line in text.splitlines()
        if not line.startswith(("from .policy", "from apps.api.milestones"))
    )


def build():
    lab = Path("apps/api/lab.py").read_text()
    simulator = lab[lab.index("def compare(") : lab.index("@router.post")]
    policies = next(line for line in lab.splitlines() if line.startswith("POLICIES ="))
    cells = [
        nb.v4.new_markdown_cell(
            "# PawImpact · Can a match close the next care item?\n\nRun all cells with Python 3.11+. Only synthetic requests are used. Money is integer MYR sen. A closed funding gap does not verify care. Compare within a scenario. A1 and A5 act online. A2–A4 know the batch."
        ),
        nb.v4.new_code_cell(
            source("apps/api/policy.py")
            + "\n"
            + source("apps/api/milestones.py").split("def reviewed(")[0]
        ),
        nb.v4.new_markdown_cell(
            "## One batch\n\n100 trials per demand size. The same requests go to each policy. A3 maximizes completions and A4 maximizes completed priority weight. Both may hold back funds. Examine the threshold counts and utilization alongside completions. Latency depends on hardware."
        ),
        nb.v4.new_code_cell(
            source("ml/milestone_study.py")
            + '\nbatch = run()\nprint(json.dumps(batch[50],indent=2))\nassert batch[50]["A3"]["completed"] == 24.2'
        ),
        nb.v4.new_markdown_cell(
            "## Reproduce the live sponsor lab\n\nThe next cell uses the application simulator and default inputs. Each case has an independent exponential clock. Only its first qualifying request during the day counts. Inspect the first day and the paired outcomes over 40 days. Try a cap of 500 sen. Can any item still be completed? The single-batch experiment above uses a different demand distribution."
        ),
        nb.v4.new_code_cell(
            "from types import SimpleNamespace as Inputs\n"
            + policies
            + "\n"
            + simulator
            + """
scenario = Inputs(count=5, budget=5000, cap=5000, minimum=100, partial=True,
    arrivals=3, items=[Inputs(cost=x,weight=w) for x,w in
    zip([1500,3000,1000,4500,2000],[2,4,1,5,3])])
preview = compare(scenario)
print(json.dumps(preview,indent=2))
assert all(sum(row["awards"][j] for row in preview["example"]) <= scenario.budget for j in range(5))
assert preview["results"][2]["losses"] == 0
"""
        ),
        nb.v4.new_markdown_cell(
            "## Fourteen days of changing needs\n\nThe grant ceiling is RM10 per case per day. Costs can rise, and some gaps exceed the ceiling. Compare one RM30 daily pool with two RM15 pools, where the second covers only even IDs. Unspent funds expire daily. Jain measures equality of total awards across all cases, irrespective of need."
        ),
        nb.v4.new_code_cell(
            source("ml/longitudinal.py")
            + '\nrolling = report()\nprint(json.dumps(rolling,indent=2))\nassert rolling["single"]["A1"]["closed"] > rolling["single"]["A3"]["closed"]'
        ),
        nb.v4.new_markdown_cell(
            "## Interpretation\n\nA3 wins its single-batch objective. It strands expensive requests when partial payments across days matter. A1 closes more in the rolling scenario. A2 reaches more distinct recipients. These are simulations, with no verified change to welfare, donor behavior or clinical priority."
        ),
        nb.v4.new_markdown_cell(
            "## Could the fund absorb a drop in donors?\n\nFor 1,000 monthly visitors, assume RM20 per donor, a 1:1 match capped at RM10 per gift, RM250 sponsor budget, a hypothetical 3% fee on direct gifts, no fixed fee and RM50 infrastructure. All gifts qualify. Compare against 50 donors without matching. Change the donor count to stress the assumption. This is arithmetic, not an estimate of the effect of matching. No labor, taxes, refunds or sponsor transfer fees are included."
        ),
        nb.v4.new_code_cell(source("ml/viability.py") + "\nprint(sensitivity())"),
    ]
    for i, cell in enumerate(cells):
        cell.id = f"paw-{i}"
    return nb.v4.new_notebook(cells=cells)


book = build()
path = Path("ml/milestones.ipynb")
if "--write" in sys.argv:
    path.write_text(nb.writes(book) + "\n")
assert nb.read(path, as_version=4).cells == book.cells
NotebookClient(book, timeout=90, kernel_name="python3").execute()
print("Milestone notebook executed")
