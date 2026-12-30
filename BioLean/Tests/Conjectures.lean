import BioLean.Examples.ConjectureFollowup
import BioLean.Tests.Crux

/-!
# Replay and adversarial checks for the open-statement pilot

Run after building this module with
`scripts/dev/lake.sh env lean --run BioLean/Tests/Conjectures.lean`.
-/

namespace BioLean.Tests.Conjectures
open Proto.Conjectures Examples.ClaudeConjectures ConjectureData

-- The catalogue is provenance. None of these entries starts with positive or negative mass.
example : Peanut.question.opinion = Opinion.vacuous := proposal_vacuous ..
example : Shark.question.opinion = Opinion.vacuous := proposal_vacuous ..
example : HairCells.question.opinion = Opinion.vacuous := proposal_vacuous ..
example : Hotspots.question.opinion = Opinion.vacuous := proposal_vacuous ..
example : Lepidoptera.question.opinion = Opinion.vacuous := proposal_vacuous ..

-- Negative type check. The textbook's quantifier and context prevent this shortcut.
example : ALevel.AQA38.aqa_3_8_2_2_3_h.claim ≠
    Claim.effect Peanut.methylation .neg (.process Peanut.transcription) := by
  intro eq
  cases eq

open Peanut in
example : afterForward = [.maternal, .fixed .a] := by decide +kernel
open Peanut in
example (first : Strain) : (rules.survivors [(.a, first)]).length = 2 := by
  cases first <;> decide +kernel
open Peanut in
example : rules.survivors [(.a, .a), (.b, .b)] = [.maternal] := by decide +kernel
open Peanut in
example : rules.survivors [(.a, .a), (.b, .a)] = [.fixed .a] := by decide +kernel
open Peanut in
example : rules.survivors [(.a, .a), (.a, .b)] = [] := by decide +kernel
open Peanut in
example : rules.separates [] (· == .maternal) [.a, .b] = false := by decide +kernel

example : parentPattern [.repeatForward] = false := by decide +kernel
example : parentPattern [.reciprocal] = true := by decide +kernel
example : imprintMechanism menu = false := by decide +kernel

-- A complete reciprocal readout settles the threshold even if each locus follows
-- a different rule. This implication assumes an admissible model at each locus.
open Peanut in
example {xs ys : List Rule}
    (same : List.Forall₂ (fun a b => a ∈ afterForward ∧ b ∈ afterForward ∧
      ∀ t ∈ crosses [.reciprocal], rules.predict a t = rules.predict b t) xs ys) :
    (threshold ≤ xs.countP (· == .maternal)) ↔ (threshold ≤ ys.countP (· == .maternal)) := by
  rw [rules.separates_count (goal := (· == .maternal)) (by decide +kernel) same]

-- Validated switches, validated failures. Unmeasured loci remain possible switches.
example : lowMaternal = (64, 98) := by decide +kernel
example : Peanut.assess 0 0 = some .unresolved := by decide +kernel
example : Peanut.assess 23 40 = some .unresolved := by decide +kernel
example : Peanut.assess 24 40 = some .met := by decide +kernel
example : Peanut.assess 23 41 = some .missed := by decide +kernel
example : Peanut.assess 24 41 = none := by decide +kernel

-- The two fictional censuses agree on the observed RNA and disagree on function.
example : zebraTPM = (4080, 141) := by decide +kernel
example : Shark.rnaMajority = true ∧
    Shark.assess true (.exactCount 2) (.exactCount 1) = .met ∧
    Shark.assess true (.exactCount 1) (.exactCount 1) = .missed := by decide +kernel
example : Shark.assess false (.exactCount 2) (.exactCount 1) = .unresolved := by decide +kernel
example : Shark.assess true (.exactCount 0) (.exactCount 0) = .unresolved := by decide +kernel
example : Shark.assess true ⟨3, 5, by decide⟩ ⟨1, 3, by decide⟩ = .unresolved := by decide +kernel
example : Shark.assess true ⟨4, 5, by decide⟩ ⟨1, 3, by decide⟩ = .met := by decide +kernel
example : Shark.assess true ⟨1, 3, by decide⟩ ⟨3, 5, by decide⟩ = .missed := by decide +kernel

