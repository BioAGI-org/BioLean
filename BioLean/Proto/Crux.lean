import BioLean.Proto.Conjectures

/-!
# Crux — planning a check of two published fractions

A and B are fixed lists of binary calls. The question is whether the fraction of hits
in A is strictly higher. Nothing here assumes exchangeability or a probability model.
We distinguish two costs. A fixed inspection that guarantees a decision for *any*
assignment needs every label. If the published calls hold up, a smaller selection can
certify the answer even if all the unchecked calls are disputed.
-/

namespace BioLean.Proto.Crux
open Conjectures

/-- Scale before comparing to keep all decisions exact, even at a tie. -/
def scale (a : Bounds) (k : Nat) : Bounds :=
  ⟨a.lo * k, a.hi * k, Nat.mul_le_mul_right _ a.valid⟩

def compareRates (a b : Bounds) (n m : Nat) : Reading :=
  (scale a m).compare (scale b n) 1

theorem met_iff (a b : Bounds) (n m : Nat) :
    compareRates a b n m = .met ↔
      ∀ i j, a.allows i → b.allows j → j * n < i * m := by
  rw [compareRates, Bounds.met_iff]
  constructor
  · intro h i j hi hj
    exact h (i*m) (j*n) ⟨Nat.mul_le_mul_right _ hi.1, Nat.mul_le_mul_right _ hi.2⟩
      ⟨Nat.mul_le_mul_right _ hj.1, Nat.mul_le_mul_right _ hj.2⟩
  · intro h i j hi hj
    have e := h a.lo b.hi ⟨le_rfl, a.valid⟩ ⟨b.valid, le_rfl⟩
    exact Nat.lt_of_le_of_lt hj.2 (Nat.lt_of_lt_of_le e hi.1)

theorem missed_iff (a b : Bounds) (n m : Nat) :
    compareRates a b n m = .missed ↔
      ∀ i j, a.allows i → b.allows j → i * m ≤ j * n := by
  rw [compareRates, Bounds.missed_iff]
  constructor
  · intro h i j hi hj
    exact Nat.le_of_lt_succ (h (i*m) (j*n)
      ⟨Nat.mul_le_mul_right _ hi.1, Nat.mul_le_mul_right _ hi.2⟩
      ⟨Nat.mul_le_mul_right _ hj.1, Nat.mul_le_mul_right _ hj.2⟩)
  · intro h i j hi hj
    have e := h a.hi b.lo ⟨a.valid, le_rfl⟩ ⟨le_rfl, b.valid⟩
    exact Nat.lt_succ_of_le (hi.2.trans (e.trans hj.1))

/-- After seeing h hits in s checked positions, the rest of the n positions are free. -/
def possible (n s h : Nat) : Bounds := ⟨h, h + (n - s), by omega⟩

/-- A non-adaptive plan must separate both possible answers, even for extreme
    outcomes. All-negative checks hide a missing A hit. All-positive checks
    hide a missing B miss. -/
theorem fixed_iff (n m s t : Nat) (hn : 0 < n) (hm : 0 < m) (hs : s ≤ n) (ht : t ≤ m) :
    (∀ i ≤ s, ∀ j ≤ t,
       compareRates (possible n s i) (possible m t j) n m ≠ .unresolved) ↔
    s = n ∧ t = m := by
  simp only [compareRates, ne_eq, Bounds.unresolved_iff, scale, possible]
  constructor
  · intro h
    have h₀ := h 0 (Nat.zero_le _) 0 (Nat.zero_le _)
    have h₁ := h s le_rfl t le_rfl
    simp only [zero_add, zero_mul] at h₀
    rw [Nat.add_sub_of_le hs, Nat.add_sub_of_le ht, Nat.mul_comm n m] at h₁
    constructor
    · by_contra! hne
      have := Nat.mul_pos (show 0 < n - s by omega) hm
      omega
    · by_contra! hne
      have hsm := Nat.mul_le_mul_right m hs
      rw [Nat.mul_comm n m] at hsm
      have := Nat.mul_lt_mul_of_pos_right (show t < m by omega) hn
      omega
  · rintro ⟨rfl, rfl⟩ i _ j _
    simp only [Nat.sub_self, Nat.add_zero]
    omega

/-- If one kind of check has greater weight, spend up to its capacity first.
    This upper bound on what a budget can achieve even permits unlimited units
    of the lighter kind. -/
def capacity (limit heavy light budget : Nat) :=
  min limit budget * heavy + (budget - min limit budget) * light

