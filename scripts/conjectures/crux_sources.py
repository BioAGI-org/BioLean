"""Pin a catalogue scan without committing source prose or raw scientific data.

Run with python -m scripts.conjectures.crux_sources --cache DIR. Fetch the index
and current version of each page, or use --offline to replay a local cache.
--export DIR writes both source tables for review instead of checking the pins.
"""

import argparse
import csv
import hashlib
import io
import json
import re
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path

from scripts.conjectures.check_sources import fetch
from scripts.conjectures.crux_stats import extract

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "conjectures" / "crux"
BASE = "https://conjectures.claude.com/data/"
LEDGER = DATA / "catalogue.tsv"
PAIRS = DATA / "pairs.tsv"
NUMBER = r"(?:\d{1,3}(?:,\d{3})+|\d+)"
# Require two integer fractions, not e.g. 1.5 of 9, 4 of 8%, or a coordinate range.
COUNT = re.compile(
    rf"(?<![\w.,])({NUMBER}) (?:out )?of (?:the )?({NUMBER})"
    r"(?![\w+–-]|[,.]\d)"
)
# Check adjacent operators separately so whitespace never changes a bound into
# an exact count. Keep the source untouched for the two character offsets.
BOUND_BEFORE = re.compile(r"(?:[+−–—<>≈≥≤~±/-]|[<>]=)\s*\Z")
BOUND_AFTER = re.compile(r"\s*(?:[%/]|[−–—±-]\s*\d)")
CONNECTOR = re.compile(
    r"\b(?:compared (?:with|to)|versus|vs\.|against|whereas|while|but|rather than|"
    r"in contrast to|as opposed to|and only|and just|instead of)\s", re.I
)
QUALIFIER = re.compile(
    r"\b(?:about|around|roughly|approximately|nearly|almost|at (?:most|least)|up to|"
    r"(?:more|less|fewer|greater) than|at best|over|under|all but|no more than|"
    r"at minimum|at maximum|between)\b|\d\s+(?:and|or)\s+\d+\s+of\b", re.I
)
SENTENCE_BREAK = re.compile(r"(?<!\b(?i:vs)\.)(?<!Fig\.)(?<=[.!?])\s+(?=[A-Z0-9(*])")
LIMIT = "**Limitations.**"
PREMISE = re.compile(r"\*If (.+)…\*")
QUANTITY = re.compile(r"^some\b|\b(?:most(?:ly)?|dozens|hundreds|thousands|several|at least four)\b")
FOLLOW_UP = re.compile(r"^([0-9]+)\. \*\*[^\n]*?\?\*\*", re.M)

# Textual prompts for a reader, not inferred facts. Prefer explicit sample
# mismatch over a general alternative, then use source order within a tier.
CUES = {
    "unmatched": r"\b(?:come|came|are|were|taken|drawn|obtained|sampled|collected|derived)"
                 r"\b.{0,22}\bfrom (?:different|separate)\b",
    "unseparated": r"\b(?:cannot|can’t|could not|do(?:es)? not|did not|fails? to|hard to|"
                   r"difficult to|unable to) (?:by (?:it|them)sel(?:f|ves) )?(?:distinguish|"
                   r"discriminate|separate|rule out|exclude|resolve)\b",
    "inference": r"\b(?:cannot|does not|do not|did not|could not|insufficient to) "
                 r"(?:by (?:it|them)sel(?:f|ves) )?(?:show|establish|prove|demonstrate|"
                 r"imply|confirm|tell|test|determine|indicate)\b",
    "alternative": r"\b(?:(?:may|could|might|can) (?:also |still |partly |all |simply |instead |"
                   r"just |equally )?(?:reflect|represent|explain|arise|mimic|account for|"
                   r"result from|come from|be due to|be explained by|be caused by)|need not|"
                   r"rather than|an alternative|another explanation|instead of)\b",
    "missing": r"\b(?:un(?:tested|known|clear|certain|confirmed|measured|proven|available|"
               r"resolved|verified|established|observed)|no direct evidence|not yet|not "
               r"(?:demonstrated|known|observed|established|confirmed|measured|tested|verified|"
               r"available)|has not been|have not been|remains? to be)\b",
}


def limitation(blocks: list[dict]) -> tuple[str, str, int | str]:
    for label, pattern in CUES.items():
        for block in blocks:
            start, _, rest = block["markdown"].partition(LIMIT)
            match = re.search(pattern, rest.partition("\n")[0], re.I)
            if match:
                return label, block["id"], len(start) + len(LIMIT) + match.start()
    return "none", "", ""


