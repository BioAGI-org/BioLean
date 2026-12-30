"""Count templates for a conditional in a source's questions block.

A recognized word is an invitation to define a scope. Even perfect counts
on the supplied panel do not in general resolve the original conditional.
"""

from dataclasses import dataclass

FORMS = {
    "": "unparsed", "some": "someWitness", "at least four": "four",
    "most": "majority", "mostly": "majority", "several": "needsCutoff",
    "dozens": "needsCutoff", "hundreds": "needsCutoff", "thousands": "needsCutoff",
}


@dataclass(frozen=True)
class Result:
    lo: int
    hi: int
    answer: str
    need_yes: int | None
    need_no: int | None


def assess(word: str, size: int, yes: int, no: int, cutoff: tuple[int, int] | None = None) -> Result:
    """All completions, all allowed integer cutoffs. None means unreachable."""
    if size <= 0 or min(yes, no) < 0 or yes + no > size:
        raise ValueError("Supply a nonempty panel and valid counts of distinct units")
    form = FORMS[word]
    if form == "unparsed":
        raise ValueError("No supported count word in this premise")
    if form == "needsCutoff":
        if cutoff is None:
            raise ValueError("Supply explicit lower and upper cutoffs for this word")
        lo, hi = cutoff
        if not 1 <= lo <= hi:
            raise ValueError("Cutoffs must be positive and ordered")
    else:
        if cutoff is not None:
            raise ValueError("This template already specifies its cutoff")
        lo = hi = {"someWitness": 1, "majority": size // 2 + 1, "four": 4}[form]
    free = size - yes - no
    need_yes = max(0, hi - yes)
    need_no = max(0, size - no + 1 - lo)
    return Result(lo, hi, "yes" if yes >= hi else "no" if size - no < lo else "open",
                  need_yes if need_yes <= free else None,
                  need_no if need_no <= free else None)


def describe(word: str, panel: list[int] | None, cutoff: list[int] | None) -> list[str]:
    if not word:
        return ["No count template for the premise."]
    lines = [f"Premise cue '{word}' ({FORMS[word]}). Check its scope and predicate first."]
    if panel is None:
        if FORMS[word] == "needsCutoff":
            lines.append("No numeric meaning assigned. Use --panel and --cutoff to explore one.")
        return lines
    result = assess(word, *panel, (cutoff[0], cutoff[1]) if cutoff else None)
    lines.append(f"Supplied finite panel only, cutoff {result.lo}..{result.hi}: {result.answer}.")
    for value, name in ((result.need_yes, "positives"), (result.need_no, "negatives")):
        lines.append(f"Additional {name} to decide: " + (str(value) if value is not None else "unreachable"))
    if result.need_yes is None and result.need_no is None:
        lines.append("Even complete counts cannot resolve these cutoffs. Clarify the meaning first.")
    return lines
