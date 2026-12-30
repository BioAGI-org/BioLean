"""Plan checks of fixed-panel evidence comparisons from the offline Crux ledger.

python -m scripts.conjectures.crux
python -m scripts.conjectures.crux --entry 52 --observed 10 0 0 8
python -m scripts.conjectures.crux --target 10 --mode fixed

Reported counts guide planning. The rate audit only accepts --observed as
checked labels. The separate --panel and --crossed questions have their own inputs.
"""
import argparse
import csv
import json
import re
from bisect import bisect_right
from collections import Counter
from dataclasses import dataclass
from itertools import accumulate
from pathlib import Path

from scripts.conjectures import crux_cross, crux_premise
from scripts.conjectures.crux_sources import DATA, LEDGER, PAIRS, ROOT, Candidate, digest
from scripts.conjectures.crux_stats import recount

REVIEW = DATA / "review.tsv"
CROSS = DATA / "cross.tsv"
LEAN = ROOT / "BioLean/Examples/CruxData.lean"
EXCLUDED = {"units", "outcome", "intervening", "unclear", "scope", "repeat"}


@dataclass(frozen=True)
class Pair:
    a: int  # reported hits in the first group
    n: int
    b: int  # reported hits in the second group
    m: int

    def __post_init__(self):
        if not (0 <= self.a <= self.n and 0 <= self.b <= self.m and self.n and self.m):
            raise ValueError("Impossible count or empty denominator")

    @property
    def higher(self) -> bool:
        return self.a * self.m > self.b * self.n

    def assess(self, hits_a: int, misses_a: int, hits_b: int, misses_b: int) -> str:
        """Ask whether every completion of the unchecked labels gives the same answer."""
        if (min(hits_a, misses_a, hits_b, misses_b) < 0 or
                hits_a + misses_a > self.n or hits_b + misses_b > self.m):
            raise ValueError("Checked labels do not fit the two panels")
        if hits_a * self.m > (self.m - misses_b) * self.n:
            return "yes"
        if (self.n - misses_a) * self.m <= hits_b * self.n:
            return "no"
        return "open"

    def certificate(self) -> tuple[int, int]:
        """Smallest sufficient confirmations if the selected labels match the report.

        Each confirmation in A changes the worst-case cross-product by m and
        each in B by n. Use the greater gain first, up to the published supply.
        BioLean.Proto.Crux.Pair.check verifies sufficiency and minimality separately.
        """
        supply = (self.a, self.m - self.b) if self.higher else (self.n - self.a, self.b)
        gap = self.n * self.m + int(self.higher)
        take = [0, 0]
        for i, weight in sorted(enumerate((self.m, self.n)), key=lambda w: -w[1]):
            take[i] = min(supply[i], (gap + weight - 1) // weight)
            gap -= weight * take[i]
            if gap <= 0:
                return take[0], take[1]
        raise AssertionError("The full reported tally must determine its own direction")


@dataclass(frozen=True)
class Question:
    number: int
    scope: str
    event: str
    first: str
    second: str
    pair: Pair

    def cost(self, mode: str) -> int:
        if mode == "fixed":
            return self.pair.n + self.pair.m
        if mode == "matching":
            return sum(self.pair.certificate())
        raise ValueError(f"Unknown cost model {mode}")


def choose(questions: list[Question], target: int, mode: str) -> list[Question]:
    """One distinct, non-shareable audit per question. Ties use catalogue order by ID."""
    if not 0 <= target <= len(questions):
        raise ValueError(f"Target must be between 0 and {len(questions)}")
    return sorted(questions, key=lambda q: (q.cost(mode), q.number))[:target]


def under_budget(questions: list[Question], budget: int, mode: str) -> list[Question]:
    """Largest affordable prefix under the same no-reuse cost model as choose()."""
    if budget < 0:
        raise ValueError("Budget cannot be negative")
    ordered = choose(questions, len(questions), mode)
    total = list(accumulate(q.cost(mode) for q in ordered))
    return ordered[:bisect_right(total, budget)]


def pin(row: dict) -> str:
    # pairs_sha256 binds the full candidate list, independently of the chosen rank.
    extra = {*Candidate.__annotations__, "rank", "earlier"}
    return digest({k: v for k, v in row.items() if k not in extra})[:20]


def read_tsv(path: Path) -> dict[int, dict[str, str]]:
    out = {}
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f, delimiter="\t")
        keys = reader.fieldnames or []
        if "id" not in keys or len(set(keys)) != len(keys):
            raise ValueError(f"Invalid headers in {path.name}")
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"Malformed row in {path.name}")
            number = int(row["id"])
            if number <= 0 or number in out or str(number) != row["id"]:
                raise ValueError(f"Malformed or duplicate row {number}")
            out[number] = row
    return out


