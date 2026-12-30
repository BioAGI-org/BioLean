"""Offline audit of specimen identity and expression arithmetic for Genome Gazing."""

import csv
from collections import Counter
from io import StringIO
from xml.etree import ElementTree as ET

import pytest

from scripts.conjectures import archive, utricle
from scripts.conjectures.check_sources import expression_table, numbers


def table(name):
    with (archive.DATA / f"{name}.tsv").open() as f:
        return list(csv.DictReader(f, delimiter="\t"))


def test_runs_are_not_directions_or_animals():
    leaf = table("arachis")
    assert len(leaf) == len(archive.LEAF_RUNS) == 15
    assert {r["run"] for r in leaf} == archive.LEAF_RUNS
    assert {r["tissue"] for r in leaf} == {"leaf"}
    f1 = [r for r in leaf if r["source"] == "IpaDur2 diploid hybrid"]
    assert [r["run"] for r in f1] == ["SRR5409263", "SRR5409264", "SRR5409265"]
    assert len({r["BioSample"] for r in f1}) == 3
    assert sum("allotetraploid" in r["source"] for r in leaf) == 6

    moth = table("footman")
    assert len(moth) == len(archive.MOTH_RUNS) == 5
    assert {r["run"] for r in moth} == archive.MOTH_RUNS
    assert Counter(r["specimen"] for r in moth) == {"SAN00002654": 1, "Ox000067": 4}
    assert len({r["BioSample"] for r in moth}) == 2


def test_search_hits_require_review():
    assert archive.candidate("A. ipaënsis and A. duranensis")
    assert archive.candidate("DurIpa7")
    assert archive.candidate("V14167 × K30076")
    assert not archive.candidate("Arachis duranensis leaf")
    package = ET.fromstring("""<EXPERIMENT_PACKAGE>
       <EXPERIMENT accession="SRX1" alias="IpaDur"/><STUDY accession="SRP1"/>
       <SAMPLE/><RUN_SET><RUN accession="SRR1"/><RUN accession="SRR2"/></RUN_SET>
       </EXPERIMENT_PACKAGE>""")
    assert archive.survey([package]) == (1, 1, {"SRP1": 1})
    with pytest.raises(ValueError, match="Duplicate experiment"):
        archive.survey([package, package])
    with pytest.raises(ValueError, match="Missing runs"):
        archive.manifest([package], {"SRR999"}, leaf=True)


def test_one_direction_expression_contrast():
    selected, other = table("peanut-expression")
    for row in (selected, other):
        assert sum(int(row[k]) for k in ("maternal_below_10pct", "paternal_below_10pct",
                                         "neither_extreme")) == int(row["total_loci"])
    assert selected["group"] == "half-methylated" and other["group"] == "other"
    assert (int(selected["maternal_below_10pct"]), int(selected["total_loci"])) == (64, 98)
    assert (int(other["maternal_below_10pct"]), int(other["total_loci"])) == (295, 15480)
    assert (int(selected["paternal_below_10pct"]), int(other["paternal_below_10pct"])) == (1, 317)


def test_figure_and_text_must_agree():
    page = ("under 10% of reads) at 2 of 3 testable genes. "
            "expression was paternal (over 90% of leaf RNA-seq reads) at 2 of 3 "
            "half-methylated genes and maternal at 1, compared with 11 and 7 of 1,000 other genes")
    assert expression_table(page).splitlines()[1:] == [
        "half-methylated\t3\t2\t1\t0", "other\t1000\t11\t7\t982"]
    with pytest.raises(ValueError, match="differs"):
        expression_table(page.replace("2 of 3 testable", "1 of 3 testable"))
    with pytest.raises(ValueError, match="Impossible"):
        expression_table(page.replace("maternal at 1", "maternal at 3"))


