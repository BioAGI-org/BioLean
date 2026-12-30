"""Cross-check the Crux planner with independent finite searches and negative controls."""

import csv
import sys
from collections import Counter
from decimal import localcontext
from fractions import Fraction
from itertools import combinations, product

import pytest

from scripts.conjectures import crux as c
from scripts.conjectures.crux_cross import Result, solve
from scripts.conjectures.crux_premise import FORMS, assess
from scripts.conjectures.crux_stats import extract, recount


def all_calls(n):
    for yes in range(n + 1):
        for no in range(n - yes + 1):
            yield yes, no


def verdict(answers):
    return "yes" if answers == {True} else "no" if answers == {False} else "open"


def test_small_panels_against_every_completion_and_subselection():
    for n, m in product(range(1, 6), repeat=2):
        observed, fixed = {}, {}
        for (a, x), (b, y) in product(all_calls(n), all_calls(m)):
            answers = {Fraction(i, n) > Fraction(j, m)
                       for i in range(a, n - x + 1) for j in range(b, m - y + 1)}
            result = verdict(answers)
            assert c.Pair(0, n, m, m).assess(a, x, b, y) == result
            observed[a, x, b, y] = result
            fixed.setdefault((a + x, b + y), set()).add(result)
        assert {plan for plan, states in fixed.items() if "open" not in states} == {(n, m)}
        for a, b in product(range(n + 1), range(m + 1)):
            p = c.Pair(a, n, b, m)
            wanted = "yes" if p.higher else "no"
            # Enumerate checks of both favourable and unfavourable calls in both panels.
            available = a, n - a, b, m - b
            optimum = min(sum(s) for s in product(*(range(i + 1) for i in available))
                          if observed[s] == wanted)
            x, y = p.certificate()
            selected = (x, 0, 0, y) if p.higher else (0, x, y, 0)
            assert all(i <= j for i, j in zip(selected, available, strict=True))
            assert observed[selected] == wanted
            assert x + y == optimum


def test_invalid_counts_and_ties():
    for cells in [(0, 0, 0, 1), (1, 2, -1, 1), (5, 4, 0, 10)]:
        with pytest.raises(ValueError):
            c.Pair(*cells)
    p = c.Pair(1, 2, 2, 4)
    assert not p.higher and p.assess(1, 1, 2, 2) == "no"
    for labels in [(1, 2, 0, 0), (0, 0, 4, 1), (0, -1, 1, 1)]:
        with pytest.raises(ValueError):
            p.assess(*labels)


def test_vague_words_all_counts_all_cutoffs():
    for n in range(1, 7):
        for (yes, no), lo in product(all_calls(n), range(1, n + 3)):
            for hi in range(lo, n + 3):
                def oracle(a, b):
                    return verdict({i >= k for i in range(a, n - b + 1) for k in range(lo, hi + 1)})

                r = assess("dozens", n, yes, no, (lo, hi))
                free = range(n - yes - no + 1)
                assert r.answer == oracle(yes, no)
                assert r.need_yes == next((i for i in free if oracle(yes + i, no) == "yes"), None)
                assert r.need_no == next((i for i in free if oracle(yes, no + i) == "no"), None)
    for args in [("", 1, 1, 0), ("some", 0, 0, 0), ("most", 3, 2, 2), ("mostly", 3, 2, -1),
                 ("most", 3, 2, 1, (1, 1)), ("several", 1, 0, 0), ("several", 1, 0, 0, (2, 1))]:
        with pytest.raises(ValueError):
            assess(*args)