@dataclass(frozen=True)
class Candidate:
    block: str
    start_a: int
    start_b: int
    a: int
    n: int
    b: int
    m: int
    sentence_sha256: str
    p_values: str
    p_sides: str
    fisher_mention: str


def digest(data: dict) -> str:
    """Include the entire page, not only the publisher's embedded checksum."""
    canonical = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


def premise(blocks: list[dict]) -> dict:
    """Pin the actual conditional, separately from the follow-ups and rate proxies."""
    questions = [b for b in blocks if b["label"] == "questions"]
    if len(questions) != 1 or questions[0]["id"] != "questions":
        raise ValueError("Expected one questions block")
    text = questions[0]["markdown"]
    lead = text.partition("\n")[0]
    condition = PREMISE.fullmatch(lead)
    numbers = [int(n) for n in FOLLOW_UP.findall(text)]
    if (not condition or not numbers or numbers != list(range(1, len(numbers) + 1))
            or len(re.findall(r"^\d+\. ", text, re.M)) != len(numbers)):
        raise ValueError("Changed premise or follow-up format")
    cue = QUANTITY.search(condition.group(1))
    return dict(premise_sha256=hashlib.sha256(lead.encode()).hexdigest(),
                followups=len(numbers), quantity=cue[0] if cue else "",
                quantity_start=condition.start(1) + cue.start() if cue else "")


def notice(blocks: list[dict]) -> str:
    tags = [b["markdown"] for b in blocks if b["label"] == "outcome"]
    if not tags:
        return ""
    tag = re.match(r"^\*\*(Being tested|Experimentally supported|Grant in review)\*\*", tags[0])
    if not tag or len(tags) != 1:
        raise ValueError("Unrecognized publisher outcome")
    return tag[1]


def sentences(markdown: str):
    """Results and captions only. Offsets are Unicode characters from block start."""
    if markdown.count(LIMIT) != 1:
        raise ValueError("Expected one limitations boundary per evidence block")
    offset = 0
    for line in markdown.partition(LIMIT)[0].splitlines(keepends=True):
        if not line.lstrip().startswith(("![", "- ", "#")):
            start = 0
            for boundary in SENTENCE_BREAK.finditer(line):
                yield offset + start, line[start:boundary.start()]
                start = boundary.end()
            yield offset + start, line[start:]
        offset += len(line)


def counts(text: str):
    for match in COUNT.finditer(text):
        if BOUND_BEFORE.search(text, 0, match.start()) or BOUND_AFTER.match(text, match.end()):
            continue
        hits, size = (int(x.replace(",", "")) for x in match.groups())
        if hits <= size and size >= 2:
            yield match.start(), match.end(), hits, size


def scan(blocks: list[dict]) -> tuple[int, list[Candidate]]:
    """Use source order, never effect size. A candidate still needs semantic review."""
    total = 0
    pairs = []
    for block in blocks:
        for offset, text in sentences(block["markdown"]):
            hits = list(counts(text))
            total += len(hits)
            if len(hits) != 2 or len(COUNT.findall(text)) != 2 or QUALIFIER.search(text):
                continue
            (p, end, a, n), (q, _, b, m) = hits
            if q - end <= 125 and CONNECTOR.search(text[end:q]):
                fingerprint = hashlib.sha256(text.strip().encode()).hexdigest()
                pairs.append(Candidate(block["id"], offset + p, offset + q, a, n, b, m,
                                       fingerprint, *extract(text, block["markdown"])))
    return total, pairs


def current(row: dict) -> tuple[int, int, str]:
    ident, v = row["id"], row["current_version"]
    if (not isinstance(ident, str) or not re.fullmatch("[1-9][0-9]*", ident)
            or type(v) is not int or v <= 0):
        raise ValueError("Malformed record ID or version")
    path = f"c/{ident}/v{v}/page.json"
    if [x["path"] for x in row["versions"] if x["version"] == v] != [path]:
        raise ValueError(f"Unrecognized current version for {ident}")
    return int(ident), v, path