def read_candidates(path: Path, rows: dict) -> dict[int, list[dict]]:
    ordered = {i: [] for i in rows}
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f, delimiter="\t")
        keys = reader.fieldnames or []
        if set(keys) != {"id", "rank", *Candidate.__annotations__} or len(set(keys)) != len(keys):
            raise ValueError("Invalid candidate header")
        for row in reader:
            if None in row or None in row.values():
                raise ValueError("Malformed candidate")
            ident = row.pop("id")
            i = int(ident)
            if str(i) != ident or i not in ordered or row.pop("rank") != str(1 + len(ordered[i])):
                raise ValueError(f"Unknown or unordered candidate for {i}")
            ordered[i].append(row)
    for i, pairs in ordered.items():
        if (len(pairs) != int(rows[i]["candidates"])
                or digest({"pairs": pairs}) != rows[i]["pairs_sha256"]):
            raise ValueError(f"Candidate list changed for {i}")
    return ordered


def load(ledger: Path = LEDGER, review: Path = REVIEW, pairs: Path = PAIRS):
    """Do not authorize stale reviews, or count unreviewed text as a comparison."""
    rows, decisions = read_tsv(ledger), read_tsv(review)
    questions, status = [], {}
    seen = {}
    if not rows or set(decisions) - rows.keys():
        raise ValueError("Empty catalogue or unknown review ID")
    candidates = read_candidates(pairs, rows)
    for number, row in sorted(rows.items()):
        if not candidates[number]:
            if number in decisions:
                raise ValueError(f"Unexpected review or pair for {number}")
            status[number] = "no-pair" if int(row["counts"]) else "no-count"
            continue
        if number not in decisions:
            status[number] = "pending"
            continue
        d = decisions[number]
        if pin(row) != d["row_pin"]:
            raise ValueError(f"Re-review changed source or selection for {number}")
        earlier = d["earlier"].split("|") if d["earlier"] else []
        if (len(earlier) >= len(candidates[number])
                or not set(earlier) <= EXCLUDED - {"scope", "repeat"}):
            raise ValueError(f"Invalid list of skipped comparisons for {number}")
        row.update(candidates[number][len(earlier)], rank=str(len(earlier) + 1), earlier=d["earlier"])
        pair = Pair(*(int(row[k]) for k in ("a", "n", "b", "m")))
        reason = d["decision"]
        fingerprint = row["sentence_sha256"]
        if not re.fullmatch("[0-9a-f]{64}", fingerprint):
            raise ValueError(f"Missing sentence fingerprint for {number}")
        if reason == "repeat" and seen.get(fingerprint) != pair:
            raise ValueError(f"Unmatched repeat for {number}")
        status[number] = reason
        if reason in EXCLUDED:
            if reason not in {"scope", "repeat"} and len(earlier) + 1 < len(candidates[number]):
                raise ValueError(f"Unreviewed alternatives for {number}")
            continue
        if reason != "accept" or not all(d[k].strip() for k in ("event", "first", "second")):
            raise ValueError(f"Missing or invalid interpretation for {number}")
        if fingerprint in seen:
            raise ValueError(f"Repeated sentence for {number} requires review")
        seen[fingerprint] = pair
        scope = f"crux-v{int(row['version'])}-{row['block']}-{int(row['start_a'])}"
        if not re.fullmatch(r"[a-z0-9-]+", scope):
            raise ValueError(f"Invalid source location for {number}")
        questions.append(Question(number, scope, d["event"], d["first"], d["second"], pair))
    return rows, status, questions