-- The six-gene discovery screen, five-gene replication and outgroup differ in scope.
example : sixGeneLosses = (72, 104) ∧ newLineages = (4, 13) ∧ nonPlacental = (14, 78) :=
  by decide +kernel
example : HairCells.published = some .met ∧ HairCells.outsideQuarter = false := by decide +kernel
example : HairCells.assess 1 11 = some .unresolved := by decide +kernel
example : HairCells.assess 1 12 = some .missed := by decide +kernel
example : HairCells.lineage [some true, some true, none, some false, some false] =
    some .unresolved := by decide +kernel
example : HairCells.lineage [some true, some true, some true, none, none] =
    some .met := by decide +kernel
example : HairCells.lineage [some false, some false, some false, none, none] =
    some .missed := by decide +kernel
example : HairCells.lineage (List.replicate 6 (some true)) = none := by decide +kernel

-- A guarantee on all 78 sites need not survive restricting to the 38 unlisted ones.
example : Hotspots.whole.atLeast (majority Hotspots.total) = .met := by decide +kernel
example : Hotspots.retained = ⟨1, 38, by decide⟩ := by decide +kernel
example : Hotspots.assess 0 0 = some .unresolved := by decide +kernel
example : Hotspots.assess 19 18 = some .unresolved := by decide +kernel
example : Hotspots.assess 20 18 = some .met := by decide +kernel
example : Hotspots.assess 19 19 = some .missed := by decide +kernel
-- All maternal sites cannot fit in the 40 removed positions.
example : Hotspots.assess 0 38 = none := by decide +kernel
example : Hotspots.assess 20 19 = none := by decide +kernel

-- Freezing the meaning of "shared" matters. Only three species are undetermined.
example : Lepidoptera.species = 16 ∧ Lepidoptera.unknown = 3 := by decide +kernel
example : Lepidoptera.assess false 0 0 = some .unresolved := by decide +kernel
example : Lepidoptera.assess true 0 0 = some .met := by decide +kernel
example : Lepidoptera.assess false 0 2 = some .unresolved := by decide +kernel
example : Lepidoptera.assess false 1 0 = some .met := by decide +kernel
example : Lepidoptera.assess false 0 3 = some .missed := by decide +kernel
example : Lepidoptera.assess false 1 3 = none := by decide +kernel

-- Exhaustive panels. Costs here count complete readouts, not currency or sample size.
#guard panels 0 == [[]]
#guard (panels 1).length == 2 && (panels 1).contains [.reciprocal] && (panels 1).contains [.phylogeny]
#guard panels 2 == [[.reciprocal, .phylogeny]]
#guard panels 3 == [[.reciprocal, .family, .others, .phylogeny]]
#guard panels 4 == []
#guard withPublished 1 == [[]]
#guard withPublished 2 == [[.reciprocal]]
#guard withPublished 3 == [[.reciprocal, .family, .others]]
#guard cheapest menu (fun _ => 1) [imprintMechanism] 1 == []
#guard cheapest menu (fun | .phylogeny | .reciprocal => 3 | _ => 1) questions 1 ==
  [[.family, .others]]
#guard extendedPanels 4 == [[.reciprocal, .phylogeny, .originByMembership, .resolveSpecies]]
#guard extendedPanels 5 ==
  [[.reciprocal, .family, .others, .phylogeny, .originByMembership, .resolveSpecies]]
#guard extendedPanels 6 == []

namespace Control
open Peanut

/-- Out-of-domain replay on castor bean endosperm. The labels from Xu et al. are
    withheld from the learner. Use strict <10% and abstain on a weak direction.
    These are descriptive read counts, without a biological significance test. -/
def low (mother : Strain) (maternal paternal : Nat) : Option Strain :=
  if 10 * maternal < maternal + paternal then some mother
  else if 10 * paternal < maternal + paternal then some mother.other
  else none

