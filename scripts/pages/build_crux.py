"""Publish the Crux report, worked example and complete offline export together."""

import json
import shutil
from dataclasses import asdict
from itertools import accumulate, product
from pathlib import Path
from string import Template

from scripts.conjectures import crux, crux_cross
from scripts.conjectures.crux_stats import recount

SOURCE = Path(__file__).with_name("crux")


def worked_example() -> dict:
    """Use the planner for every possible input. The browser only displays results."""
    options = {"unknown": None, "yes": True, "no": False}
    return {
        f"{mode}-{x}-{y}": asdict(crux_cross.solve(
            interactions=mode == "full", crossed=(options[x], options[y])
        ))
        for mode, x, y in product(("single", "full"), options, options)
    }


def audit_costs(questions: list[crux.Question]) -> list[tuple[int, int]]:
    """Compare the same entries at each size, always chosen by fixed cost."""
    ordered = crux.choose(questions, len(questions), "fixed")
    fixed = accumulate(q.cost("fixed") for q in ordered)
    matching = accumulate(q.cost("matching") for q in ordered)
    return list(zip(fixed, matching, strict=True))


def render_crux(out_dir: Path) -> None:
    rows, status, questions = crux.load()
    cases = crux.crossings(rows)
    rates = {q.number for q in questions}
    groups = {i for i, case in cases.items() if case["decision"] == "compare"}
    covered = rates | groups
    checks = [check for q in questions for check in recount(q.pair, rows[q.number])]
    costs = audit_costs(questions)
    initial = 10
    fixed, matching = costs[initial - 1]
    # A dot is one catalogue entry, including entries with two plans.
    dots = "".join('<i class="covered"></i>' if i in covered else '<i></i>' for i in sorted(rows))
    template = Template((SOURCE / "index.html").read_text(encoding="utf-8"))
    html = template.substitute(
        total=len(rows), covered=len(covered), deferred=len(rows) - len(covered),
        share=f"{len(covered) / len(rows):.1%}", rates=len(rates), groups=len(groups),
        questions=len(rates) + len(groups), dots=dots,
        matches=sum(c.agrees for c in checks), checks=len(checks),
        initial=initial, fixed=f"{fixed:,}", matching=f"{matching:,}", ratio=f"{matching / fixed:.2%}",
        data=json.dumps({"scenarios": worked_example(), "costs": costs}, separators=(",", ":")),
    )
    shutil.copytree(SOURCE, out_dir, dirs_exist_ok=True, ignore=shutil.ignore_patterns("index.html"))
    (out_dir / "index.html").write_text(html, encoding="utf-8")
    crux.export(out_dir / "results.tsv", rows, status, questions, cases)