def test_pilot_endpoints_are_distinct_from_lexical_cues():
    rows, state, questions = c.load()
    prior = (22, 49, 152, 232, 273)
    assert [rows[i]["quantity"] for i in prior] == ["most", "some", "mostly", "dozens", "several"]
    assert [state[i] for i in prior] == ["no-pair", "accept", "no-pair", "accept", "no-pair"]
    assert [q.number for q in questions if q.number in prior] == [49, 232]
    # Data supplied by the earlier pilot, never inferred from the trigger word.
    assert assess("mostly", 78, 41, 0).answer == "yes"
    assert assess("mostly", 38, 0, 0).need_no == 19
    assert assess("dozens", 98, 0, 34, (24, 24)).need_no == 41
    assert assess("several", 13, 4, 0, (2, 3)).answer == "yes"
    assert assess("some", 16, 8, 5).answer == "yes"
    assert assess("most", 16, 8, 5).answer == "open"
    assert assess("at least four", 3, 0, 0).answer == "no"


def test_crossed_rules_all_partial_outcomes():
    assert solve(interactions=False) == Result(2, "open", ((1,), (2,)))
    assert solve(interactions=True) == Result(4, "open", ((1, 2),))
    for a, b in product((None, True, False), repeat=2):
        for allow in (False, True):
            choices = [(x, y) for x, y in product((True, False), repeat=2)
                       if (a is None or x == a) and (b is None or y == b) and (allow or x != y)]
            answer = {(x and not y) for x, y in choices}
            got = solve(interactions=allow, crossed=(a, b))
            assert got.survivors == len(choices)
            assert got.answer == (verdict(answer) if choices else "conflict")
            if got.answer == "open":
                # Each unresolved binary coordinate can still falsify the two-factor goal.
                if allow:
                    assert got.plans == (tuple(i for i, v in enumerate((a, b), 1) if v is None),)
            else:
                assert got.plans == (((),) if choices else ())


def test_catalogue_totals_sources_and_generated_lean():
    rows, status, qs = c.load()
    cases = c.crossings(rows)
    assert len(rows) == 270 and (min(rows), max(rows)) == (1, 324)
    assert len({r["premise_sha256"] for r in rows.values()}) == len(rows)
    assert Counter(r["status"] for r in rows.values()) == {"conjecture": 266, "finding": 4}
    assert Counter(r["notice"] for r in rows.values()) == {
        "": 237, "Being tested": 18, "Grant in review": 11, "Experimentally supported": 4}
    assert Counter(FORMS[r["quantity"]] for r in rows.values()) == {
        "someWitness": 67, "four": 1, "majority": 9, "needsCutoff": 17, "unparsed": 176}
    assert [sum(int(r[k]) for r in rows.values()) for k in
            ("blocks", "counts", "candidates", "followups", "files", "other_files", "data_blocks")
            ] == [1071, 2291, 212, 534, 1319, 0, 1712]
    assert Counter(status.values()) == {"accept": 104, "intervening": 2, "no-count": 10,
                                        "no-pair": 138, "outcome": 6, "repeat": 1, "scope": 1,
                                        "unclear": 2, "units": 6}
    assert cases.keys() == {i for i, r in rows.items() if r["cue"] == "unmatched"}
    assert {i for i, r in cases.items() if r["decision"] == "compare"} == {55, 70, 94, 97}
    assert len({q.number for q in qs} | {55, 70, 94, 97}) == 107
    assert rows[172]["sentence_sha256"] == rows[316]["sentence_sha256"]
    assert (status[172], status[316]) == ("accept", "repeat")
    assert c.render_lean(rows, qs, cases) == c.LEAN.read_text(encoding="utf-8")