def test_leaf_manifest_checks_the_assay_and_namespace():
    package = ET.fromstring("""<EXPERIMENT_PACKAGE>
      <EXPERIMENT accession="SRX1"><DESIGN><LIBRARY_DESCRIPTOR>
        <LIBRARY_STRATEGY>RNA-Seq</LIBRARY_STRATEGY>
      </LIBRARY_DESCRIPTOR></DESIGN></EXPERIMENT>
      <SAMPLE><IDENTIFIERS><EXTERNAL_ID namespace="other">wrong</EXTERNAL_ID>
        <EXTERNAL_ID namespace="BioSample">SAM1</EXTERNAL_ID></IDENTIFIERS>
        <SAMPLE_ATTRIBUTES>
          <SAMPLE_ATTRIBUTE><TAG>tissue</TAG><VALUE>leaf</VALUE></SAMPLE_ATTRIBUTE>
          <SAMPLE_ATTRIBUTE><TAG>isolate</TAG><VALUE>F1</VALUE></SAMPLE_ATTRIBUTE>
          <SAMPLE_ATTRIBUTE><TAG>replicate</TAG><VALUE>1</VALUE></SAMPLE_ATTRIBUTE>
        </SAMPLE_ATTRIBUTES></SAMPLE>
      <RUN_SET><RUN accession="SRR1"/></RUN_SET>
      </EXPERIMENT_PACKAGE>""")
    row = archive.manifest([package], {"SRR1"}, leaf=True).splitlines()[1]
    assert row == "SRR1\tSRX1\tSAM1\tleaf\tF1\t1"
    package.find(".//LIBRARY_STRATEGY").text = "Bisulfite-Seq"
    with pytest.raises(ValueError, match="Expected RNA-Seq"):
        archive.manifest([package], {"SRR1"}, leaf=True)
    package.find(".//EXTERNAL_ID").set("namespace", "BioSample")
    with pytest.raises(ValueError, match="ambiguous BioSample"):
        archive.manifest([package], {"SRR1"}, leaf=True)


def test_card_categories_are_extracted_in_order():
    assert numbers("eight three two three", r"(\w+) (\w+) (\w+) (\w+)") == (8, 3, 2, 3)
    with pytest.raises(ValueError):
        numbers("ambiguous three", r"(\w+) (\w+)")


def test_matrix_gates_and_total_normalization():
    # First five rows are focal genes. Markers are rows 6 and 7. The last row
    # contributes to library totals only. Column 2 has just one marker.
    features = [*utricle.GENES.values(), *utricle.MARKERS.values(), "other"]
    matrix = """%%MatrixMarket matrix coordinate integer general
% fixture
8 3 8
1 1 2
1 2 3
1 3 1
6 1 1
7 1 1
7 2 2
8 1 6
8 3 9
"""
    values, totals = utricle.counts(StringIO("\n".join(g + "\tname" for g in features)), StringIO(matrix))
    assert totals == [10, 5, 10]
    result = list(utricle.compare(values, totals))
    assert result[0] == ("both", "Kif28", 1, 1, 2, 1, 10, 10, "2.000")
    assert result[5] == ("either", "Kif28", 2, 1, 5, 1, 15, 10, "3.333")
    assert result[1][-1] == "NA"
    with pytest.raises(ValueError, match="ambiguous"):
        utricle.counts(StringIO("Kif28\tbad"), StringIO(matrix))
    with pytest.raises(ValueError, match="Incomplete"):
        utricle.counts([g + "\tname" for g in features], StringIO(matrix.replace("8 3 8", "8 3 9")))


def test_evidence_table_recomputes_from_exact_counts():
    rows = table("utricle")
    assert len(rows) == 30
    assert {(r["sample"], int(r["months"]), r["markers"], r["gene"]) for r in rows} == {
        (sample, age, gate, gene)
        for age, sample in utricle.SAMPLES.items()
        for gate in ("both", "either")
        for gene in utricle.GENES
    }
    for r in rows:
        a, b, total_a, total_b = (int(r[k]) for k in ("pos_gene", "ref_gene", "pos_all", "ref_all"))
        assert 0 < a <= total_a and 0 < b <= total_b
        assert a * total_b > b * total_a
        assert r["fold"] == f"{a * total_b / (b * total_a):.3f}"
