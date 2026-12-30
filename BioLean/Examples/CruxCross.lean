import BioLean.Proto.Conjectures

/-!
# Crux — two channels observed in different groups

The reported diagonal is taken provisionally. The two unreported cells are
questions about comparable retrospective panels. Group identity, the definition
of a hit and the majority summaries require external review.
-/
namespace BioLean.Examples.Crux.Cross
open Proto.Conjectures

structure Case where
  number : Nat
  scope : String
  event : String
  low : String
  high : String
  strata : String

def Case.question (r : Case) : Statement :=
  let key := s!"BLN:crux_{r.number}_{r.scope}"
  let panels : Entity .process := ⟨key ++ "_panels", s!"two source groups ({r.strata})"⟩
  let count : Entity .phenotype := ⟨key ++ "_count",
    s!"groups with a majority for {r.event} in {r.high} but no majority in {r.low}"⟩
  proposal r.number r.scope s!"Both source groups have a majority for {r.event} in {r.high} only"
    (.atLeastMeasure panels count 2 "groups")

theorem Case.open_question (r : Case) :
    r.question.opinion = Opinion.vacuous := proposal_vacuous ..

inductive Cell
  | lowLow | highLow | lowHigh | highHigh
  deriving BEq, DecidableEq, Repr

open Cell

/-- Order is channel then source group. -/
structure Rule where
  ll : Bool
  hl : Bool
  lh : Bool
  hh : Bool
  deriving DecidableEq, Repr

def oneFactor (r : Rule) : Bool :=
  (r.ll == r.lh && r.hl == r.hh) || (r.ll == r.hl && r.lh == r.hh)

def outcome (r : Rule) : Cell → Bool
  | lowLow => r.ll
  | highLow => r.hl
  | lowHigh => r.lh
  | highHigh => r.hh

def tables : List Rule := do
  let a ← [false, true]
  let b ← [false, true]
  let c ← [false, true]
  let d ← [false, true]
  return ⟨a, b, c, d⟩

def design (interactions : Bool) : Design Rule Cell Bool :=
  ⟨if interactions then tables else tables.filter oneFactor, outcome⟩

def goal (r : Rule) : Bool := !r.ll && r.hl && !r.lh && r.hh
def initial := [(lowLow, false), (highHigh, true)]
def live (b : Bool) (extra : List (Cell × Bool)) :=
  (design b).survivors (initial ++ extra)

def plans (b : Bool) (extra : List (Cell × Bool)) :=
  cheapest [highLow, lowHigh] (fun _ => 1)
    [(design b).separates (live b extra) goal] 1

-- No other deterministic Boolean functions are omitted from the larger class.
theorem complete (r : Rule) : r ∈ tables := by
  rcases r with ⟨a, b, c, d⟩
  cases a <;> cases b <;> cases c <;> cases d <;> decide +kernel

example : (design false).models.length = 6 ∧ (design true).models.length = 16 := by decide +kernel
example : (live false []).length = 2 ∧ (live true []).length = 4 := by decide +kernel
example : plans false [] = [[highLow], [lowHigh]] := by decide +kernel
example : plans true [] = [[highLow, lowHigh]] := by decide +kernel
example : (design true).separates (live true []) goal [lowLow, highHigh] = false := by
  decide +kernel
-- A counterexample can end the search. A compatible result need not do so.
example : plans true [(highLow, false)] = [[]] := by decide +kernel
example : plans true [(highLow, true)] = [[lowHigh]] := by decide +kernel
example : (live true [(highLow, true), (lowHigh, false)]).map goal = [true] := by decide +kernel
example : (live true [(highLow, false), (lowHigh, true)]).map goal = [false] := by decide +kernel
-- Two equal crossed results rule out the restricted model class.
example : plans false [(highLow, true), (lowHigh, true)] = [] := by decide +kernel

end BioLean.Examples.Crux.Cross
