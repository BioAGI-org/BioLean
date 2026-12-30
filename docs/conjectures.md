# Which observations would settle a Claude Conjecture?

[Project Crux](crux.md) extends this pilot across all 270 entries and reports where
the program still needs scientific judgment.

The [evidence follow-up](conjecture-evidence.md) locates the peanut runs, tests a mouse
expression prediction and extends the pilot to five questions.

**Start with [peanut leaf expression](https://conjectures.claude.com/genome-gazing/232).**
The published comparison leaves two simple rules standing. The same allele is both maternal
and from one particular parent strain. Reversing parentage makes those rules predict opposite
outcomes. Even a perfect match to the maternal rule leaves the mechanism open.

[Anthropic released Claude Conjectures on 17 December 2026](https://www.anthropic.com/conjectures).
The [Genome Gazing catalogue](https://conjectures.claude.com/genome-gazing) contained 270 distinct
entries on 29 December. We chose three to test different obstacles to inference. They cover
confounding, an incomplete denominator and selection after a large search. They are a purposive
sample. The numbers below describe these three scoped questions only.

| Catalogue idea | Decision we can check | What the source settles |
|---|---|---|
| [232 · imprinting in leaves](https://conjectures.claude.com/genome-gazing/232) | At least 24 of 98 fixed loci have under 10% maternal RNA in both directions | Open. Only one direction in this diploid panel |
| [22 · shark olfaction](https://conjectures.claude.com/genome-gazing/22) | In zebra shark, GPR139-like loci supply over half of the functional olfactory receptor types | Open. Bulk RNA gives a different denominator |
| [273 · mammalian hair cells](https://conjectures.claude.com/genome-gazing/273) | At least two independent lineages in the replication panel lost at least three of five genes | Met if we accept the reported four lineages. An independent audit is outstanding |

## A formal route from background knowledge to a question

1. **Generate explanations.** Let `B` be typed background facts and prediction rules. Search a
   restricted language for `h` such that `B ∪ {h}` entails the positive observations and none of the
   explicit negatives. Keep all consistent alternatives. This is a small instance of inductive
   logic programming inspired by [Muggleton's inverse entailment](https://www.doc.ic.ac.uk/~shm/Papers/InvEnt.pdf).
   The pilot enumerates a hand-written four-rule language. It does not run Progol or discover a
   biological mechanism from unrestricted text.
2. **Ask which predictions differ.** For each pair of surviving models that give different
   answers to the question, find a test on which their predictions differ. A panel must cover
   every such pair. [King et al.](https://www.aber.ac.uk/~dcswww/Research/bio/robotsci/publications/KingNature2004.pdf#page=3)
   used predicted outcomes and expected experimental costs. We solve a smaller, deterministic
   problem with fixed panels and no priors. We need only identify the answer, even if several
   mechanisms survive. This is the distinction behind
   [equivalence class determination](https://arxiv.org/abs/1010.3091).
3. **Keep the empirical claim open.** Each [example](../BioLean/Examples/ClaudeConjectures.lean)
   is an ordinary `Statement` with an ID for its catalogue entry and scope. Its `.hypothesis`
   citation carries the source URL and zero weight. Lean proves the initial opinion has belief 0,
   disbelief 0 and uncertainty 1. The `BLN:cc…` identifiers name local observables. They do not
   purport to be new ontology terms. The counts are a separate [snapshot](../BioLean/Examples/ConjectureData.lean).
   A successful decision never upgrades a statement to `Established`.
4. **Check what follows.** The [prototype](../BioLean/Proto/Conjectures.lean) proves that filtering
   keeps exactly the models matching all supplied facts, that a separating panel fixes the answer
   and that this extends to counts across matched units. It also proves that the cheapest plans
   cover at least *n* questions and no cheaper sublist does. Contradictory observations can leave
   no survivors. That signals a conflict. An unmeasured value contributes no fact.

There is already a route into BioLean. The [hole search](holes.md) runs rules backwards to find
missing premises. [Program 10c](programs/10c-rule-induction.md) found low judged precision for
unrestricted predictions, so a search result stays a candidate. In this pilot the existing
`Derivation.viaProcess` checks a real conditional proof. If imprinting increases DNA methylation
in the relevant leaves and that methylation lowers transcription there, the composed effect on
transcription is negative. Both premises remain obligations. The [AQA statement](../BioLean/Lib/ALevel/AQA38.lean)
`aqa_3_8_2_2_3_h` concerns **most** instances in a different context. A Lean test proves that
this claim differs from the leaf-specific premise. Even the composed effect gives no count of loci.

## What would count as evidence?

For each endpoint freeze eligibility, units and the comparison before looking at a new result.
Distinguish a qualified negative from poor coverage. With `s` confirmed hits and `f` confirmed
failures among `N` units, the possible count lies in `[s, N − f]`. An impossible tally is rejected.
Lean checks either conclusion over **all** completions in the supplied bounds. Overlapping bounds
can be conservative when different counts are correlated. These bounds describe logical possibilities.
Adjudicating biological and measurement uncertainty comes first.

### 232 · Is the low allele determined by parental role?

[Figure 3a](https://conjectures.claude.com/genome-gazing/232) reports leaf expression for a
diploid F1 with *A. ipaensis* (A) as mother and *A. duranensis* (B) as father. At 64 of 98 testable
half-methylated loci, A contributed under 10% of reads. We take **24** as a pilot interpretation of
“dozens”. The fixed panel and the two-direction criterion narrow the original adult peanut claim.
The later tetraploid comparisons change ploidy and inheritance, so they cannot supply the missing
reciprocal observation.

| Candidate rule for the low allele | A is mother | B is mother | After observing A low in the first column |
|---|---|---|---|
| Maternal | A | B | Survives |
| Paternal | B | A | Excluded |
| Always A | A | A | Survives |
| Always B | B | B | Excluded |

Seek a matched reciprocal comparison of allele-specific leaf expression with verified parentage,
comparable developmental stage, independent biological replicates and controls for allele-mapping
bias and DNA dosage. Freeze the 98 IDs and check the forward calls first. Conditional on those
calls, only the 64 forward positives can qualify. If the lower allele switches to B and remains
below 10%, count a hit. If B is reliably at or above 10%, count a failure. A balanced outcome can
fail the endpoint while falling outside the directional rule language. An imprecise or unassignable
result stays unknown. Recompute the bounds if the forward calls change.

**24 hits suffice. 41 failures rule it out.** With 23 hits and 40 failures, one locus can still
change the answer. The stopping rule is proved for every valid tally. Even if all 64 switch, the
model admits a parent-associated environmental effect with identical predictions. A mechanistic
claim needs separate evidence linking parental origin, allele-specific marks and transcription
while distinguishing maternal environment and inherited sequence effects.

### 22 · Which receptor types actually mediate smell?

[Figure 3a](https://conjectures.claude.com/genome-gazing/22) gives 4,080 versus 141 transcripts
per million in one zebra shark sample, comparing GPR139-like with classical receptors. Abundant
RNA from a few loci or from supporting cells could produce that ratio. The source also identifies
MS4A-like genes as a denominator problem.

Count each distinct functional receptor locus once in *Stegostoma tigrinum*. A qualified census
needs an audited list of eligible loci, localization to olfactory sensory cells and receptor-specific
functional evidence of an odor response, with suitable controls for background and alternative
cell types. Define the response criterion and scope of the odor panel in advance. Lack of response
to a limited panel alone leaves a candidate unresolved. Include every other eligible family in the
complement, including unclassified receptors. A missing class or no confirmed receptor leaves the
census open.

Let `F` and `O` denote the bounds on qualifying family and other loci. **Meet** when
`F.lo > O.hi`. **Miss** when `F.hi ≤ O.lo`, including ties. Otherwise obtain more information.
The synthetic pairs (1,1), (2,1) and (1,0) show why either count alone can mislead.
`census_determined` proves that any panel separating these witnesses recovers both counts for
arbitrarily large censuses. Generalizing to all sharks would additionally need a species sampling
frame and an explicit quantifier across species.

### 273 · How often did the same lineage lose several genes?

[The discovery screen](https://conjectures.claude.com/genome-gazing/273) counts 72 of 104
**gene-loss events** in groups of at least four of six genes including TMEM274. A control set
optimized for co-loss reached 92%. Discovery enrichment is sensitive to the search itself.

Use the separate five-gene test on KIF28, OFCC1, LRRC77, E230025N22Rik and Gm32742. The authors
report 13 newly affected lineages among 84 genomes outside previously implicated clades in a
109-genome nonprimate panel. Four lineages lost at least three core genes. Freeze those 13 as
the denominator for this audit. Have an independent reviewer, blinded to the original calls,
check gene identity, assembly completeness, evidence for loss and placement on the species tree.
Collapse shared ancestral events. If the proposed units cannot be justified, reopen the panel.
Treat assembly gaps as unknown. Three confirmed losses qualify a lineage and three confirmed
retentions exclude it.

**Two qualifying independent lineages suffice. Twelve exclusions rule out recurrence** in that
panel. The source's separate result outside placentals, 14 of 78 loss events, misses its 25%
criterion. It has different units and a different population. Neither result demonstrates
simultaneous loss, a common mechanism or enrichment over a null model. That last claim needs a
comparison accounting for ancestry, gene-specific loss rates and the same search over gene sets.

## How many questions could we settle?

The pilot enumerates all 32 subsets of five possible readouts. Each costs one unit and returns
a complete qualified result. Repeating the first cross cannot separate the two surviving rules.
The other four readouts are a reciprocal comparison across the panel, an independent phylogenetic
audit, and the two counts from a closed functional census.

| At least *n* scoped decisions | Require fresh results for each | Accept the published 4 of 13 |
|---|---|---|
| 1 | 1 · reciprocal **or** phylogeny | 0 · recurrence already decided |
| 2 | 2 · reciprocal and phylogeny | 1 · reciprocal |
| 3 | 4 · reciprocal, phylogeny and both census counts | 3 · reciprocal and both census counts |

The numbers count information required under this menu. One study may deliver several readouts
and a failed measurement may deliver none. No sample size or monetary cost is implied. If the
reciprocal comparison and audit each cost three units while each census count costs one, the
solver chooses the census first. No subset identifies the imprinting mechanism. For a larger
catalogue, generate candidate panels with a weighted set-cover solver, then check the proposed
coverage in Lean. Noisy measurements would need a separate likelihood model before ranking by
expected information gain.

## What was tested?

The [Lean tests](../BioLean/Tests/Conjectures.lean) exercise missing observations, conflicting
facts, impossible tallies, ties, wrong-sized panels, ambiguous mechanisms and minimum costs.
The caller must verify that each tally uses the population and counting unit of the question.

For a check on real reciprocal data, we replayed [Xu et al. (2014)](https://doi.org/10.1093/nar/gku375)
[Tables S6 and S8](https://pmc-oa-opendata.s3.amazonaws.com/PMC4066788.1/supp_gku375_nar-00469-v-2014-File009.zip)
from castor bean endosperm. The inference function receives the counts with parent order, without
the authors' class. It requires a strict under-10% low allele in each direction and agreement
across all sites for a gene.

| Published control group | Matching rule | Abstentions | Opposite calls |
|---|---:|---:|---:|
| S6 · paternal expression | 8 of 9 maternal-low | 1 | 0 |
| S8 · accession bias | 9 of 10 fixed-strain | 1 | 0 |

There are 21 sites but only 19 genes. The two abstentions, `30074.m001409` and `29629.m001355`,
missed the strict cutoff. With just one direction every definite example remains compatible with
two rules. These are selected, previously labelled controls from another species and tissue.
The replay checks allele orientation and discrimination. It cannot estimate prospective accuracy
or supply evidence for peanut imprinting.

From the repository root, run the following commands. The first two use the checked-in counts.
Only the final, optional audit fetches the live articles and the checksum-pinned supplement.
It compares the extracted counts with the snapshot and leaves the files untouched.

```sh
scripts/dev/lake.sh build BioLean.Tests.Conjectures
scripts/dev/lake.sh env lean --run BioLean/Tests/Conjectures.lean
uv run --locked pytest -q tests/test_conjectures.py
uv run --locked python scripts/conjectures/check_sources.py
```

**Next decision.** Obtain the locus-level eligibility list and matched reciprocal leaf data for
232 first. Freeze the comparison and missingness rules before inspecting new labels. If only
forward data are available, keep the statement open and prioritize the independent 273 audit.
Before expanding the sample, record the eligible catalogue denominator, costs, conflicts,
abstentions and independently adjudicated outcomes. Count a question as settled only at its
declared scope.