def test_portfolio_and_separate_fisher_recount():
    rows, _, qs = c.load()
    for mode, first_ten, total in [("matching", 128, 2068425), ("fixed", 342, 3158346)]:
        assert sum(q.cost(mode) for q in c.choose(qs, 10, mode)) == first_ten
        assert sum(q.cost(mode) for q in c.choose(qs, len(qs), mode)) == total
        for k in range(9):
            cheapest = c.choose(qs[:8], k, mode)
            assert sum(q.cost(mode) for q in cheapest) == min(
                sum(q.cost(mode) for q in selection) for selection in combinations(qs[:8], k))
        prefix = c.choose(qs, len(qs), mode)
        assert c.under_budget(qs, 0, mode) == []
        for k in range(1, len(qs) + 1):
            cost = sum(q.cost(mode) for q in prefix[:k])
            assert c.under_budget(qs, cost, mode) == prefix[:k]
            assert c.under_budget(qs, cost - 1, mode) == prefix[:k - 1]
    assert sum(q.cost("matching") for q in c.choose(qs, 10, "fixed")) == 138
    for k in (-1, 105):
        with pytest.raises(ValueError):
            c.choose(qs, k, "fixed")
    calculations = [(q.number, t) for q in qs for t in recount(q.pair, rows[q.number])]
    assert [i for i, _ in calculations] == [28, 52, 68, 68, 128, 131, 136, 218, 239, 242, 243, 258, 262, 282]
    assert all(t.agrees for _, t in calculations)
    assert sum(t.mention == "absent" for _, t in calculations) == 8
    assert sum(t.side == "default-two" for _, t in calculations) == 10
    # Six equiprobable assignments of two hits on four units, two equally extreme tails.
    row = {"p_values": "0.33|0.17|0.3", "p_sides": "default-two|sentence-one|block-one",
           "fisher_mention": "absent"}
    tests = recount(c.Pair(2, 2, 0, 2), row)
    assert [t.exact for t in tests] == [Fraction(1, 3), Fraction(1, 6), Fraction(1, 6)]
    assert [t.agrees for t in tests] == [True, True, False]


@pytest.mark.parametrize("precision", [2, 28, 50])
def test_recount_preserves_printed_digits_regardless_of_decimal_context(precision):
    text = ("*P* = 0.666666666666666666666666666667 × 10⁻¹, "
            "*P* = 0.666666666666666666666666666666 × 10⁻¹, *P* = 0.06667, *P* = 0.066670")
    row = dict(zip(("p_values", "p_sides", "fisher_mention"), extract(text, text), strict=True))
    with localcontext() as context:
        context.prec = precision
        tests = recount(c.Pair(2, 2, 0, 4), row)
    assert all(t.exact == Fraction(1, 15) for t in tests)
    assert [t.scale for t in tests] == [10**31, 10**31, 10**5, 10**6]
    assert all(Fraction(t.coefficient, t.scale) == Fraction(t.display) for t in tests)
    assert [t.agrees for t in tests] == [True, False, True, False]


def write_tsv(path, records):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]), delimiter="\t")
        writer.writeheader()
        writer.writerows(records)
    return path


def test_fail_closed_on_stale_or_ambiguous_interpretations(tmp_path):
    rows, _, _ = c.load()
    review = c.read_tsv(c.REVIEW)
    stale = tmp_path / "stale.tsv"
    source = c.read_tsv(c.LEDGER)
    changed = dict(source[55], page_sha256="0" * 64)
    source[55] = changed
    with pytest.raises(ValueError, match="Re-review"):
        c.load(write_tsv(stale, list(source.values())))
    with pytest.raises(ValueError, match="Re-review"):
        c.crossings({**rows, 55: changed})
    with pytest.raises(ValueError, match="duplicate"):
        c.read_tsv(write_tsv(stale, [rows[55], rows[55]]))
    with pytest.raises(ValueError, match="Repeated"):
        c.load(review=write_tsv(stale, [review[172], dict(review[316], decision="accept",
                                                           event="x", first="a", second="b")]))
    with pytest.raises(ValueError, match="Unmatched"):
        c.load(review=write_tsv(stale, [review[316]]))
    _, status, qs = c.load(review=write_tsv(stale, [review[52]]))
    assert status[55] == "pending" and [q.number for q in qs] == [52]