theorem le_capacity (limit heavy light budget x y : Nat) (w : light ≤ heavy)
    (hx : x ≤ limit) (cost : x + y ≤ budget) :
    x * heavy + y * light ≤ capacity limit heavy light budget := by
  let k := min limit budget
  have xk : x ≤ k := by unfold k; omega
  have kb : k ≤ budget := min_le_right ..
  have w' := Nat.mul_le_mul_left (k - x) w
  have e : x * heavy + (k - x) * heavy = k * heavy := by
    rw [← Nat.add_mul, Nat.add_sub_of_le xk]
  have h := Nat.mul_le_mul_right light (show y ≤ (k-x) + (budget-k) by omega)
  rw [Nat.add_mul] at h
  change _ ≤ k * heavy + (budget-k) * light
  omega

/-- Published counts a of n, b of m. These are a planning assumption only. -/
structure Pair where
  a : Nat
  n : Nat
  b : Nat
  m : Nat
  deriving Repr

namespace Pair

def higher (p : Pair) := decide (p.b * p.n < p.a * p.m)
def capA (p : Pair) := if p.higher then p.a else p.n - p.a
def capB (p : Pair) := if p.higher then p.m - p.b else p.b
def need (p : Pair) := p.n * p.m + if p.higher then 1 else 0

/-- x and y count favourable confirmations. For a strict win these are A hits
    and B misses. For a tie or loss they are A misses and B hits. -/
def decisive (p : Pair) (x y : Nat) : Prop :=
  if p.higher then
    ∀ i j : Nat, x ≤ i → i ≤ p.n → j ≤ p.m - y → j * p.n < i * p.m
  else
    ∀ i j : Nat, i ≤ p.n - x → y ≤ j → j ≤ p.m → i * p.m ≤ j * p.n

theorem decisive_iff (p : Pair) (x y : Nat) (hx : x ≤ p.n) (hy : y ≤ p.m) :
    p.decisive x y ↔ p.need ≤ x * p.m + y * p.n := by
  have ex : (p.n - x) * p.m + x * p.m = p.n * p.m := by
    rw [← Nat.add_mul, Nat.sub_add_cancel hx]
  have ey : (p.m - y) * p.n + y * p.n = p.n * p.m := by
    rw [← Nat.add_mul, Nat.sub_add_cancel hy, Nat.mul_comm]
  unfold decisive need
  split
  · constructor
    · intro h
      have := h x (p.m - y) le_rfl hx le_rfl
      omega
    · intro h i j hi _ hj
      have := Nat.mul_le_mul_right p.m hi
      have := Nat.mul_le_mul_right p.n hj
      omega
  · constructor
    · intro h
      have := h (p.n - x) y le_rfl le_rfl hy
      omega
    · intro h i j hi hj _
      have := Nat.mul_le_mul_right p.m hi
      have := Nat.mul_le_mul_right p.n hj
      omega

def upper (p : Pair) (k : Nat) :=
  if p.n ≤ p.m then capacity p.capA p.m p.n k else capacity p.capB p.n p.m k

/-- A short certificate from an untrusted planner. Check the proposed allocation
    against the published supply and rule out all strictly cheaper allocations. -/
def check (p : Pair) (x y : Nat) : Bool :=
  decide (0 < p.n ∧ 0 < p.m ∧ p.a ≤ p.n ∧ p.b ≤ p.m ∧ x ≤ p.capA ∧ y ≤ p.capB ∧
    p.need ≤ x * p.m + y * p.n ∧ p.upper (x+y-1) < p.need)

theorem optimal (p : Pair) (x y : Nat) (ok : p.check x y = true) :
    p.decisive x y ∧
    ∀ u v, u ≤ p.capA → v ≤ p.capB → p.decisive u v → x + y ≤ u + v := by
  simp only [check, decide_eq_true_eq] at ok
  obtain ⟨_, _, ha, hb, hx, hy, enough, smaller⟩ := ok
  have ac : p.capA ≤ p.n := by unfold capA; split <;> omega
  have bc : p.capB ≤ p.m := by unfold capB; split <;> omega
  refine ⟨(p.decisive_iff x y (hx.trans ac) (hy.trans bc)).mpr enough, ?_⟩
  intro u v hu hv dec
  have need := (p.decisive_iff u v (hu.trans ac) (hv.trans bc)).mp dec
  by_contra! h
  apply Nat.not_le.mpr smaller
  apply need.trans
  unfold upper
  split
  · apply le_capacity _ _ _ _ _ _ ‹_› hu
    omega
  · rw [Nat.add_comm]
    apply le_capacity _ _ _ _ _ _ (by omega) hv
    omega

/-- Even if an alternative audit inspects all four kinds of label, it cannot
    reach *either* definite answer more cheaply when every checked label
    matches the report. The printed counts themselves remain a completion. -/
