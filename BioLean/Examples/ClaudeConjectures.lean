import BioLean.Proto.Conjectures
import BioLean.Examples.ConjectureData
import BioLean.Lib.ALevel.AQA38
import BioLean.Lib.Immune.GOCAMEntities
import BioLean.Lib.TextbookClaimsKimball.Entities

/-!
# Three scoped questions from Claude Conjectures

See `docs/conjectures.md` for the study populations, controls and narrower readings.
The facts in `ConjectureData` are published summaries. None of the hypothetical outcomes
or control data become evidence for the three statements.
-/

namespace BioLean.Examples.ClaudeConjectures
open Proto.Conjectures ConjectureData

/-- Invalid tallies do not silently become negative results through Nat subtraction. -/
def remaining (total yes no : Nat) : Option Bounds :=
  if h : yes + no ≤ total then some ⟨yes, total - no, by omega⟩ else none

namespace Peanut

def leaf : Ctx :=
  { taxon := some ⟨"NCBITaxon:3817", "Arachis"⟩, anatomy := some Textbook.R3.e_PO_0025034 }

/-- A pilot convention for "dozens". Only the 64 forward positives of 98 can
    possibly meet the two-direction criterion in this fixed panel. -/
def threshold := 24

def question : Statement :=
  let expression : Entity .process :=
    ⟨"BLN:cc232_expression", "reciprocal F1 expression in the 98-locus panel"⟩
  let hits : Entity .phenotype :=
    ⟨"BLN:cc232_switches", "count of loci with <10% maternal RNA in both directions"⟩
  proposal 232 "reciprocal-leaf" "At least 24 of 98 Arachis leaf loci have <10% maternal RNA both ways"
    (.atLeastMeasure (expression.inCtx leaf) hits threshold "loci")

def assess (switches failures : Nat) : Option Reading :=
  (remaining lowMaternal.1 switches failures).map (·.atLeast threshold)

/-- The stopping rules are jointly exhaustive on valid tallies. -/
theorem assess_eq (s f : Nat) (valid : s + f ≤ lowMaternal.1) :
    assess s f = some (if 24 ≤ s then .met else if 41 ≤ f then .missed else .unresolved) := by
  rw [assess, remaining, dite_eq_left valid, Option.map_some]
  simp only [Bounds.atLeast, Bounds.compare, Bounds.exactCount, threshold, lowMaternal, Nat.zero_add]
  split_ifs <;> first | rfl | omega

/-! A tiny one-literal rule language. For an ordered pair of strains, learn
    low(X,C) from one of mother(X,C), father(X,C), X = A or X = B. Only definite
    directional examples enter this search. Here C is identified by its mother. -/
inductive Strain
  | a | b
  deriving DecidableEq, Repr

def Strain.other : Strain → Strain
  | .a => .b
  | .b => .a

inductive Rule
  | maternal | paternal | fixed (strain : Strain)
  deriving DecidableEq, Repr

def rules : Design Rule Strain Strain where
  models := [.maternal, .paternal, .fixed .a, .fixed .b]
  predict
    | .maternal, mother => mother
    | .paternal, mother => mother.other
    | .fixed x, _ => x

/-- A = A. ipaensis. This is the pattern of a forward-positive locus,
    not a claim that all 98 loci behave alike. -/
def afterForward := rules.survivors [(.a, .a)]

/-- A direction-associated maternal environment can mimic imprinting in both
    crosses. The two causes are deliberately indistinguishable by this readout. -/
inductive Cause
  | imprint | maternalEnvironment | strain
  deriving DecidableEq, Repr

def causes : Design Cause Strain Strain where
  models := [.imprint, .maternalEnvironment, .strain]
  predict
    | .imprint, mother | .maternalEnvironment, mother => mother
    | .strain, _ => .a

/-- A mechanistic route with TWO open premises. AQA 3.8.2.2-3.h is a "most"
    claim. Its direction motivates the second premise but cannot fill the hole. -/
def imprinting := Textbook.Kimball.e_GO_0071514.inCtx leaf
def methylation := ALevel.e_BLN_dna_methylation.inCtx leaf
def transcription := Textbook.R2.e_GO_0006351.inCtx leaf

def viaMethylation
    (mark : Derivation (.effect imprinting .pos (.process methylation)))
    (silence : Derivation (.effect methylation .neg (.process transcription))) :
    Derivation (.effect imprinting .neg (.process transcription)) :=
  .viaProcess mark silence

end Peanut

namespace Shark

def zebra : Entity .taxon := ⟨"NCBITaxon:3053191", "Stegostoma tigrinum"⟩

/-- Count distinct functional receptor types once each, not molecules or transcripts. -/
def question : Statement :=
  let types : Entity .protein := ⟨"BLN:cc22_types", "distinct receptor gene products, one per locus"⟩
  let family : Entity .protein := ⟨"BLN:cc22_family", "GPR139-like receptor"⟩
  let receptors := types.refine Rel.enables Immune.GOCAM.GO_0004984
  proposal 22 "zebra-functional" "Most functional olfactory receptor types in the zebra shark are GPR139-like"
    (.quant .most (.rel Rel.isA (receptors.inCtx { taxon := some zebra }) family))

