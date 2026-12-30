import BioLean.Derivation

/-!
# Open statements and separating experiments

A catalogue entry contributes no belief. Its testable consequence has an explicit scope.
Two distinct questions are computable here.

* Which outcomes would settle a count comparison for every completion of the missing data?
* Which tests would separate the surviving models on a question we care about?

These are conditional results about an observation model. Neither calculation adds a
`Derivation` rule, assigns reliability to an experiment or asserts that the models are exhaustive.
-/

namespace BioLean.Proto.Conjectures

/-- The id includes the scope. A new operational definition gets a new id. -/
def proposal (number : Nat) (scope text : String) (claim : Claim) : Statement where
  id := s!"claude:{number}:{scope}"
  text := text
  claim := claim
  evidence := [{ pmid := 0, year := 2026, kind := .hypothesis,
                 note := s!"https://conjectures.claude.com/genome-gazing/{number}" }]

theorem proposal_vacuous (number : Nat) (scope text : String) (c : Claim) :
    (proposal number scope text c).opinion = Opinion.vacuous := by
  simp [proposal, Statement.opinion, Statement.distinctEvidence, Opinion.vacuous_fuse]
  have zero : EvidenceModel.reliability .hypothesis = 0 := rfl
  ext <;> simp [Evidence.opinion, Opinion.ofReliability, Opinion.vacuous, zero]

/-- Inclusive bounds on an integer count. Unknown units may still count either way. -/
structure Bounds where
  lo : Nat
  hi : Nat
  valid : lo ≤ hi := by decide
  deriving DecidableEq, Repr

inductive Reading
  | met | missed | unresolved
  deriving DecidableEq, Repr

namespace Bounds

def exactCount (n : Nat) : Bounds := ⟨n, n, le_rfl⟩

def allows (b : Bounds) (n : Nat) : Prop := b.lo ≤ n ∧ n ≤ b.hi

/-- Compare a count to a second count plus a margin. Strict majority is margin 1.
    For "at least k", compare to the fixed count 0 with margin k. -/
def compare (a b : Bounds) (margin : Nat) : Reading :=
  if b.hi + margin ≤ a.lo then .met
  else if a.hi < b.lo + margin then .missed
  else .unresolved

def atLeast (a : Bounds) (k : Nat) : Reading := a.compare (exactCount 0) k

/-- Project a whole-panel count onto a fixed subset when the overlap with the hits
    is unknown. At most `total - size` hits can have been left out. -/
def subsetCount (b : Bounds) (total size : Nat) (fits : b.hi ≤ total := by decide)
    (small : size ≤ total := by decide) : Bounds :=
  ⟨b.lo - (total - size), min b.hi size, by have := b.valid; omega⟩

/-- Every allowed count in the subset has a witness in the excluded complement,
    and conversely. This needs no random sampling or independence assumption. -/
theorem allows_subsetCount_iff (b : Bounds) (total size : Nat)
    (fits : b.hi ≤ total) (small : size ≤ total) (n : Nat) :
    (b.subsetCount total size fits small).allows n ↔
      n ≤ size ∧ ∃ excluded ≤ total - size, b.allows (n + excluded) := by
  simp only [allows, subsetCount]
  have := b.valid
  constructor
  · intro h
    exact ⟨by omega, b.lo - n, by omega, by omega⟩
  · rintro ⟨h, k, hk, hk'⟩
    omega

/-- Exact for the rectangular uncertainty set. If completions are correlated, the
    forward implications remain sound but the rectangle can be conservative. -/
theorem met_iff (a b : Bounds) (k : Nat) :
    a.compare b k = .met ↔ ∀ x y, a.allows x → b.allows y → y + k ≤ x := by
  constructor
  · intro h x y hx hy
    unfold compare at h
    unfold allows at hx hy
    split_ifs at h
    omega
  · intro h
    have := h a.lo b.hi ⟨le_rfl, a.valid⟩ ⟨b.valid, le_rfl⟩
    simp [compare, this]

theorem missed_iff (a b : Bounds) (k : Nat) :
    a.compare b k = .missed ↔ ∀ x y, a.allows x → b.allows y → x < y + k := by
  constructor
  · intro h x y hx hy
    unfold compare at h
    unfold allows at hx hy
    split_ifs at h
    omega
  · intro h
    have := h a.hi b.lo ⟨a.valid, le_rfl⟩ ⟨le_rfl, b.valid⟩
    have ha := a.valid
    have hb := b.valid
    simp [compare, this, show ¬ b.hi + k ≤ a.lo by omega]

