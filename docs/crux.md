# Project Crux · Which observations would change the answer?

[Explore the interactive case study](https://bioagi-org.github.io/BioLean/crux/#case)
or [download the 270-entry results table](https://bioagi-org.github.io/BioLean/crux/results.tsv).

We ran BioLean over all 270 entries in Anthropic’s
[Genome Gazing catalogue](https://conjectures.claude.com/genome-gazing).
**107 entries yielded a plan for checking a specific piece of evidence.** There are
104 comparisons of reported rates and four questions about observations made in
different groups. Entry 55 has both. The other 163 entries have no plan in this run.
**All 270 headline claims remain unadjudicated by Crux.**

Crux automates extraction, enumeration of alternatives, selection of observations
and verification of the resulting logic. An AI assistant reviewed the candidate
comparisons in context and supplied their meanings. Independent scientific review
is outstanding. The 107/270 figure (39.6%) measures coverage by this procedure.
It gives no estimate of how many conjectures are true.

## Why a matched observation matters

[Entry 55](https://conjectures.claude.com/genome-gazing/55) reports a rearrangement in
75 of 104 blood reads and 4 of 81 muscle reads. The two samples came from different
fish. A difference between the groups could look just like a difference between tissues.

Take the reported majorities provisionally. Ask whether the fraction exceeds half
in blood alone **in both groups**. Each cell represents a comparable panel of reads.

| Source group | Muscle | Blood |
|---|---|---|
| Fish represented by the muscle sample | Below half | Unknown |
| Fish represented by the blood sample | Unknown | Above half |

With the restriction that the answer depends on at most one factor, two rules fit.
The majority follows the tissue or it follows the source group. Either missing
cell distinguishes the two. Rechecking the original cells cannot distinguish them.

Allow both factors to matter and four rules fit. A single contrary observation
can now rule out the proposed pattern. A single agreeing observation leaves a
rival standing. **Both missing cells are needed to guarantee a decision.**
If the two new cells agree with each other, neither one-factor rule survives.
Crux reports a model conflict in that restricted analysis.

This is a small version of the problem that motivated the [five worked cases](conjectures.md).
Following [Stephen Muggleton](https://www.doc.ic.ac.uk/~shm/Papers/InvEnt.pdf),
we define a language of possible rules and keep those compatible with observations.
Following [Ross King and colleagues](https://www.aber.ac.uk/~dcswww/Research/bio/robotsci/publications/KingNature2004.pdf#page=3),
we look for observations on which rival rules predict different answers.
[Lean enumerates all 16 Boolean tables](../BioLean/Examples/CruxCross.lean) for this
two-by-two design and checks the cheapest separating sets using the
[existing planner](../BioLean/Proto/Conjectures.lean).
These tables describe patterns. They cannot establish a cause, ensure that matched
records exist or account for noise within a panel.

Crux flagged nine possible mismatches from the limitations text. The
[review](../data/conjectures/crux/cross.tsv) mapped four to the design above
([55](https://conjectures.claude.com/genome-gazing/55),
[70](https://conjectures.claude.com/genome-gazing/70),
[94](https://conjectures.claude.com/genome-gazing/94) and
[97](https://conjectures.claude.com/genome-gazing/97)).
Two mentioned possible differences only, two had partially matched data, and one
used different units. In 70 the same-event majority comes from a different block
than the rejected rate comparison. One cell costs one qualified panel summary.
We keep those costs separate from the individual labels below.

## How much of a reported comparison needs checking?

[Entry 52](https://conjectures.claude.com/genome-gazing/52) reports a missing segment
in 10 of 16 reads in A and 0 of 21 in B. Is the fraction in A strictly higher?

* **Before seeing any labels**, a fixed audit that must work for every possible
  outcome needs all 37. If an A label is omitted, an all-negative audit could hide
  one A hit. If a B label is omitted, an all-positive audit could hide one B miss.
* **If the published labels are individually accessible and selected calls hold up**,
  confirming ten A hits and eight B misses suffices. Even granting B every unknown
  hit, 10/16 exceeds 13/21. With seven B misses, B could reach 14/21. Lean also
  rules out any other combination of 17 confirmations.

These are alternative plans for auditing the same finite set. We have yet to check
the individual labels. A failure to confirm a selected call requires updating the
bounds. Missing or unusable records stay unknown.

For each group let the possible hit count run from the confirmed hits to the panel
size minus confirmed misses. Crux compares the two rate intervals by integer
cross-multiplication. A tie answers the strict question negatively. Otherwise
overlap can leave it open. For a positive report an A hit or B miss improves the
worst-case margin by the other panel’s size. For a negative report the useful
labels are A misses and B hits. The planner takes the larger improvement first,
up to the available supply. [Lean checks](../BioLean/Proto/Crux.lean) that every
remaining completion gives the proposed answer and that a cheaper selection of
any mixture of matching calls cannot decide it.

### Choosing any *n* of the 104 comparisons

| Questions | Cheapest fixed audits | Same questions if selected labels match | Cheapest if chosen for matching labels |
|---:|---:|---:|---:|
| 1 | 20 | 10 | 6 |
| 5 | 131 | 61 | 52 |
| 10 | 342 | 138 | 128 |
| 20 | 1,121 | 436 | 407 |
| 50 | 8,983 | 3,746 | 3,743 |
| 100 | 476,823 | 310,528 | 310,528 |
| 104 | 3,158,346 | 2,068,425 | 2,068,425 |

The unit is one binary label. The final column can choose different entries.
For example, its ten questions would cost 350 checks under the fixed rule.
Conversely, a budget of 1,000 checks covers 18 questions under the fixed rule
and 29 if we choose for matching labels and those calls hold up.
Price ties use entry ID. Taking the cheapest *n* is optimal when every label
costs one, questions have equal value, and checks are charged separately with
no reuse. The last four comparisons account for about 85% of the full fixed
cost. A read, a study and a species have very different practical costs.
These totals cannot forecast laboratory effort or realized savings.

We assume known, fixed panels and allow any unchecked calls to vary independently
in the logical sense. Shared units or structural restrictions can make these
bounds conservative. No statistical independence is needed for the bounds.
The matching plan additionally needs original per-unit calls, identities and
eligibility rules. The 1,319 files listed directly in the versioned pages were
all PNG or SVG files. The 1,712 data blocks can point to other resources.
File extensions alone say nothing about access to those records.

## How far did the automation get?

The [index](https://conjectures.claude.com/data/index.json) at revision
`1797962665`, checked on 30 December 2026, has nonconsecutive IDs from 1 to 324.
It labels 266 entries as conjectures and four as findings. Separate publisher
notices list 18 being tested, 11 with a grant in review and four experimentally
supported. Crux treats those labels as metadata.

| Step | Result |
|---|---|
| Register the conditional heading of each questions block | 270 distinct premises and 534 numbered follow-ups |
| Find a possible quantity in the premise | 94 entries, before checking what the words refer to |
| Scan 1,071 evidence blocks | 2,291 count mentions in 260 entries |
| Find two nearby counts with comparison language | 212 candidates across 122 entries |
| Review in source order, at most one rate per entry | 96 usable first candidates and 8 recovered by looking further |
| Add the source-group design | Four questions, three additional entries |

The two routes overlap. The 94 quantity cues include 43 entries with a plan
and 51 without. A cue alone earns no coverage credit.

| Catalogue section | Entries | Quantity cues | Rate plans | Entries with either plan |
|---|---:|---:|---:|---:|
| Animals and humans | 21 | 9 | 2 | 2 |
| Cellular complexity | 33 | 7 | 18 | 18 |
| Central dogma | 3 | 0 | 1 | 1 |
| Gene editors | 60 | 23 | 24 | 24 |
| Genetic codes | 44 | 22 | 16 | 16 |
| Genome rearrangement | 33 | 10 | 13 | 14 |
| Mobile DNA | 33 | 10 | 14 | 14 |
| Splicing | 43 | 13 | 16 | 18 |
| **Total** | **270** | **94** | **104** | **107** |

Of the 166 entries without a rate plan, ten lacked a recognized count and 138
lacked a matched pair. The remaining 18 had incompatible units (6), different
events (6), intervening comparisons (2), unclear meanings (2), a scope exclusion
(1) or a repeat (1). [172](https://conjectures.claude.com/genome-gazing/172)
and [316](https://conjectures.claude.com/genome-gazing/316) repeat the same
sentence and counts. We charged it once. Fingerprints do not detect all reused
datasets. Among the 104 selected tables the printed first rate is higher in 89.
Every independent audit starts open.

### Can the program recognize the original question?

It found quantity cues in **all five** earlier hand-built cases. It recovered
**none of the five complete endpoints unaided**. In 49 and 232 it found useful
comparisons about different outcomes. The four entries already labelled as
findings (31–34) also produced no plan. Coverage depends heavily on how the
evidence is written. An abstention tells us about the parser's limits.

| Earlier case | Cue | Judgment the word cannot supply |
|---|---|---|
| 22 · shark receptors | most | Which receptor types are functional and count toward the denominator? |
| 49 · moths and butterflies | some | A single example can witness existence. Our earlier question asks for a majority of 16 species. |
| 152 · duplication sites | mostly | The 41 reported maternal assignments suffice among 78 sites. Their overlap with the 38-site subset is unknown. |
| 232 · peanut leaves | dozens | The earlier cutoff of 24, reciprocal requirement and panel of 98 loci are explicit modeling choices. |
| 273 · mammal gene losses | several | The number of independent lineages and the per-lineage loss criterion are separate choices. |

The [premise checker](../BioLean/Proto/CruxPremise.lean) recognizes an initial
“some” (67), “most” or “mostly” (9), “at least four” (1) and vaguer plural
counts (17). It takes the first match. It cannot determine the scope of nested
quantifiers. The caller must supply a valid panel, a predicate and, for vague
words, a range of cutoffs. All cutoffs and all completions must agree.
For example, a **hypothetical** complete count of 30/98 clears 24 but misses 36.
Further inspection of that panel cannot settle what “dozens” should mean.
Likewise any finite list of misses can leave an existence claim open in a
larger population.

The [generated Lean input](../BioLean/Examples/CruxData.lean) records source references
for the 270 premises. The 108 scoped questions are BioLean statements with zero
initial evidence weight. The theorem `unlinked` gives a useful failure test.
If two worlds give identical observations and opposite answers to the headline,
no selection from that menu can settle it. A scientist must justify a link
between the observation and the claim before a local decision can travel further.

## An arithmetic check we could complete

Thirteen of the selected sentences print 14 numerical p-values.
**All 14 agree to the displayed precision** with a fixed-margin Fisher calculation.
For example, [68](https://conjectures.claude.com/genome-gazing/68) reports 8/33 and
0/14. The one-sided result is 0.04415 and the two-sided result is 0.08430.
Both round as printed. This checks internal arithmetic only. A different test
can round to the same value. Sampling, multiplicity and validity of the labels
remain outside the check.

The [reader](../scripts/conjectures/crux_stats.py) handles exact decimal equalities
and scientific notation in the selected sentence. Three values specify sidedness
there. One more uses a one-sided Fisher description in the same block. For the
remaining ten we use the probability-ordered two-sided convention. For one-sided
checks we use the direction of the reported difference. Eight values occur in
blocks without a Fisher mention. These exploratory conventions were developed
with the data visible.

For each possible allocation of the observed total hits, count assignments by
multiplying the binomial coefficients for the two groups. Sum the selected tail
and divide by the count across both groups. The two-sided sum includes every
table at most as probable as the observed one, including ties.
[Lean checks the rounding inequalities](../BioLean/Proto/CruxRecount.lean) with
integers. Python uses exact fractions and an independent comparison with
[SciPy’s Fisher test](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.fisher_exact.html)
when SciPy is installed.

## Reproduce the run

The ordinary run is offline. Run these commands from the repository root.

```sh
uv run --locked python -m scripts.conjectures.crux --check --export /tmp/crux.tsv
uv run --locked python -m scripts.conjectures.crux --target 10 --mode fixed
uv run --locked python -m scripts.conjectures.crux --target 10 --mode matching
uv run --locked python -m scripts.conjectures.crux --budget 1000
uv run --locked python -m scripts.conjectures.crux --entry 52 --observed 10 0 0 8
uv run --locked python -m scripts.conjectures.crux --entry 55 --crossed yes '?'
uv run --locked python -m scripts.conjectures.crux --entry 232 --panel 98 30 68 --cutoff 24 36
uv run --locked pytest -q tests/test_crux.py tests/test_crux_sources.py
scripts/dev/lake.sh build BioLean.Tests.Conjectures
```

The last three scenarios are hypothetical. `--observed` takes A hits, A misses,
B hits and B misses. `--crossed` takes the high channel in the low group, then
the low channel in the high group. `?` withholds an observation. `--panel` takes
size, positives and negatives. The TSV always exports the unmodified baseline.
Blank fields mean inapplicable or unavailable. Filter \`plan\` to distinguish
rate, group, combined and deferred entries. Sort by \`fixed_rank\` or
\`matching_rank\` for the two portfolios. Both modes optimize the baseline rate
questions alone and ignore any hypothetical observations supplied for one entry.

To recheck the public source tables, use a new cache directory and a network
connection for the first invocation.

```sh
cache=$(mktemp -d)
uv run --locked python -m scripts.conjectures.crux_sources --cache "$cache"
uv run --locked python -m scripts.conjectures.crux_sources --cache "$cache" --offline
```

The [scanner](../scripts/conjectures/crux_sources.py) verifies the index, version,
title, schema and evidence boundaries. It reads results and captions before each
limitations boundary, skips image lines, and screens for two integer counts in
one sentence with a short connector. Ranges, approximations and compound counts
can be ambiguous. For instance 232 lists two outcomes in each group and a naive
pairing swaps the outcome. A separate pass flags one phrase from the first
line after a limitations boundary, giving priority to source-group differences.

* [Catalogue](../data/conjectures/crux/catalogue.tsv) records versions, page and
  premise hashes, counts, cue offsets and the digest of each ordered candidate list.
* [Candidates](../data/conjectures/crux/pairs.tsv) records all 212 pairs in source
  order. Offsets count Unicode characters from the start of the named Markdown
  block, beginning at zero.
* [Rate review](../data/conjectures/crux/review.tsv) records one decision per
  candidate-bearing entry. `earlier` lists rejected candidates in order, separated
  by vertical bars. Review stops at the first usable comparison or an exclusion
  of the entire entry. The [source-group review](../data/conjectures/crux/cross.tsv)
  is separate. Both sets of decisions are tied to source fingerprints.

On drift, add `--export /tmp/crux-review` to the source command to inspect fresh
tables separately. Revisit affected meanings and exclusions before updating
their pins. The planner’s `--write` regenerates the Lean input after review.
[Tests](../BioLean/Tests/Crux.lean) check the generated witnesses and the
baseline. [Python tests](../tests/test_crux.py) independently enumerate all
possible completions and subsets of matching calls for panels of up to five
units per side.

## The next test for a grant

Have independent readers define the primary question, unit, exclusions and
acceptable evidence on a blinded sample of both covered and missed entries.
Record whether each proposed observation would actually distinguish the rival
answers. For comparisons with accessible per-unit labels, freeze the panel and
the proposed audit before revealing the checked labels. Compare decisions to a
full recount and measure retrieval time, disagreements and abstentions. The
important result would be fewer checks for the same independently verified
answers, including the cost of retrieving the evidence.