theorem lower_bound (p : Pair) (x y : Nat) (ok : p.check x y = true)
    (ah am bh bm : Nat) (ha : ah ≤ p.a) (ma : am ≤ p.n - p.a)
    (hb : bh ≤ p.b) (mb : bm ≤ p.m - p.b)
    (settled : compareRates (possible p.n (ah+am) ah) (possible p.m (bh+bm) bh)
      p.n p.m ≠ .unresolved) :
    x + y ≤ ah + am + bh + bm := by
  have bound := (p.optimal _ _ ok).2
  simp only [check, decide_eq_true_eq] at ok
  have aa : (possible p.n (ah+am) ah).allows p.a := by
    simp only [possible, Bounds.allows]; omega
  have bb : (possible p.m (bh+bm) bh).allows p.b := by
    simp only [possible, Bounds.allows]; omega
  cases result : compareRates (possible p.n (ah+am) ah) (possible p.m (bh+bm) bh)
      p.n p.m with
  | unresolved => contradiction
  | met =>
    have h := (met_iff ..).mp result
    have win : p.higher = true := decide_eq_true (h _ _ aa bb)
    have edge := h ah (p.m - bm) (by simp [Bounds.allows, possible])
      (by simp only [Bounds.allows, possible]; omega)
    have dec : p.decisive ah bm := by
      simp only [decisive, win, ↓reduceIte]
      intro i j hi _ hj
      exact lt_of_le_of_lt (Nat.mul_le_mul_right _ hj)
        (lt_of_lt_of_le edge (Nat.mul_le_mul_right _ hi))
    have := bound ah bm (by simpa [capA, win]) (by simpa [capB, win]) dec
    omega
  | missed =>
    have h := (missed_iff ..).mp result
    have lose : p.higher ≠ true := by
      simpa [higher] using h _ _ aa bb
    have edge := h (p.n - am) bh (by simp only [Bounds.allows, possible]; omega)
      (by simp [Bounds.allows, possible])
    have dec : p.decisive am bh := by
      simp only [decisive, lose]
      intro i j hi hj _
      exact (Nat.mul_le_mul_right _ hi).trans (edge.trans (Nat.mul_le_mul_right _ hj))
    have := bound am bh (by simpa [capA, lose]) (by simpa [capB, lose]) dec
    omega

end Pair

/-- A budget across distinct questions. With additive, nonnegative costs and no
    shared checks, the cheapest k rows cost no more than *any* k-row selection.
    This avoids enumerating the power set of the entire catalogue. -/
theorem cheapest_prefix {xs ys : List Nat} (sub : ys.Sublist xs)
    (sorted : xs.Pairwise (· ≤ ·)) :
    (xs.take ys.length).sum ≤ ys.sum := by
  induction sub with
  | slnil => simp
  | @cons ys xs a sub ih =>
    obtain ⟨first, rest⟩ := List.pairwise_cons.mp sorted
    apply le_trans _ (ih rest)
    have size := sub.length_le
    cases h : ys.length with
    | zero => simp
    | succ k =>
      have hk : k < xs.length := by omega
      have ha := first xs[k] (List.getElem_mem hk)
      rw [List.take_succ_cons, List.take_succ_eq_append_getElem hk]
      simp only [List.sum_cons, List.sum_append]
      omega
  | cons_cons a _ ih =>
    have h := ih (List.pairwise_cons.mp sorted).2
    simp only [List.length_cons, List.take_succ_cons, List.sum_cons]
    exact Nat.add_le_add_left h a

/-- A review approves the meaning of the two rates, never their truth.
    Both sides name entire panels, not individual organisms. -/
structure Audit where
  number : Nat
  scope : String
  event : String
  first : String
  second : String
  printed : Pair
  x : Nat
  y : Nat

def Audit.question (r : Audit) : Statement :=
  let key := s!"BLN:crux_{r.number}_{r.scope}"
  let a : Entity .process := ⟨key ++ "_a", r.first⟩
  let b : Entity .process := ⟨key ++ "_b", r.second⟩
  let rate : Entity .phenotype := ⟨key ++ "_rate", "fraction with " ++ r.event⟩
  proposal r.number r.scope s!"Higher fraction with {r.event} in {r.first} than in {r.second}"
    (.less b a rate)

theorem Audit.open_question (r : Audit) :
    r.question.opinion = Opinion.vacuous := proposal_vacuous ..

def Audit.checked (r : Audit) := r.printed.check r.x r.y

theorem Audit.optimal_of_checked (r : Audit) {rows : List Audit}
    (all : rows.all Audit.checked = true) (mem : r ∈ rows) :
    r.printed.decisive r.x r.y ∧
    ∀ u v, u ≤ r.printed.capA → v ≤ r.printed.capB → r.printed.decisive u v →
      r.x + r.y ≤ u + v :=
  r.printed.optimal _ _ (List.all_eq_true.mp all r mem)

end BioLean.Proto.Crux
