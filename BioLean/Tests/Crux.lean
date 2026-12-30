import BioLean.Examples.CruxData

/-!
# Crux certificates

Run with the ordinary conjecture tests. The generated rows have no authority to
assert a finding. The kernel checks their numerical witnesses against the proof
in Proto.Crux, including the cases where A does not have the higher rate.
-/

namespace BioLean.Tests.Crux
open Proto.Crux Examples.Crux

#guard sources.length == 270
#guard (sources.map Source.number).Nodup
#guard (sources.map Source.followups).sum == 534
#guard sources.countP (fun r => decide (r.form ≠ .unparsed)) == 94
#guard sources.countP (fun r => decide (r.form = .someWitness)) == 67
#guard sources.countP (fun r => decide (r.form = .needsCutoff)) == 17
#guard audits.length == 104
#guard crossings.map Cross.Case.number == [55, 70, 94, 97]
#guard (audits.map Audit.number).Nodup
#guard ((audits.map (·.question.id)) ++ (crossings.map (·.question.id))).Nodup
#guard ((audits.map Audit.number) ++ (crossings.map Cross.Case.number)).eraseDups.length == 107
#guard ((audits.map Audit.number) ++ (crossings.map Cross.Case.number)).all
  (sources.map Source.number).contains

-- Manual calibration of the lexical templates. The numbers are supplied separately.
example : (Panel.mk 78 41 0 ⟨40, 40, by decide⟩ (by decide) (by decide) (by decide)).assess = .met := by decide +kernel
example : (Panel.mk 38 0 0 ⟨20, 20, by decide⟩ (by decide) (by decide) (by decide)).needNo = 19 := by decide +kernel
example : (Panel.mk 98 0 34 ⟨24, 24, by decide⟩ (by decide) (by decide) (by decide)).needNo = 41 := by decide +kernel
-- Hypothetical complete data with disagreement about what "dozens" means.
example : (Panel.mk 98 30 68 ⟨24, 36, by decide⟩ (by decide) (by decide) (by decide)).assess = .unresolved := by decide +kernel
example : (Panel.mk 98 30 68 ⟨24, 24, by decide⟩ (by decide) (by decide) (by decide)).assess = .met := by decide +kernel
example : (Panel.mk 98 30 68 ⟨36, 36, by decide⟩ (by decide) (by decide) (by decide)).assess = .missed := by decide +kernel

set_option maxHeartbeats 1000000 in
theorem all_checked : audits.all Audit.checked = true := by decide +kernel

#guard reports.map (·.audit.number) == [28, 52, 68, 68, 128, 131, 136, 218, 239, 242, 243, 258, 262, 282]

set_option maxHeartbeats 2000000 in
theorem printed_precision : reports.all Recount.Report.matchesPrint = true := by decide +kernel

theorem all_optimal (r : Audit) (mem : r ∈ audits) :
    r.printed.decisive r.x r.y ∧
    ∀ u v, u ≤ r.printed.capA → v ≤ r.printed.capB → r.printed.decisive u v →
      r.x + r.y ≤ u + v :=
  r.optimal_of_checked all_checked mem

theorem all_lower_bounds (r : Audit) (mem : r ∈ audits) (ah am bh bm : Nat)
    (ha : ah ≤ r.printed.a) (ma : am ≤ r.printed.n - r.printed.a)
    (hb : bh ≤ r.printed.b) (mb : bm ≤ r.printed.m - r.printed.b)
    (settled : compareRates (possible r.printed.n (ah+am) ah)
      (possible r.printed.m (bh+bm) bh) r.printed.n r.printed.m ≠ .unresolved) :
    r.x + r.y ≤ ah + am + bh + bm :=
  r.printed.lower_bound _ _ (List.all_eq_true.mp all_checked r mem) ah am bh bm ha ma hb mb settled

-- Entry 52 (10/16 and 0/21). Eight confirmed misses suffice on side B
-- if all ten A hits hold. Seven do not. These are hypothetical audits.
example : compareRates (possible 16 10 10) (possible 21 8 0) 16 21 = .met := by decide +kernel
example : compareRates (possible 16 10 10) (possible 21 7 0) 16 21 = .unresolved := by decide +kernel
example : compareRates (possible 16 16 0) (possible 21 0 0) 16 21 = .missed := by decide +kernel
example : (Pair.mk 10 16 0 21).check 10 8 = true := by decide +kernel
example : (Pair.mk 10 16 0 21).check 10 9 = false := by decide +kernel
example : (Pair.mk 10 16 0 21).check 11 7 = false := by decide +kernel
-- A tie is a negative answer to a strict comparison. Reject a bad denominator.
example : (Pair.mk 1 2 2 4).check 1 2 = true := by decide +kernel
example : (Pair.mk 3 2 1 4).check 2 1 = false := by decide +kernel
example : (Pair.mk 0 0 1 4).check 0 1 = false := by decide +kernel

private def costs (price : Audit → Nat) :=
  (audits.map price).mergeSort (· ≤ ·)

#guard ((costs fun r => r.x + r.y).take 10).sum == 128
#guard ((costs fun r => r.printed.n + r.printed.m).take 10).sum == 342
#guard (audits.map fun r => r.x + r.y).sum == 2068425
#guard (audits.map fun r => r.printed.n + r.printed.m).sum == 3158346

end BioLean.Tests.Crux