def crossings(rows: dict, path: Path = CROSS) -> dict:
    cases = read_tsv(path)
    for number, case in cases.items():
        row = rows.get(number)
        if not row or row["cue"] != "unmatched" or pin(row) != case["row_pin"]:
            raise ValueError(f"Re-review source group mismatch for {number}")
        if case["decision"] not in {"compare", "possible", "partial", "units"}:
            raise ValueError(f"Unknown mismatch decision for {number}")
        if case["decision"] == "compare" and not all(v.strip() for v in case.values()):
            raise ValueError(f"Incomplete mismatch review for {number}")
        case["scope"] = f"groups-v{row['version']}-{row['cue_block']}-{row['cue_start']}"
        if not re.fullmatch(r"groups-v[1-9][0-9]*-[a-z0-9-]+-[0-9]+", case["scope"]):
            raise ValueError(f"Invalid mismatch source for {number}")
    return cases


def strings(*args: str) -> str:
    return ", ".join(json.dumps(s, ensure_ascii=False) for s in args)


def render_lean(rows: dict, questions: list[Question], cases: dict) -> str:
    sources = []
    for i, row in sorted(rows.items()):
        form = crux_premise.FORMS[row["quantity"]]
        sources.append(f"  ⟨{i}, {int(row['version'])}, {int(row['followups'])}, .{form}⟩")
    entries = []
    reports = []
    for index, q in enumerate(questions):
        p = q.pair
        x, y = p.certificate()
        labels = strings(q.scope, q.event, q.first, q.second)
        entries.append(f"  ⟨{q.number}, {labels}, "
                       f"⟨{p.a}, {p.n}, {p.b}, {p.m}⟩, {x}, {y}⟩")
        for report in recount(p, rows[q.number]):
            tail = "twoSided" if report.tail == "two-sided" else report.tail
            reports.append(f"  ⟨audits[{index}]'(by decide), .{tail}, "
                           f"{report.coefficient}, {report.scale}⟩")
    groups = []
    for number, case in sorted(cases.items()):
        if case["decision"] == "compare":
            labels = strings(*(case[k] for k in ("scope", "event", "low", "high", "strata")))
            groups.append(f"  ⟨{number}, {labels}⟩")
    return "\n".join([
        "import BioLean.Proto.Crux",
        "import BioLean.Proto.CruxPremise",
        "import BioLean.Proto.CruxRecount",
        "import BioLean.Examples.CruxCross",
        "",
        "/-! Generated by python -m scripts.conjectures.crux --write.",
        "Scoped comparisons and source groups. See docs/crux.md for interpretation. -/",
        "",
        "namespace BioLean.Examples.Crux",
        "open Proto.Crux",
        "",
        "def sources : List Source := [",
        ",\n".join(sources) + "]",
        "",
        "def audits : List Audit := [",
        ",\n".join(entries) + "]",
        "",
        "def crossings : List Cross.Case := [",
        ",\n".join(groups) + "]",
        "",
        "def reports : List Recount.Report := [",
        ",\n".join(reports) + "]",
        "",
        "end BioLean.Examples.Crux", "",
    ])