def test_alternative_pairs_are_bound_to_source_order(tmp_path):
    rows, status, questions = c.load()
    accepted = [rows[q.number] for q in questions]
    assert Counter(row["rank"] for row in accepted) == {"1": 96, "2": 6, "3": 1, "4": 1}
    assert rows[28]["earlier"] == "units" and rows[28]["a"] == "12"
    assert rows[125]["earlier"] == "outcome" and status[125] == "outcome"
    assert sum(int(r.get("rank", 0)) for r in rows.values()) == 136
    review = c.read_tsv(c.REVIEW)
    with pytest.raises(ValueError, match="Invalid list"):
        c.load(review=write_tsv(tmp_path / "r.tsv", [dict(review[28], earlier="units|units")]))
    with pytest.raises(ValueError, match="Unreviewed alternatives"):
        c.load(review=write_tsv(tmp_path / "r.tsv", [dict(review[125], earlier="")]))
    with c.PAIRS.open(encoding="utf-8") as table:
        pairs = list(csv.DictReader(table, delimiter="\t"))
    with pytest.raises(ValueError, match="Candidate list changed"):
        c.load(pairs=write_tsv(tmp_path / "p.tsv", [dict(pairs[0], a="0"), *pairs[1:]]))
    with pytest.raises(ValueError, match="unordered"):
        c.load(pairs=write_tsv(tmp_path / "p.tsv", [pairs[1], pairs[0], *pairs[2:]]))


def test_programmatic_recount_agrees_with_scipy_when_available():
    # Optional independent cross-check. No new runtime dependency for the ledger.
    stats = pytest.importorskip("scipy.stats")
    rows, _, questions = c.load()
    for q in questions:
        p = q.pair
        for t in recount(p, rows[q.number]):
            table = [[p.a, p.n - p.a], [p.b, p.m - p.b]]
            got = stats.fisher_exact(table, alternative=t.tail).pvalue
            assert got == pytest.approx(float(t.exact), rel=1e-9, abs=0)


def test_cli_and_all_row_export(monkeypatch, tmp_path, capsys):
    output = tmp_path / "results.tsv"

    def run(*args):
        monkeypatch.setattr(sys, "argv", ["crux", *args])
        c.main()
        return capsys.readouterr().out

    out = run("--entry", "52", "--target", "10", "--check", "--export", str(output))
    assert "342 label checks" in out and "supplied observations: open" in out
    table = c.read_tsv(output)
    assert len(table) == 270 and all(r["premise_result"] == "open" for r in table.values())
    assert table[52]["checked_result"] == "open" and table[52]["printed_a_higher"] == "yes"
    assert table[316]["checked_result"] == "" and not table[316]["matching_cost"]
    assert table[70]["cross_result"] == "open" and table[70]["checked_result"] == ""
    assert Counter(r["plan"] for r in table.values()) == {
        "rate": 103, "both": 1, "groups": 3, "deferred": 163}
    assert sum(int(r["matching_cost"]) for r in table.values()
               if r["fixed_rank"] and int(r["fixed_rank"]) <= 10) == 138
    assert "18 rate questions" in run("--budget", "1000")
    assert "29 rate questions" in run("--budget", "1000", "--mode", "matching")
    assert "supplied observations: yes" in run("--entry", "52", "--observed", "10", "0", "0", "8")
    assert "supplied observations: open" in run("--entry", "52", "--observed", "10", "0", "0", "7")
    assert "conflict" in run("--entry", "55", "--crossed", "yes", "yes")
    assert "Clarify" in run("--entry", "232", "--panel", "98", "30", "68", "--cutoff", "24", "36")
    for args in [("--entry", "3"), ("--entry", "52", "--observed", "17", "0", "0", "0"),
                 ("--observed", "0", "0", "0", "0"), ("--crossed", "yes", "?"),
                 ("--panel", "3", "2", "1"), ("--entry", "232", "--panel", "98", "30", "68"),
                 ("--cutoff", "5", "9"), ("--target", "105"), ("--budget", "-1"),
                 ("--target", "2", "--budget", "50")]:
        with pytest.raises(SystemExit) as err:
            run(*args)
        assert err.value.code == 2
