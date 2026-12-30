"""Tests for the GitHub Pages site builder (`scripts/pages/build_site.py`)."""

from __future__ import annotations

import csv
import importlib.util
import json
import re
from itertools import product
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = REPO_ROOT / "scripts" / "pages" / "build_site.py"


def _load_builder():
    spec = importlib.util.spec_from_file_location("build_site", SCRIPT_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_render_site_produces_valid_dashboard_and_svgs(tmp_path: Path) -> None:
    builder = _load_builder()
    svg_dir = tmp_path / "assets"
    payload = builder.render_site(out_dir=tmp_path, docs_assets_dir=svg_dir)

    index_html = (tmp_path / "index.html").read_text(encoding="utf-8")
    data_json = json.loads((tmp_path / "data.json").read_text(encoding="utf-8"))

    assert "__BIOLEAN_INLINE_DATA__" not in index_html
    assert "Interactive Architecture &amp; Research Tech Tree" in index_html
    assert "Progress Log &amp; Key Milestones" in index_html
    assert 'href="crux/"' in index_html
    assert (tmp_path / "crux/index.html").is_file()
    assert (tmp_path / ".nojekyll").exists()

    for svg_path in (
        tmp_path / "progress-dark.svg",
        tmp_path / "progress-light.svg",
        svg_dir / "progress-dark.svg",
        svg_dir / "progress-light.svg",
    ):
        assert svg_path.exists()
        svg_txt = svg_path.read_text(encoding="utf-8")
        assert svg_txt.startswith("<svg ")
        assert "BioLean Formalization Trajectory" in svg_txt

    assert data_json["g1"]["rows"] == 301
    assert data_json["g1"]["share"] >= 90.0
    assert len(data_json["g2"]["lists"]) == 5
    assert data_json["g3"]["large_total"] == 10
    assert data_json["g3"]["small_total"] == 100
    assert data_json["g3"]["small_at_90"] >= 4

    node_ids = {n["id"] for n in payload["tech_tree"]["nodes"]}
    assert len(node_ids) >= 20
    for edge in payload["tech_tree"]["edges"]:
        assert edge["from"] in node_ids
        assert edge["to"] in node_ids

    dec_ids = {d["id"] for d in payload["decisions"]}
    for node in payload["tech_tree"]["nodes"]:
        for d_id in node["decisions"]:
            assert d_id in dec_ids

    dates = [row["date"] for row in payload["history"]]
    assert dates == sorted(dates)
    assert len(set(dates)) == len(dates)
    assert "2026-12-22" in dates
    assert "2026-12-23" in dates


def test_crux_page_and_download_agree(tmp_path: Path) -> None:
    builder = _load_builder()
    builder.render_crux(tmp_path)
    html = (tmp_path / "index.html").read_text(encoding="utf-8")
    for path in re.findall(r'(?:href|src)="([^"#:]*)"', html):
        if not path.startswith("../"):
            assert (tmp_path / path).is_file(), path
    assert 'href="results.tsv"' in html
    with (tmp_path / "results.tsv").open(encoding="utf-8", newline="") as source:
        entries = list(csv.DictReader(source, delimiter="\t"))
    assert len(entries) == 270
    assert [int(row["id"]) for row in entries if row["plan"] == "both"] == [55]
    assert html.count('<i class="covered"></i>') == 107
    assert html.count("<i></i>") == 163
    assert "39.6%" in html and "108 questions" in html and "14 of 14" in html

    # The worked examples use different questions from the same export.
    examples = {int(row["id"]): row for row in entries}
    gar = examples[55]
    assert gar["cross_low"] == "muscle" and gar["cross_high"] == "blood"
    assert f'{gar["b"]}/{gar["m"]}' in html and f'{gar["a"]}/{gar["n"]}' in html
    audit = examples[52]
    a_hits, b_misses = int(audit["check_a_hits"]), int(audit["check_b_misses"])
    assert f'{a_hits + b_misses} specific confirmations' in html
    assert f'{a_hits}/{audit["n"]}' in html
    assert f'{int(audit["m"]) - b_misses}/{audit["m"]}' in html

    # Check both columns against *one* ranking, including all intermediate sizes.
    data = json.loads(html.split('id="crux-data" type="application/json">')[1].split("</script>")[0])
    fixed_order = sorted((e for e in entries if e["fixed_rank"]), key=lambda e: int(e["fixed_rank"]))
    assert len(data["costs"]) == len(fixed_order) == 104
    fixed = matching = 0
    for entry, values in zip(fixed_order, data["costs"], strict=True):
        fixed += int(entry["fixed_cost"])
        matching += int(entry["matching_cost"])
        assert values == [fixed, matching]
    assert data["costs"][9] == [342, 138]

    # Two sets of assumptions and three choices in each missing cell.
    options = ("yes", "no", "unknown")
    scenarios = data["scenarios"]
    assert set(scenarios) == {"-".join(k) for k in product(("single", "full"), options, options)}
    assert scenarios["single-unknown-unknown"]["plans"] == [[1], [2]]
    assert scenarios["full-unknown-unknown"]["plans"] == [[1, 2]]
    assert scenarios["single-yes-yes"]["answer"] == "conflict"
    assert scenarios["full-yes-yes"]["answer"] == "no"
    assert scenarios["full-yes-no"]["answer"] == "yes"
