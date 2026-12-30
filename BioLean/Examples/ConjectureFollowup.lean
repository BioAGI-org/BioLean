import BioLean.Examples.ClaudeConjectures

/-!
# Two questions where the denominator changes the answer

The catalogue totals remain separate from experimental evidence. For the parent-of-origin
question we need a cross-tabulation. For the moth and butterfly question we need additional
adjudication. See `docs/conjecture-evidence.md` for the populations and the data audit.
-/

namespace BioLean.Examples.ClaudeConjectures
open Proto.Conjectures ConjectureData

def majority (total : Nat) := total / 2 + 1

namespace Hotspots

def total := hotspots.1
def maternal := hotspots.2.1
def unlisted := hotspots.2.2

/-- The remaining assignments can only add to the 41 reported maternal sites.
    This conservative interval uses no assumption about unassigned sites. -/
def whole : Bounds := ⟨maternal, total, by decide⟩
def retained := whole.subsetCount total unlisted

def question : Statement :=
  let sites : Entity .variant :=
    ⟨"BLN:cc152_unlisted", "Icelandic de novo 3–4 bp hotspot duplications absent from gnomAD v4.1.1"⟩
  let origin : Entity .variant := ⟨"BLN:cc152_maternal", "duplication assigned to the maternal chromosome"⟩
  proposal 152 "iceland-unlisted" "A majority of the 38 unlisted hotspot duplications are maternal"
    (.quant .most (.rel Rel.isA (sites.inCtx { taxon := some Taxa.human }) origin))

/-- New calls refer to distinct sites in the 38-site subset. A tally inconsistent
    with the whole-panel lower bound must prompt a review of the inputs. -/
def assess (yes no : Nat) : Option Reading := do
  let observed ← remaining unlisted yes no
  let lo := max retained.lo observed.lo
  let hi := min retained.hi observed.hi
  if h : lo ≤ hi then some ((Bounds.mk lo hi h).atLeast (majority unlisted)) else none

end Hotspots

namespace Lepidoptera

def shared := sharing.1
def limited := sharing.2.1
def absent := sharing.2.2.1
def unknown := sharing.2.2.2
def species := shared + limited + absent + unknown

def question : Statement :=
  let insects : Entity .taxon := ⟨"NCBITaxon:7088", "Lepidoptera"⟩
  let comparison : Entity .process :=
    ⟨"BLN:cc49_recurrence", "junction recurrence across the 16 second-animal species comparisons"⟩
  let full : Entity .phenotype :=
    ⟨"BLN:cc49_shared", "species with junctions shared along the stretch, excluding partial calls"⟩
  proposal 49 "second-animal-strict" "A majority of the 16 species have full sharing in a second animal"
    (.atLeastMeasure (comparison.inCtx { taxon := some insects }) full (majority species) "species")

/-- Resolve only the undetermined species. The three partly shared calls answer
    a different question if even a localized recurrence is enough. -/
def assess (countPartial : Bool) (yes no : Nat) : Option Reading := do
  let extra ← remaining unknown yes no
  let base := shared + if countPartial then limited else 0
  return extra.atLeast (majority species - base)

end Lepidoptera

/-- A targeted readout returns the count for the question's entire live interval.
    Other tests reveal nothing about this count in the pilot model. -/
def resolvesCount (readout : Test) (live : Bounds) (threshold : Nat) (ts : List Test) : Bool :=
  let d : Design Nat Test Nat := {
    models := List.range' live.lo (live.hi - live.lo + 1)
    predict := fun count t => if t == readout then count else 0 }
  d.separates d.models (fun n => decide (threshold ≤ n)) ts

def extendedQuestions := questions ++ [
  resolvesCount .originByMembership Hotspots.retained (majority Hotspots.unlisted),
  resolvesCount .resolveSpecies ⟨Lepidoptera.shared, Lepidoptera.shared + Lepidoptera.unknown, by omega⟩
    (majority Lepidoptera.species)]

/-- Require a fresh audit for the original three questions, as in `panels`. -/
def extendedPanels (n : Nat) :=
  cheapest (menu ++ [.originByMembership, .resolveSpecies]) (fun _ => 1) extendedQuestions n

end BioLean.Examples.ClaudeConjectures
