"""Replay the mouse expression comparison from GEO's deposited count matrices.

Pass the downloaded GSE274279_RAW.tar. Only the three utricle matrices are read.
The two markers define proxies, not the original authors' cell annotations.
"""

import argparse
import gzip
import hashlib
import tarfile
from pathlib import Path

SHA256 = "cace1b4ce5704292478340cb40006aa03c3e774e86ea05ec1bf30af6b4e0b875"
SNAPSHOT = Path(__file__).resolve().parents[2] / "data/conjectures/utricle.tsv"
SAMPLES = {3: "GSM8446837", 12: "GSM8446838", 24: "GSM8446839"}
GENES = {
    "Kif28": "ENSMUSG00000087236",
    "Ofcc1": "ENSMUSG00000047094",
    "Lrrc77": "ENSMUSG00000100962",  # Gm29133 in the deposited feature list
    "E230025N22Rik": "ENSMUSG00000044719",
    "Gm32742": "ENSMUSG00000110266",
}
MARKERS = {"Myo7a": "ENSMUSG00000030761", "Pou4f3": "ENSMUSG00000024497"}


def counts(features, matrix):
    """Read selected features and per-column totals from integer Matrix Market data."""
    ids = [line.split("\t", 1)[0] for line in features]
    wanted = GENES | MARKERS
    if any(ids.count(gene_id) != 1 for gene_id in wanted.values()):
        raise ValueError("Missing or ambiguous feature ID")
    index = {ids.index(gene_id) + 1: name for name, gene_id in wanted.items()}
    if next(matrix).strip() != "%%MatrixMarket matrix coordinate integer general":
        raise ValueError("Expected an integer count matrix")
    size = next(line for line in matrix if not line.startswith("%"))
    rows, cols, entries = map(int, size.split())
    if rows != len(ids):
        raise ValueError("Feature row count mismatch")
    totals = [0] * cols
    values = {gene: [0] * cols for gene in wanted}
    seen = 0
    for line in matrix:
        row, col, count = map(int, line.split())
        if not (1 <= row <= rows and 1 <= col <= cols and count >= 0):
            raise ValueError("Invalid matrix entry")
        totals[col - 1] += count
        if row in index:
            values[index[row]][col - 1] += count
        seen += 1
    if seen != entries:
        raise ValueError("Incomplete matrix")
    return values, totals


def compare(values, totals):
    """Pool counts within a sample. Keep the double-negative reference fixed."""
    hits = [sum(n > 0 for n in pair) for pair in zip(*(values[m] for m in MARKERS), strict=True)]
    reference = [i for i, n in enumerate(hits) if n == 0]
    for gate, minimum in [("both", 2), ("either", 1)]:
        positive = [i for i, n in enumerate(hits) if n >= minimum]
        pos_total = sum(totals[i] for i in positive)
        ref_total = sum(totals[i] for i in reference)
        if not pos_total or not ref_total:
            raise ValueError("No usable marker comparison")
        for gene in GENES:
            a = sum(values[gene][i] for i in positive)
            b = sum(values[gene][i] for i in reference)
            fold = f"{a * ref_total / (b * pos_total):.3f}" if b else "NA"
            yield gate, gene, len(positive), len(reference), a, b, pos_total, ref_total, fold


def render(path: Path) -> str:
    with path.open("rb") as source:
        if hashlib.file_digest(source, "sha256").hexdigest() != SHA256:
            raise ValueError("GSE274279 archive changed. Review before re-pinning.")
    lines = ["sample\tmonths\tmarkers\tgene\tn_pos\tn_ref\tpos_gene\tref_gene\tpos_all\tref_all\tfold"]
    with tarfile.open(path) as archive:
        for age, sample in SAMPLES.items():
            prefix = f"{sample}_{age}M_Utricle_"
            with (
                gzip.open(archive.extractfile(prefix + "features.tsv.gz"), "rt") as features,
                gzip.open(archive.extractfile(prefix + "matrix.mtx.gz"), "rt") as matrix,
            ):
                values, totals = counts(features, matrix)
            for row in compare(values, totals):
                lines.append("\t".join(map(str, [sample, age, *row])))
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    result = render(parser.parse_args().archive)
    if result != SNAPSHOT.read_text():
        raise SystemExit("Utricle counts differ from snapshot")
    print("All 30 expression comparisons matched.")