def export(path: Path, rows: dict, status: dict, questions: list[Question], cases: dict) -> None:
    """All records, including abstentions. Never export an empty field as a negative."""
    lookup = {q.number: q for q in questions}
    ranks = {mode: {q.number: k for k, q in enumerate(choose(questions, len(questions), mode), 1)}
             for mode in ("fixed", "matching")}
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        header = ["id", "url", "plan", "snapshot_url", "section", "source_status", "notice",
                  "followups", "quantity", "quantity_start", "premise_form", "premise_result",
                  "cue", "cue_block", "cue_start", "cross_decision", "cross_scope", "cross_event",
                  "cross_low", "cross_high", "cross_strata", "cross_observations", "cross_result",
                  "candidates", "rank", "earlier", "screen", "scope", "event", "first", "second",
                  "a", "n", "b", "m",
                  "printed_a_higher", "checked_result", "check_a_hits", "check_a_misses",
                  "check_b_hits", "check_b_misses", "matching_cost", "fixed_cost", "matching_rank", "fixed_rank",
                  "printed_p", "p_side_source", "fisher_mention", "computed_tail",
                  "recalculated_p", "matches_precision"]
        writer.writerow(header)
        for i in sorted(rows):
            row = rows[i]
            url = f"https://conjectures.claude.com/genome-gazing/{i}"
            snapshot = f"https://conjectures.claude.com/data/c/{i}/v{row['version']}/page.json"
            case = cases.get(i, {})
            group = case.get("decision") == "compare"
            plan = ("both" if group else "rate") if i in lookup else ("groups" if group else "deferred")
            fields = [i, url, plan, snapshot, row["section"], row["status"], row["notice"],
                      row["followups"], row["quantity"], row["quantity_start"],
                      crux_premise.FORMS[row["quantity"]], "open",
                      row["cue"], row["cue_block"], row["cue_start"],
                      *(case.get(k, "") for k in ("decision", "scope", "event", "low", "high",
                                                "strata", "observations")),
                      "open" if group else "", row["candidates"],
                      row.get("rank", ""), row.get("earlier", ""), status[i]]
            if i in lookup:
                q = lookup[i]
                p = q.pair
                x, y = p.certificate()
                witness = (x, 0, 0, y) if p.higher else (0, x, y, 0)
                fields.extend([q.scope, q.event, q.first, q.second, p.a, p.n, p.b, p.m,
                               "yes" if p.higher else "no", p.assess(0, 0, 0, 0),
                               *witness, x + y, p.n + p.m, ranks["matching"][i], ranks["fixed"][i]])
                checks = recount(p, row)
                fields.extend([row["p_values"], row["p_sides"], row["fisher_mention"],
                               "|".join(t.tail for t in checks),
                               "|".join(f"{float(t.exact):.12g}" for t in checks),
                               "|".join("yes" if t.agrees else "no" for t in checks)])
            writer.writerow(fields + [""] * (len(header) - len(fields)))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    portfolio = parser.add_mutually_exclusive_group()
    portfolio.add_argument("--target", type=int, help="choose this many distinct rate questions")
    portfolio.add_argument("--budget", type=int, help="maximize rate questions within this many label checks")
    parser.add_argument("--mode", choices=["matching", "fixed"], default="fixed")
    parser.add_argument("--entry", type=int, help="show one catalogue decision")
    parser.add_argument("--panel", nargs=3, type=int, metavar=("SIZE", "YES", "NO"),
                        help="explore the premise on an explicitly scoped finite panel")
    parser.add_argument("--cutoff", nargs=2, type=int, metavar=("MIN", "MAX"),
                        help="range of allowed thresholds for vague count words")
    parser.add_argument("--observed", type=int, nargs=4, metavar=("A_YES", "A_NO", "B_YES", "B_NO"))
    parser.add_argument("--crossed", nargs=2, choices=("yes", "no", "?"),
                        help="majorities for high channel in low group, then low channel in high group")
    parser.add_argument("--export", type=Path, help="save the baseline screen without scenario inputs")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--write", action="store_true", help="regenerate the Lean input")
    group.add_argument("--check", action="store_true", help="compare with the pinned Lean input")
    args = parser.parse_args()
    rows, status, questions = load()
    cases = crossings(rows)
    crossed_ids = {i for i in cases if cases[i]["decision"] == "compare"}
    by_id = {q.number: q for q in questions}
    if args.export and args.export.resolve() in {CROSS, LEDGER, PAIRS, REVIEW, LEAN}:
        parser.error("Use a separate output path for the results")
    missing = {i for i, row in rows.items() if row["cue"] == "unmatched"} - cases.keys()
    if (args.check or args.write) and (missing or "pending" in status.values()):
        parser.error("Finish outstanding rate and source group reviews before generating Lean")
    if args.entry is not None and args.entry not in rows:
        parser.error("ID absent from the pinned catalogue")
    if args.panel and (args.entry is None or not rows[args.entry]["quantity"]):
        parser.error("--panel requires an --entry with a supported count word")
    if args.cutoff and not args.panel:
        parser.error("--cutoff requires --panel")
    if args.observed is not None and args.entry not in by_id:
        parser.error("--observed requires an accepted --entry")
    if args.crossed is not None and args.entry not in crossed_ids:
        parser.error("--crossed requires an entry with a reviewed source group comparison")
    if args.target is not None and not 0 <= args.target <= len(questions):
        parser.error(f"Target must be between 0 and {len(questions)}")
    if args.budget is not None and args.budget < 0:
        parser.error("Budget cannot be negative")
    print(f"{len(rows)} records, {sum(int(r['blocks']) for r in rows.values())} evidence blocks, "
          f"{len(questions)} rate comparisons, {len(crossed_ids)} source group questions, "
          f"{len(crossed_ids | by_id.keys())} distinct entries with plans")
    print(f"{sum(int(r['followups']) for r in rows.values())} publisher follow-ups, "
          f"{sum(bool(r['quantity']) for r in rows.values())} premise count cues before scope review")
    print("  ".join(f"{s}={n}" for s, n in sorted(Counter(status.values()).items())))
    checks = [t for q in questions for t in recount(q.pair, rows[q.number])]
    print(f"{sum(t.agrees for t in checks)}/{len(checks)} printed p-values agree at displayed precision "
          "under the stated recount conventions.")
    print("All comparisons start open. Source counts are planning inputs only.")
    if args.entry is not None:
        i = args.entry
        print(f"Entry {i}: {status[i]}  https://conjectures.claude.com/genome-gazing/{i}")
        row = rows[i]
        print(f"Source v{row['version']}, {row['status']}, {row['followups']} follow-ups.")
        if row.get("earlier"):
            print(f"Reached pair {row['rank']} after skipping: {row['earlier']}")
        try:
            print(*crux_premise.describe(row["quantity"], args.panel, args.cutoff), sep="\n")
        except ValueError as e:
            parser.error(str(e))
        print(f"Limitations cue: {row['cue']}  {row['cue_block']} {row['cue_start']}".rstrip())
        if i in cases and i not in crossed_ids:
            print(f"Source group comparison deferred: {cases[i]['decision']}")
        if i in by_id:
            q = by_id[i]
            p = q.pair
            x, y = p.certificate()
            print(f"{q.scope}: is the fraction with {q.event} higher in A than in B?")
            print(f"A = {q.first} ({p.a}/{p.n}), B = {q.second} ({p.b}/{p.m})")
            print(f"Fixed plan: {p.n + p.m} labels. Conditional plan if selected labels match: "
                  f"A {'hits' if p.higher else 'misses'} = {x}, B {'misses' if p.higher else 'hits'} = {y}.")
            try:
                result = p.assess(*(args.observed or [0] * 4))
            except ValueError as e:
                parser.error(str(e))
            print(f"Decision from supplied observations: {result}")
            for test in recount(p, row):
                print(f"Printed {test.display}, Fisher {test.tail} = {float(test.exact):.8g} "
                      f"({test.side}, Fisher mention: {test.mention}, agrees: {test.agrees})")
        if i in crossed_ids:
            first, second = ({"yes": True, "no": False, "?": None}[s]
                             for s in (args.crossed or ("?", "?")))
            print(*crux_cross.describe(cases[i], (first, second)), sep="\n")
    if args.target is not None or args.budget is not None:
        chosen = (choose(questions, args.target, args.mode) if args.target is not None
                  else under_budget(questions, args.budget, args.mode))
        print(f"Baseline plan for {len(chosen)} rate questions, chosen by {args.mode} cost")
        print(f"Fixed: {sum(q.cost('fixed') for q in chosen)} label checks")
        print(f"Matching: {sum(q.cost('matching') for q in chosen)} label checks "
              "if selected published labels are accessible and confirmed")
        print("Entry IDs:", ", ".join(str(q.number) for q in chosen))
    if args.export:
        export(args.export, rows, status, questions, cases)
    if args.write:
        LEAN.write_text(render_lean(rows, questions, cases), encoding="utf-8")
    if args.check and render_lean(rows, questions, cases) != LEAN.read_text(encoding="utf-8"):
        raise SystemExit("The Lean input differs from the reviewed ledger")


if __name__ == "__main__":
    main()
