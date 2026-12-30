"""A conditional test of a channel pattern in two different source groups.

Indices for a Boolean table:
0 original low channel, original low group        (given False)
1 original high channel, original low group       (unknown)
2 original low channel, original high group       (unknown)
3 original high channel, original high group      (given True)

One bit records a strict majority in a qualified panel. No generation of
laboratory procedures or inference of a causal mechanism is involved.
"""

from dataclasses import dataclass
from itertools import combinations, product


@dataclass(frozen=True)
class Result:
    survivors: int
    answer: str
    plans: tuple[tuple[int, ...], ...]


def solve(*, interactions: bool, crossed: tuple[bool | None, bool | None] = (None, None)) -> Result:
    """Keep every tied minimum. No surviving table means conflict, never success."""
    facts = (False, *crossed, True)
    channel = (False, True, False, True)
    live = []
    for rule in product((False, True), repeat=4):
        # The restricted class consists of the six functions of at most one input.
        if not interactions and not (rule[:2] == rule[2:] or rule[::2] == rule[1::2]):
            continue
        if all(obs is None or rule[i] == obs for i, obs in enumerate(facts)):
            live.append(rule)
    if not live:
        return Result(0, "conflict", ())
    if channel not in live or len(live) == 1:
        return Result(len(live), "yes" if channel in live else "no", ((),))
    # Only one table assigns the event to the high channel in both groups.
    # Every other survivor must differ from it on at least one selected cell.
    unknown = [i for i, obs in enumerate(facts) if obs is None]
    for n in range(1, len(unknown) + 1):
        plans = tuple(tests for tests in combinations(unknown, n)
                      if all(rule == channel or any(rule[i] != channel[i] for i in tests)
                             for rule in live))
        if plans:
            return Result(len(live), "open", plans)
    raise AssertionError("Distinct Boolean tables must differ somewhere")


def describe(case: dict, crossed: tuple[bool | None, bool | None]) -> list[str]:
    low, high = case["low"], case["high"]
    names = {1: f"{high} in the {low} group", 2: f"{low} in the {high} group"}
    lines = [
        f"Two source groups ({case['strata']}): {case['observations']}.",
        f"Does only {high} show a majority for {case['event']} in both groups?",
    ]
    for mode in (False, True):
        result = solve(interactions=mode, crossed=crossed)
        model = "all Boolean rules" if mode else "one-factor rules"
        plan = " or ".join(" + ".join(names[t] for t in tests) for tests in result.plans)
        noun = "survivor" if result.survivors == 1 else "survivors"
        lines.append(f"{model}: {result.survivors} {noun}, {result.answer}"
                     + (f", need {plan}" if plan else ""))
    return lines