/-- No valid census, or no confirmed receptor at all, leaves the denominator open.
    The other bucket must include *all* other families, even newly discovered ones. -/
def assess (closedRoster : Bool) (family others : Bounds) : Reading :=
  if closedRoster && family.lo + others.lo > 0 then family.compare others 1 else .unresolved

/-- A bulk observation is a different predicate. It can be true in both worlds. -/
def rnaMajority : Bool := decide (zebraTPM.2 < zebraTPM.1)

end Shark

namespace HairCells

def core := ["KIF28", "OFCC1", "LRRC77", "E230025N22Rik", "Gm32742"]
def minimumGenes := 3
def minimumLineages := 2

def question : Statement :=
  let loss : Entity .process :=
    ⟨"BLN:cc273_loss", "gene loss in the 13 affected nonprimate replication lineages"⟩
  let hits : Entity .phenotype :=
    ⟨"BLN:cc273_hits", "count of independent lineages losing at least 3 of the 5 core genes"⟩
  proposal 273 "replication-panel" "At least two independent lineages in the replication panel show co-loss"
    (.atLeastMeasure (loss.inCtx { taxon := some Taxa.mammalia }) hits minimumLineages "lineages")

/-- One call per core gene in the stated order. Unknowns include assembly gaps.
    A wrong-sized panel, e.g. including TMEM274, is ineligible. -/
def lineage (calls : List (Option Bool)) : Option Reading :=
  if calls.length != core.length then none else
  (remaining core.length (calls.count (some true)) (calls.count (some false))).map
    (·.atLeast minimumGenes)

/-- The input unit is an independently adjudicated lineage, never a gene or a species. -/
def assess (confirmed excluded : Nat) : Option Reading :=
  (remaining newLineages.2 confirmed excluded).map (·.atLeast minimumLineages)

/-- Read-back of the authors' calls, conditional on accepting them. -/
def published := assess newLineages.1 (newLineages.2 - newLineages.1)

/-- A separate 25% prediction on loss events outside placentals, not on the 13 lineages. -/
def outsideQuarter : Bool := decide (nonPlacental.2 ≤ 4 * nonPlacental.1)

end HairCells

/-! ## Smallest panels for n questions

A test here returns a complete, valid readout. The costs are counts of readouts.
The witness worlds below are logical counterexamples, never observations. -/

inductive Test
  | repeatForward | reciprocal | family | others | phylogeny
  | originByMembership | resolveSpecies
  deriving DecidableEq, Repr

def menu : List Test := [.repeatForward, .reciprocal, .family, .others, .phylogeny]

def crosses (ts : List Test) : List Peanut.Strain :=
  ts.filterMap fun
    | .repeatForward => some .a
    | .reciprocal => some .b
    | _ => none

def parentPattern (ts : List Test) : Bool :=
  Peanut.rules.separates Peanut.afterForward (· == .maternal) (crosses ts)

def imprintMechanism (ts : List Test) : Bool :=
  Peanut.causes.separates Peanut.causes.models (· == .imprint) (crosses ts)

/-- Complete counts of functional family and other types. Three witnesses suffice
    to show that neither single count guarantees the strict majority decision. -/
def census : Design (Nat × Nat) Test Nat where
  models := [(1, 1), (2, 1), (1, 0)]
  predict
    | (f, _), .family => f
    | (_, o), .others => o
    | _, _ => 0

def functionalMajority := census.separates census.models fun (f, o) => decide (o < f)

/-- The witness set is enough even for arbitrarily large census counts. Two pairs
    of witnesses force both readouts, which then recover any actual pair of counts. -/
theorem census_determined {ts : List Test} (ok : functionalMajority ts = true)
    (x y : Nat × Nat) (agree : ∀ t ∈ ts, census.predict x t = census.predict y t) :
    x = y := by
  have fam : Test.family ∈ ts := by
    by_contra h
    have eq := census.separates_sound (goal := fun (f, o) => decide (o < f)) ok
      (a := (1, 1)) (b := (2, 1)) (by decide) (by decide) (by
        intro t ht
        cases t <;> first | rfl | exact (h ht).elim)
    contradiction
  have other : Test.others ∈ ts := by
    by_contra h
    have eq := census.separates_sound (goal := fun (f, o) => decide (o < f)) ok
      (a := (1, 1)) (b := (1, 0)) (by decide) (by decide) (by
        intro t ht
        cases t <;> first | rfl | exact (h ht).elim)
    contradiction
  exact Prod.ext (agree .family fam) (agree .others other)

def recurrence : Design Nat Test Nat where
  models := List.range (newLineages.2 + 1)
  predict hits t := if t == .phylogeny then hits else 0

def repeatedLoss := recurrence.separates recurrence.models (fun n => decide (HairCells.minimumLineages ≤ n))

def questions := [parentPattern, functionalMajority, repeatedLoss]
def panels (n : Nat) := cheapest menu (fun _ => 1) questions n

/-- If we accept the published replication tally, only two fresh questions remain.
    The existing reading covers one question even with an empty panel. -/
def withPublished (n : Nat) :=
  cheapest menu (fun _ => 1)
    [parentPattern, functionalMajority, fun ts =>
      HairCells.published == some .met || HairCells.published == some .missed || repeatedLoss ts] n

end BioLean.Examples.ClaudeConjectures
