import BioLean.Proto.Conjectures

/-!
# Project Crux — how many observations could settle a count claim?

A premise is a reference to the first line of the source's questions block.
A word in it can suggest a logical form. Neither its domain nor its predicate
can be inferred from that word. No truth value is attached to a reference.
-/
namespace BioLean.Proto.Crux
open Conjectures

inductive Form
  | someWitness | majority | four | needsCutoff | unparsed
  deriving DecidableEq, Repr

structure Source where
  number : Nat
  version : Nat
  followups : Nat
  form : Form

/-- The caller supplies a fixed, nonempty panel and a binary predicate.
    Count uncertainty and disagreement over a word's meaning are independent. -/
structure Panel where
  size : Nat
  yes : Nat
  no : Nat
  cutoff : Bounds
  nonempty : 0 < size := by decide
  fits : yes + no ≤ size := by decide
  positive : 0 < cutoff.lo := by decide

namespace Panel

def free (p : Panel) := p.size - (p.yes + p.no)
def remaining (p : Panel) : Bounds :=
  ⟨p.yes, p.size - p.no, by have := p.fits; omega⟩
def assess (p : Panel) := p.remaining.compare p.cutoff 0

theorem yes_iff (p : Panel) :
    p.assess = .met ↔ ∀ i k, p.remaining.allows i → p.cutoff.allows k → k ≤ i := by
  simp [assess, Bounds.met_iff]

theorem no_iff (p : Panel) :
    p.assess = .missed ↔ ∀ i k, p.remaining.allows i → p.cutoff.allows k → i < k := by
  simp [assess, Bounds.missed_iff]

/-- Minimum *additional* positives or negatives conditional on the outcomes.
    A minimum above 'free' is unreachable, not a recommendation to enlarge the panel. -/
def needYes (p : Panel) := p.cutoff.hi - p.yes
def needNo (p : Panel) := (p.size - p.no) + 1 - p.cutoff.lo

theorem needYes_iff (p : Panel) (n : Nat) (fits : n ≤ p.free) :
    ({p with
        yes := p.yes + n
        fits := by
          unfold free at fits; have := p.fits; omega} : Panel).assess = .met ↔
      p.needYes ≤ n := by
  have := p.cutoff.valid
  have := p.fits
  unfold free at fits
  rw [yes_iff]
  simp only [remaining, Bounds.allows, needYes]
  constructor
  · intro h
    have := h (p.yes + n) p.cutoff.hi (by omega) (by omega)
    omega
  · intros
    omega

theorem needNo_iff (p : Panel) (n : Nat) (fits : n ≤ p.free) :
    ({p with
        no := p.no + n
        fits := by
          unfold free at fits; have := p.fits; omega} : Panel).assess = .missed ↔
      p.needNo ≤ n := by
  have := p.cutoff.valid
  have := p.positive
  have := p.fits
  unfold free at fits
  rw [no_iff]
  simp only [remaining, Bounds.allows, needNo]
  constructor
  · intro h
    have := h (p.size - (p.no + n)) p.cutoff.lo (by omega) (by omega)
    omega
  · intros
    omega

/-- A fully resolved count can still admit two answers across the permitted
    cutoffs. Collecting more labels on this panel cannot resolve that ambiguity. -/
theorem meaning_only (p : Panel) (done : p.free = 0) :
    p.assess = .unresolved ↔ p.cutoff.lo ≤ p.yes ∧ p.yes < p.cutoff.hi := by
  have := p.fits
  unfold free at done
  rw [assess, Bounds.unresolved_iff]
  simp only [remaining]
  omega

end Panel

/-- If a larger population remains possible, any finite list of misses is
    compatible with both answers to an existence claim. -/
theorem open_population (misses : Nat) :
    (Panel.mk (misses + 1) 0 misses (Bounds.exactCount 1)
      (by omega) (by omega) (by decide)).assess = .unresolved := by
  rw [Panel.assess, Bounds.unresolved_iff]
  simp [Panel.remaining, Bounds.exactCount]

/-- Leaving the headline unconstrained permits two worlds with identical
    readouts and opposite answers. Even every test in the menu cannot help.
    A bridge to the headline requires a separately justified restriction. -/
theorem unlinked {W T Y : Type} [DecidableEq Y] (predict : W → T → Y)
    (w : W) (tests : List T) :
    let worlds := [(w, true), (w, false)]
    let d : Design (W × Bool) T Y := ⟨worlds, fun x => predict x.1⟩
    d.separates worlds Prod.snd tests = false := by
  intro worlds d
  apply Bool.eq_false_iff.mpr
  intro h
  have conflict := d.separates_sound h (a := (w, true)) (b := (w, false))
    (by simp [worlds]) (by simp [worlds]) (fun _ _ => rfl)
  contradiction

end BioLean.Proto.Crux
