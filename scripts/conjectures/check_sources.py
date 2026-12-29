"""Recheck the counts in the Lean pilot against the four published sources.

Opt in with 'uv run --locked python scripts/conjectures/check_sources.py'. Only this audit
uses the network. It never rewrites the checked-in snapshot or downloads raw reads.
"""

from __future__ import annotations

import hashlib
import html
import io
import re
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZipFile

CATALOG = "https://conjectures.claude.com/genome-gazing"
SUPPLEMENT = (
    "https://pmc-oa-opendata.s3.amazonaws.com/PMC4066788.1/"
    "supp_gku375_nar-00469-v-2014-File009.zip"
)
SHA256 = "5d67062237a60b787da80769e69294fe812137767167243d05ba36c6046b16f1"
SNAPSHOT = Path(__file__).resolve().parents[2] / "BioLean/Examples/ConjectureData.lean"


def fetch(url: str) -> bytes:
    return subprocess.check_output(
        ["curl", "--fail", "--silent", "--show-error", "--location", "--max-time", "60", url]
    )


def article(page: bytes) -> str:
    bodies = re.findall(r"<article\b[^>]*>(.*?)</article>", page.decode(), flags=re.DOTALL)
    if len(bodies) != 1:
        raise ValueError(f"Expected one catalogue article, found {len(bodies)}")
    return " ".join(html.unescape(re.sub(r"<[^>]*>", " ", bodies[0])).split())


def pair(text: str, pattern: str) -> tuple[int, int]:
    hits = re.findall(pattern, text)
    if len(hits) != 1:
        raise ValueError(f"Expected one match for {pattern!r}, found {len(hits)}")
    # The replication numerator on #273 is written out in the source.
    a, b = hits[0]
    return int(a.replace(",", "")), 4 if b == "four" else int(b.replace(",", ""))


def controls(archive: bytes, table: int) -> dict[str, list[tuple[int, ...]]]:
    """Extract only gene identifiers and reciprocal counts. Keep sites nested by gene."""
    if hashlib.sha256(archive).hexdigest() != SHA256:
        raise ValueError("Xu et al. supplement changed, review before re-pinning")
    with ZipFile(io.BytesIO(archive)) as supplement:
        doc = supplement.read(f"Supplementary_Table_S{table}.docx")
    with ZipFile(io.BytesIO(doc)) as word:
        root = ET.fromstring(word.read("word/document.xml"))
    genes: dict[str, list[tuple[int, ...]]] = {}
    header = ["m_ZB107", "p_ZB306", "m_ZB306", "p_ZB107"]
    seen_header = False
    for row in root.findall(".//{*}tr"):
        cells = ["".join(cell.itertext()).strip() for cell in row.findall("{*}tc")]
        if cells[5:9] == header:
            seen_header = True
        if not cells or not cells[0].endswith(".snp"):
            continue
        if (not seen_header or len(cells) < 11 or not re.fullmatch(r"\d+\.m\d+", cells[10])
                or not all(cell.isdecimal() for cell in cells[5:9])):
            raise ValueError(f"Unrecognized S{table} row")
        genes.setdefault(cells[10], []).append(tuple(map(int, cells[5:9])))
    if not genes:
        raise ValueError(f"No data in S{table}")
    return genes


def render(pages: dict[int, str], archive: bytes) -> str:
    # There are two different definitions of co-loss on #273. Pin their units separately.
    tpm = pair(pages[22], r"zebra shark \(([\d,]+) vs\. (\d+) transcripts")
    hybrid = pair(pages[232], r"under 10% of reads\) at (\d+) of (\d+) testable")
    screen = pair(pages[273], r"(\d+) of (\d+) losses \(69%\) were co-losses")
    total, hits = pair(
        pages[273],
        r"Of the (\d+) new lineages \([^)]*\) that had lost any core gene, "
        r"(four|\d+) \([^)]*\) had lost at least three",
    )
    outside = pair(
        pages[273], r"(\d+) of (\d+) losses outside placentals were joint, below the 25% rejection line"
    )
    lines = [
        "/-! Counts checked by scripts/conjectures/check_sources.py. See docs/conjectures.md.",
        "Anthropic, Claude Conjectures, Genome Gazing, consulted 2026-12-29.",
        "The control counts are adapted from Xu et al. (2014), doi:10.1093/nar/gku375,",
        "Tables S6 and S8, https://creativecommons.org/licenses/by/3.0/ . -/",
        "",
        "namespace BioLean.ConjectureData",
        "",
        f"def zebraTPM : Nat × Nat := {tpm}       -- #22, Fig. 3a, family vs classical",
        f"def lowMaternal : Nat × Nat := {hybrid}    -- #232, Fig. 3a, one direction",
        f"def sixGeneLosses : Nat × Nat := {screen} -- #273, discovery, events",
        f"def newLineages : Nat × Nat := {(hits, total)}   -- #273, replication, affected lineages",
        f"def nonPlacental : Nat × Nat := {outside}  -- #273, outgroup, events",
        "",
        "-- Each site gives maternal then paternal reads, first with ZB107 as mother,",
        "-- then with ZB306 as mother. Each gene is one control regardless of site count.",
        "abbrev Gene := String × List (Nat × Nat × Nat × Nat)",
    ]
    for table, name in [(6, "paternal"), (8, "accession")]:
        genes = controls(archive, table)
        lines.extend(["", f"def {name} : List Gene := ["])
        lines.append(",\n".join(f'  ("{gene}", {sites})' for gene, sites in genes.items()) + "]")
    lines.extend(["", "end BioLean.ConjectureData", ""])
    return "\n".join(lines)


def main() -> None:
    ids = set(re.findall(rb'href="/genome-gazing/(\d+)"', fetch(CATALOG)))
    if not {b"22", b"232", b"273"} <= ids:
        raise SystemExit("Pilot entries missing from the catalogue index")
    print(f"{len(ids)} distinct Genome Gazing entries")
    pages = {n: article(fetch(f"{CATALOG}/{n}")) for n in (22, 232, 273)}
    if render(pages, fetch(SUPPLEMENT)) != SNAPSHOT.read_text():
        raise SystemExit("Source counts differ from the Lean snapshot. Review before updating.")
    print("Three catalogue records and Xu et al. Tables S6/S8 match the Lean snapshot.")


if __name__ == "__main__":
    main()