def record(row: dict, page: dict) -> tuple[dict, list[dict]]:
    ident, version, _ = current(row)
    if (page["id"] != row["id"] or page["version"] != version or page["schema"] != 2
            or page["format"] != 1 or row["status"] not in {"conjecture", "finding"}
            or page["status"] != row["status"] or page["body"]["title"] != row["title"]):
        raise ValueError(f"Index and page disagree for {ident}, or schema changed")
    body = page["body"]["blocks"]
    blocks = [b for b in body if b["label"] == "evidence"]
    if (not blocks or len({b["id"] for b in blocks}) != len(blocks)
            or any(not re.fullmatch("[a-z0-9-]+", b["id"]) for b in blocks)):
        raise ValueError(f"Invalid evidence blocks in {ident}")
    total, pairs = scan(blocks)
    cue, cue_block, cue_start = limitation(blocks)
    files = [f["name"] for f in page["files"]]
    ordered = [{k: str(v) for k, v in asdict(p).items()} for p in pairs]
    metadata = dict(
        id=ident, version=version, section=row["section"], status=row["status"],
        notice=notice(body), **premise(body), data_blocks=sum(b["label"] == "data" for b in body),
        files=len(files), other_files=sum(not f.endswith((".png", ".svg")) for f in files),
        blocks=len(blocks), counts=total, candidates=len(pairs), pairs_sha256=digest({"pairs": ordered}),
        cue=cue, cue_block=cue_block, cue_start=cue_start, page_sha256=digest(page),
    )
    return metadata, ordered


def ledger(index: dict, pages: dict[int, dict]) -> tuple[str, str]:
    rows = index["conjectures"]
    collections = [c["id"] for c in index["collections"] if c["body"]["address"] == "genome-gazing"]
    if (index["format"] != 1 or len(collections) != 1
            or any(r["collection"] != collections[0] for r in rows)):
        raise ValueError("Expected only the Genome Gazing collection")
    ids = [current(r)[0] for r in rows]
    if not ids or len(set(ids)) != len(ids) or set(ids) != pages.keys():
        raise ValueError("Duplicate, missing or unexpected records")
    out, pairs = io.StringIO(), io.StringIO()
    records = [record(row, pages[int(row["id"])]) for row in sorted(rows, key=lambda r: int(r["id"]))]
    writer = csv.DictWriter(out, records[0][0].keys(), delimiter="\t", lineterminator="\n")
    pair_writer = csv.DictWriter(pairs, ["id", "rank", "block", "start_a", "start_b", "a", "n", "b",
                                         "m", "p_values", "p_sides", "fisher_mention", "sentence_sha256"],
                                 delimiter="\t", lineterminator="\n")
    writer.writeheader()
    pair_writer.writeheader()
    for row, candidates in records:
        writer.writerow(row)
        for rank, candidate in enumerate(candidates, 1):
            pair_writer.writerow({"id": row["id"], "rank": rank, **candidate})
    return out.getvalue(), pairs.getvalue()


def cached(cache: Path, offline: bool) -> tuple[dict, dict[int, dict]]:
    def read(path: str) -> dict:
        target = cache / path
        if offline:
            return json.loads(target.read_bytes())
        for attempt in range(3):
            try:
                body = fetch(BASE + path)
                data = json.loads(body)
                break
            except (subprocess.CalledProcessError, json.JSONDecodeError):
                if attempt == 2:
                    raise
                time.sleep(2 ** attempt)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(body)
        time.sleep(0.15)
        return data

    index = read("index.json")
    entries = [current(r) for r in index["conjectures"]]
    with ThreadPoolExecutor(max_workers=4) as pool:
        pages = dict(zip((i for i, _, _ in entries), pool.map(read, [p for _, _, p in entries]), strict=True))
    return index, pages


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--export", type=Path, help="write new source tables to a separate directory")
    args = parser.parse_args()
    index, pages = cached(args.cache, args.offline)
    catalogue, candidates = ledger(index, pages)
    if args.export:
        if args.export.resolve() == DATA.resolve():
            parser.error("Use a separate review directory")
        args.export.mkdir(parents=True, exist_ok=True)
    print(f"Revision {index['revision']}, {len(pages)} pages")
    for table, result in ((LEDGER, catalogue), (PAIRS, candidates)):
        if args.export:
            (args.export / table.name).write_text(result, encoding="utf-8")
        elif result != table.read_text(encoding="utf-8"):
            raise SystemExit(f"{table.name} drift. Export to a separate directory and review the diff.")
        print(f"{table.name} SHA-256 {hashlib.sha256(result.encode()).hexdigest()}")


if __name__ == "__main__":
    main()
