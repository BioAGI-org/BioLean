"""Check the two specimen manifests against NCBI SRA metadata. No sequence downloads.

Run from the repo root with uv run --locked python -m scripts.conjectures.archive
Add --survey to repeat the broader search. Its hit counts are live.
"""

import argparse
import json
import re
import time
import unicodedata
import xml.etree.ElementTree as ET
from collections import Counter
from collections.abc import Iterable, Iterator
from pathlib import Path
from urllib.parse import urlencode

from scripts.conjectures.check_sources import fetch

DATA = Path(__file__).resolve().parents[2] / "data/conjectures"
EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
QUERY = '"Arachis"[Organism] AND "RNA-Seq"[Strategy]'
LEAF_RUNS = {f"SRR{n}" for n in range(5409257, 5409272)}
MOTH_RUNS = {"ERR11867197", "ERR11872546", "ERR11872547", "ERR11872548", "ERR11872549"}


def packages(term: str) -> Iterator[ET.Element]:
    """Use SRA UIDs, which differ from the numeric part of SRX accessions."""
    search = urlencode(dict(db="sra", retmode="json", retmax=10000, term=term))
    result = json.loads(fetch(EUTILS + "esearch.fcgi?" + search))["esearchresult"]
    ids = result["idlist"]
    if not ids or len(set(ids)) != len(ids) or len(ids) != int(result["count"]):
        raise ValueError("Empty or incomplete SRA search")
    for i in range(0, len(ids), 120):
        time.sleep(0.4)  # stay below the public E-utilities request limit
        batch = ids[i:i + 120]
        args = urlencode(dict(db="sra", retmode="xml", id=",".join(batch)))
        root = ET.fromstring(fetch(EUTILS + "efetch.fcgi?" + args))
        if root.tag != "EXPERIMENT_PACKAGE_SET" or len(root.findall("EXPERIMENT_PACKAGE")) != len(batch):
            raise ValueError("Incomplete SRA batch")
        yield from root


def candidate(text: str) -> bool:
    """A search hit needs manual adjudication. Word order does not prove parentage."""
    folded = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return bool(
        ("ipaensis" in folded and "duranensis" in folded)
        or ("30076" in folded and "14167" in folded)
        or re.search(r"ipa[ _-]?dur|dur[ _-]?ipa|reciprocal|diploid hybrid", folded)
    )


def survey(rows: Iterable[ET.Element]) -> tuple[int, int, Counter]:
    experiments, studies, matches = set(), set(), Counter()
    for row in rows:
        study = row.find("STUDY").attrib["accession"]
        exp = row.find("EXPERIMENT").attrib["accession"]
        if exp in experiments:
            raise ValueError(f"Duplicate experiment {exp}")
        experiments.add(exp)
        studies.add(study)
        nodes = [row.find(t) for t in ("EXPERIMENT", "STUDY", "SAMPLE")]
        text = " ".join(" ".join(n.itertext()) + " " + " ".join(n.attrib.values()) for n in nodes)
        if candidate(text):
            matches[study] += 1
    return len(experiments), len(studies), matches


def manifest(rows: Iterable[ET.Element], wanted: set[str], *, leaf: bool) -> str:
    """One row per run. Preserve specimen identity across technical runs."""
    records = {}
    for row in rows:
        for run in row.findall("RUN_SET/RUN"):
            key = run.attrib["accession"]
            if key not in wanted:
                continue
            if key in records:
                raise ValueError(f"Duplicate run {key}")
            sample = row.find("SAMPLE")
            attrs = {x.findtext("TAG").replace(" ", "_"): x.findtext("VALUE")
                     for x in sample.findall("SAMPLE_ATTRIBUTES/SAMPLE_ATTRIBUTE")}
            ids = sample.findall('IDENTIFIERS/EXTERNAL_ID[@namespace="BioSample"]')
            if len(ids) != 1 or not ids[0].text:
                raise ValueError(f"Missing or ambiguous BioSample for {key}")
            biosample = ids[0].text
            experiment = row.find("EXPERIMENT").attrib["accession"]
            if leaf:
                strategy = row.findtext("EXPERIMENT/DESIGN/LIBRARY_DESCRIPTOR/LIBRARY_STRATEGY")
                if strategy != "RNA-Seq":
                    raise ValueError(f"Expected RNA-Seq for {key}, got {strategy}")
                fields = (attrs["tissue"], attrs.get("isolate") or attrs.get("ecotype"), attrs["replicate"])
            else:
                fields = (attrs["specimen_id"], attrs["tolid"], attrs["sex"])
            records[key] = (experiment, biosample, *fields)
    if records.keys() != wanted:
        raise ValueError(f"Missing runs {sorted(wanted - records.keys())}")
    suffix = "tissue\tsource\treplicate" if leaf else "specimen\tToLID\tsex"
    header = f"run\texperiment\tBioSample\t{suffix}"
    return "\n".join([header] + ["\t".join((r, *records[r])) for r in sorted(records)]) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--survey", action="store_true")
    args = parser.parse_args()
    for name, ids in [("arachis", LEAF_RUNS), ("footman", MOTH_RUNS)]:
        live = manifest(packages(" OR ".join(sorted(ids))), ids, leaf=name == "arachis")
        if live != (DATA / f"{name}.tsv").read_text():
            raise SystemExit(f"Check {name} against current SRA metadata")
        print(f"{name} matched {len(ids)} runs")
    if args.survey:
        experiments, studies, hits = survey(packages(QUERY))
        print(f"{experiments} experiments in {studies} studies, {hits.total()} candidates")
        for study, count in sorted(hits.items()):
            print(study, count)


if __name__ == "__main__":
    main()