/-- The endpoints themselves witness opposite answers. -/
theorem unresolved_iff (a b : Bounds) (k : Nat) :
    a.compare b k = .unresolved ↔ a.lo < b.hi + k ∧ b.lo + k ≤ a.hi := by
  unfold compare
  split_ifs <;> simp <;> omega

end Bounds

/-- One model predicts one qualified outcome per test. Omit unobserved or failed
    measurements from the facts. A measured alternative belongs in the outcome type. -/
structure Design (Model Test Outcome : Type) where
  models : List Model
  predict : Model → Test → Outcome

namespace Design

variable {M T Y : Type} [DecidableEq Y]

/-- Finite abduction. No surviving model means a conflict, never a vacuous victory. -/
def survivors (d : Design M T Y) (facts : List (T × Y)) : List M :=
  d.models.filter fun m => facts.all fun (t, y) => decide (d.predict m t = y)

theorem mem_survivors (d : Design M T Y) (facts : List (T × Y)) (m : M) :
    m ∈ d.survivors facts ↔ m ∈ d.models ∧ ∀ t y, (t, y) ∈ facts → d.predict m t = y := by
  simp [survivors, List.all_eq_true, Prod.forall]

/-- Every pair disagreeing about the target needs a separating observation.
    Models agreeing about the target need not be distinguished. -/
def separates (d : Design M T Y) (live : List M) (goal : M → Bool) (tests : List T) : Bool :=
  !live.isEmpty && live.all fun a => live.all fun b =>
    goal a == goal b || tests.any fun t => decide (d.predict a t ≠ d.predict b t)

/-- A returned panel identifies the target in every nonempty outcome branch:
    two survivors of the same readouts must agree about it. -/
theorem separates_sound (d : Design M T Y) {live : List M} {goal : M → Bool} {tests : List T}
    (ok : d.separates live goal tests = true) {a b : M}
    (ha : a ∈ live) (hb : b ∈ live) (same : ∀ t ∈ tests, d.predict a t = d.predict b t) :
    goal a = goal b := by
  simp only [separates, Bool.and_eq_true, List.all_eq_true, Bool.or_eq_true, beq_iff_eq,
    List.any_eq_true, decide_eq_true_eq] at ok
  rcases ok.2 a ha b hb with h | ⟨t, ht, hne⟩
  · exact h
  · exact (hne (same t ht)).elim

/-- Apply the same design to a fixed panel of units in the same order. If every
    corresponding pair has identical readouts, the total number of hits agrees.
    The units need not follow the same rule or be statistically independent. -/
theorem separates_count (d : Design M T Y) {live : List M} {goal : M → Bool} {tests : List T}
    (ok : d.separates live goal tests = true) {xs ys : List M}
    (same : List.Forall₂ (fun a b => a ∈ live ∧ b ∈ live ∧
      ∀ t ∈ tests, d.predict a t = d.predict b t) xs ys) :
    xs.countP goal = ys.countP goal := by
  induction same with
  | nil => rfl
  | cons h _ ih =>
    simp only [List.countP_cons, ih, d.separates_sound ok h.1 h.2.1 h.2.2]

end Design

/-- Exact search for small menus. Each question supplies a certificate checker for a
    panel. Keep every tie at minimum total cost. An empty result means infeasible. -/
def cheapest {T : Type} (menu : List T) (cost : T → Nat)
    (questions : List (List T → Bool)) (n : Nat) : List (List T) :=
  let feasible := menu.sublists.filter fun ts =>
    decide (n ≤ questions.countP fun q => q ts)
  let price := fun ts : List T => (ts.map cost).sum
  feasible.filter fun ts => feasible.all fun us => decide (price ts ≤ price us)

/-- Every returned plan covers at least n questions and no cheaper sublist does. -/
theorem mem_cheapest {T : Type} (menu : List T) (cost : T → Nat)
    (questions : List (List T → Bool)) (n : Nat) (ts : List T) :
    ts ∈ cheapest menu cost questions n ↔
      (ts.Sublist menu ∧ n ≤ questions.countP (fun q => q ts)) ∧
      ∀ us : List T, us.Sublist menu → n ≤ questions.countP (fun q => q us) →
        (ts.map cost).sum ≤ (us.map cost).sum := by
  simp only [cheapest, List.mem_filter, List.mem_sublists, List.all_eq_true, decide_eq_true_eq,
    and_imp]

end BioLean.Proto.Conjectures