def inferSite (site : Nat × Nat × Nat × Nat) : Option Rule := do
  let (a, b, b', a') := site
  let first ← low .a a b
  let second ← low .b b' a'
  match rules.survivors [(.a, first), (.b, second)] with
  | [rule] => some rule
  | _ => none

/-- Multiple sites do not multiply evidence. All must yield the same definite rule. -/
def infer (gene : Gene) : Option Rule := do
  let site ← gene.2.head?
  let rule ← inferSite site
  if gene.2.all (fun s => inferSite s == some rule) then some rule else none

def fixed : Option Rule → Bool
  | some (.fixed _) => true
  | _ => false

def abstentions := (paternal ++ accession).filter (fun g => (infer g).isNone) |>.map Prod.fst

example : low .a 0 0 = none ∧ low .a 1 9 = none ∧ low .a 0 10 = some .a := by decide +kernel
example : infer ("discordant", [(0, 100, 0, 100), (0, 100, 100, 0)]) = none := by decide +kernel
example : infer ("weak", [(0, 100, 0, 100), (50, 50, 50, 50)]) = none := by decide +kernel
example : infer ("empty", []) = none := by decide +kernel
example : infer ("opposite", [(100, 0, 100, 0)]) = some .paternal := by decide +kernel

#guard ((paternal ++ accession).map Prod.fst).Nodup
#guard paternal.length == 9 && accession.length == 10
#guard ((paternal ++ accession).map (fun g => g.2.length)).sum == 21
#guard (paternal.map infer).count (some .maternal) == 8
#guard (accession.map infer).countP fixed == 9
#guard (accession.map infer).count (some (.fixed .a)) == 3
#guard (accession.map infer).count (some (.fixed .b)) == 6
#guard abstentions == ["30074.m001409", "29629.m001355"]

end Control

private def testName : Test → String
  | .repeatForward => "repeat forward"
  | .reciprocal => "reciprocal"
  | .family => "family"
  | .others => "others"
  | .phylogeny => "phylogeny"
  | .originByMembership => "origin by database membership"
  | .resolveSpecies => "resolve species"

private def plans (ps : List (List Test)) : String :=
  String.intercalate " or " (ps.map fun ts =>
    if ts.isEmpty then "no new readout" else String.intercalate " + " (ts.map testName))

def report : IO Unit := do
  for s in [Peanut.question, Shark.question, HairCells.question, Hotspots.question, Lepidoptera.question] do
    IO.println s!"{s.id} {s.opinion} {s.claim}"
  IO.println s!"#232 forward {lowMaternal.1}/{lowMaternal.2}, {Peanut.afterForward.length} rules remain"
  IO.println s!"#232 reciprocal unresolved {Peanut.assess 0 0 == some .unresolved}, mechanism identifiable {imprintMechanism menu}"
  IO.println s!"#22 RNA majority {Shark.rnaMajority}, functional roster missing"
  IO.println s!"#273 reported panel meets threshold {HairCells.published == some .met}, outside-placental 25% test {HairCells.outsideQuarter}"
  IO.println s!"#152 possible maternal sites among {Hotspots.unlisted} unlisted: {Hotspots.retained.lo}–{Hotspots.retained.hi}"
  IO.println s!"#49 shared in {Lepidoptera.shared}/{Lepidoptera.species} species, {Lepidoptera.unknown} undetermined"
  for n in [1, 2, 3] do
    IO.println s!"Minimum readouts for {n} questions: {plans (panels n)}"
    IO.println s!"  Accepting the published #273 count: {plans (withPublished n)}"
  IO.println s!"Minimum for all five scoped questions: {plans (extendedPanels 5)}"
  IO.println s!"Xu S6: {(paternal.map Control.infer).count (some .maternal)}/{paternal.length} maternal-low"
  IO.println s!"Xu S8: {(accession.map Control.infer).countP Control.fixed}/{accession.length} fixed-strain"
  IO.println s!"Abstentions: {Control.abstentions}"

end BioLean.Tests.Conjectures

def main : IO Unit := BioLean.Tests.Conjectures.report
