import BioLean.Proto.Crux

/-!
# Project Crux — checking arithmetic printed beside a pair

Given a particular table, choice of tail and printed precision, compare a
conditional hypergeometric sum with the printed p-value. Sampling assumptions,
choice of analysis, provenance and significance are outside this calculation.
-/
namespace BioLean.Proto.Crux.Recount

inductive Tail
  | greater | less | twoSided
  deriving DecidableEq, Repr

/-- Coefficient divided by scale, e.g. 3/1000 for 0.003. -/
structure Report where
  audit : Audit
  tail : Tail
  coefficient : Nat
  scale : Nat

/-- An efficient way to reduce the binomial coefficient in the kernel. -/
def combinations (n k : Nat) := n.descFactorial k / k.factorial

theorem combinations_eq (n k : Nat) : combinations n k = n.choose k :=
  (Nat.choose_eq_descFactorial_div_factorial n k).symm

/-- Number of assignments with the prescribed total hits and k hits in A.
    The range below only asks for k ≤ total. Impossible tables have weight zero. -/
def weight (p : Pair) (k : Nat) :=
  combinations p.n k * combinations p.m (p.a + p.b - k)

def includeTable (p : Pair) (tail : Tail) (k : Nat) : Bool :=
  match tail with
  | .greater => decide (k ≥ p.a)
  | .less => decide (k ≤ p.a)
  | .twoSided => decide (weight p k ≤ weight p p.a)

def numerator (p : Pair) (tail : Tail) :=
  (((List.range (p.a + p.b + 1)).filter (includeTable p tail)).map (weight p)).sum

/-- Strictly inside the rounding interval. The endpoint convention is irrelevant. -/
def Report.matchesPrint (r : Report) : Bool :=
  let p := r.audit.printed
  let d := combinations (p.n + p.m) (p.a + p.b)
  let x := 2 * r.scale * numerator p r.tail
  let y := 2 * r.coefficient * d
  decide (0 < d ∧ 0 < r.scale ∧ r.coefficient ≤ r.scale ∧ x < y + d ∧ y < x + d)

end BioLean.Proto.Crux.Recount
