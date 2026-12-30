"""Source-only fixtures. No network, paper text, or locally cached pages required."""

import hashlib
import json

import pytest

from scripts.conjectures import crux_sources as src
from scripts.conjectures.crux_stats import extract


def block(result, limitation="A difference could reflect another factor."):
    return {"id": "ev-test", "label": "evidence",
            "markdown": f"{result}\n{src.LIMIT} {limitation}\nMethods: 1 of 2 vs. 0 of 2."}


def question(claim="some items have spots"):
    return {"label": "questions", "id": "questions",
            "markdown": f"*If {claim}…*\n\n1. **Does it change?**\n2. **When?**"}


def fixture():
    row = {"id": "7", "current_version": 3, "title": "Test", "status": "conjecture",
           "collection": "1", "section": "test",
           "versions": [{"version": 3, "path": "c/7/v3/page.json"}]}
    index = {"format": 1, "collections": [{"id": "1", "body": {"address": "genome-gazing"}}],
             "conjectures": [row], "revision": 1}
    page = {"format": 1, "schema": 2, "id": "7", "status": "conjecture", "version": 3,
            "body": {"title": "Test", "blocks": [question(), block("2 of 5 vs. 1 of 8.")]},
            "files": [{"name": "a.svg"}, {"name": "b.tsv"}]}
    return index, page


def test_offsets_and_first_pair_even_if_second_is_larger():
    text = ("# 8 of 9 vs. 2 of 3\n![7 of 10 vs. 9 of 10](a.svg)\n"
            "Δ. Rates at 2.5 hours were 3 out of the 12 compared with 1 of 1,052. "
            "In others, 9 of 10 vs. 0 of 10.")
    count, pairs = src.scan([block(text)])
    assert (count, len(pairs)) == (4, 2)
    first = pairs[0]
    assert (first.a, first.n, first.b, first.m) == (3, 12, 1, 1052)
    assert first.start_a == text.index("3 out of")
    assert first.start_b == text.index("1 of 1,052")
    assert first.sentence_sha256 == hashlib.sha256(
        b"Rates at 2.5 hours were 3 out of the 12 compared with 1 of 1,052."
    ).hexdigest()


@pytest.mark.parametrize("text", [
    "2 of 7 and 1 of 9.", "2 of 7. But 1 of 9.", "2 of 7 vs. 1 of 9 vs. 5 of 8.",
    "2 of 7 vs. 1 of 9 or 4 of 3.", "0 of 0 vs. 1 of 9.", "2 of 1 vs. 1 of 9.",
    "1.2 of 7 vs. 1 of 9.", "2 of 7.5 vs. 1 of 9.", "2 of 7% vs. 1 of 9.",
    "1–2 of 7 vs. 1 of 9.", "2 of 7–10 vs. 1 of 9.", "≥2 of 7 versus 1 of 9.",
    "≥ 2 of 7 vs. 1 of 9.", "1 – 2 of 7 vs. 1 of 9.", "2 of 7 – 10 vs. 1 of 9.",
    "2 of 7 vs. ≤\u20091 of 9.", "2 of 7 vs. > 1 of 9.", "2 of 7 vs. 1 of 9 - 12.",
    "2 of 7 vs. 1 of 9 %.", ">= 2 of 7 vs. 1 of 9.",
    "All but 2 of 7 vs. 1 of 9.", "2 of 7 versus at least 1 of 9.",
    "About 2 of 7 versus 1 of 9.", "2 of 7 versus 3 and 1 of 9.",
    "64 of 98 and 1 other, compared with 295 and 317 of 15,480.",
    "2 of 7 vs. " + "x" * 126 + " 1 of 9.",
])
def test_reject_ambiguous_pairs(text):
    assert not src.scan([block(text)])[1]


def test_signed_group_label_does_not_turn_a_denominator_into_a_range():
    # Entry 43 places a +1 category name after the denominator.
    assert list(src.counts("554 of 587 +1 cases")) == [(0, 10, 554, 587)]


@pytest.mark.parametrize("abbreviation", ["vs.", "VS.", "Vs.", "vS."])
def test_comparison_abbreviation_case_preserves_sentence_and_offsets(abbreviation):
    text = f"First. Results were 2 of 7 {abbreviation} 1 of 9. Next 3 of 6."
    counts, pairs = src.scan([block(text)])
    assert counts == 3 and len(pairs) == 1
    assert (pairs[0].start_a, pairs[0].start_b) == (text.index("2 of"), text.index("1 of"))
    assert list(src.sentences("End. lower. Upper." + src.LIMIT)) == [(0, "End. lower."), (12, "Upper.")]


def test_limitations_order_scope_and_drift():
    low = block("2 of 9.", "We cannot distinguish the answers.")
    high = block("5 of 6.", "They came from different sources.")
    high["id"] = "ev-high"
    assert src.limitation([low, high]) == ("unmatched", "ev-high", high["markdown"].index("came"))
    assert src.limitation([block("They were from different groups.", "None.")]) == ("none", "", "")
    for text in ("body", "body " + src.LIMIT * 2):
        with pytest.raises(ValueError, match="boundary"):
            list(src.sentences(text))


def test_premise_offsets_not_followup_or_inner_some():
    for condition, cue in [("some panels", "some"), ("a panel of some items", ""),
                           ("a panel of dozens of items", "dozens"),
                           ("most sets of at least four", "most"), ("a tally of at least four", "at least four")]:
        b = question(condition)
        result = src.premise([b])
        assert result["followups"] == 2
        assert result["quantity"] == cue
        assert result["quantity_start"] == (b["markdown"].index(cue) if cue else "")
    for b in ([], [question()] * 2, [dict(question(), markdown="missing")],
              [dict(question(), markdown=question()["markdown"].replace("2.", "3."))]):
        with pytest.raises(ValueError):
            src.premise(b)


def test_report_precision_and_tail_precedence():
    values = "one-sided *P* = 0.040, two-sided *P* = 2 × 10⁻⁵"
    assert extract(values, values) == ("0.040|2e-5", "sentence-one|sentence-two", "absent")
    assert extract("*P* = 0.07", "one-sided Fisher") == ("0.07", "block-one", "block")
    assert extract("*P* = 0.03", "not named") == ("0.03", "default-two", "absent")
    assert extract("*P* < 0.05", "Fisher") == ("", "", "")


def test_scientific_values_keep_mantissa_precision_and_exponent_in_record():
    index, page = fixture()
    page["body"]["blocks"][1] = block(
        "2 of 7 vs. 1 of 9 (one-sided *P* = 1.0 × 10⁻⁵, two-sided *P* = 0.5 × 10⁻³).")
    _, pairs = src.record(index["conjectures"][0], page)
    assert pairs[0]["p_values"] == "1.0e-5|0.5e-3"
    assert pairs[0]["p_sides"] == "sentence-one|sentence-two"
    assert extract("*P* = 0.050×10⁻¹²", "")[0] == "0.050e-12"
    assert extract("*P* = 1.0 × 10⁻", "")[0] == ""
    assert extract("*P* = 1.00", "")[0] == "1.00"


def test_source_integrity_and_offline_replay(tmp_path, monkeypatch):
    index, page = fixture()
    row = index["conjectures"][0]
    data, candidates = src.record(row, page)
    assert len(candidates) == 1 and candidates[0]["n"] == "5"
    assert (data["files"], data["other_files"], data["quantity"]) == (2, 1, "some")
    path = row["versions"][0]["path"]
    files = {src.BASE + "index.json": index, src.BASE + path: page}
    monkeypatch.setattr(src, "fetch", lambda url: json.dumps(files[url]).encode())
    monkeypatch.setattr(src.time, "sleep", lambda _: None)
    ledger = src.ledger(*src.cached(tmp_path, offline=False))
    monkeypatch.setattr(src, "fetch", lambda *_: pytest.fail("network request in offline mode"))
    assert src.ledger(*src.cached(tmp_path, offline=True)) == ledger
    # An edit outside the selected sentence must still be visible.
    assert src.ledger(index, {7: dict(page, note="changed")}) != ledger
    for changed in (dict(page, id="8"), dict(page, schema=3), dict(page, version=4),
                    dict(page, status="finding"), dict(page, body={"title": "stale"})):
        with pytest.raises(ValueError):
            src.ledger(index, {7: changed})
    for pages in ({}, {8: page}, {7: page, 8: page}):
        with pytest.raises(ValueError):
            src.ledger(index, pages)
    with pytest.raises(ValueError):
        src.ledger(dict(index, conjectures=[row, row]), {7: page})
    with pytest.raises(ValueError):
        src.current(dict(row, id="../7"))
    with pytest.raises(ValueError):
        src.current(dict(row, current_version=2))
    page["body"]["blocks"].append(block("another"))
    with pytest.raises(ValueError, match="evidence blocks"):
        src.record(row, page)
