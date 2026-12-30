/-! Counts checked by scripts/conjectures/check_sources.py. See docs/conjectures.md.
Anthropic, Claude Conjectures, Genome Gazing, consulted 2026-12-30.
The control counts are adapted from Xu et al. (2014), doi:10.1093/nar/gku375,
Tables S6 and S8, https://creativecommons.org/licenses/by/3.0/ . -/

namespace BioLean.ConjectureData

def zebraTPM : Nat × Nat := (4080, 141)       -- #22, Fig. 3a, family vs classical
def lowMaternal : Nat × Nat := (64, 98)    -- #232, Fig. 3a, one direction
def sixGeneLosses : Nat × Nat := (72, 104) -- #273, discovery, events
def newLineages : Nat × Nat := (4, 13)   -- #273, replication, affected lineages
def nonPlacental : Nat × Nat := (14, 78)  -- #273, outgroup, events

-- #49, Fig. 3a. Shared, partly shared, absent, undetermined (species).
def sharing : Nat × Nat × Nat × Nat := (8, 3, 2, 3)
-- #152, Figs. 3 and 4. Total sites, assigned maternal, absent from gnomAD.
def hotspots : Nat × Nat × Nat := (78, 41, 38)

-- Each site gives maternal then paternal reads, first with ZB107 as mother,
-- then with ZB306 as mother. Each gene is one control regardless of site count.
abbrev Gene := String × List (Nat × Nat × Nat × Nat)

def paternal : List Gene := [
  ("30074.m001408", [(21, 800, 29, 707)]),
  ("30005.m001245", [(5, 60, 4, 45)]),
  ("30074.m001409", [(9, 61, 14, 189)]),
  ("28166.m001094", [(1, 55, 2, 38), (7, 95, 1, 66)]),
  ("29739.m003761", [(1, 22, 1, 29), (1, 12, 1, 12)]),
  ("30138.m003979", [(3, 44, 1, 45)]),
  ("28830.m000228", [(1, 48, 0, 44)]),
  ("30147.m014492", [(0, 16, 1, 14)]),
  ("28629.m000565", [(36, 850, 41, 516)])]

def accession : List Gene := [
  ("28597.m000122", [(90, 0, 0, 120)]),
  ("30027.m000848", [(17, 0, 0, 30)]),
  ("30101.m000376", [(22, 0, 0, 6)]),
  ("28492.m000467", [(125, 0, 0, 70)]),
  ("29904.m002897", [(35, 0, 0, 36)]),
  ("30114.m000526", [(36, 0, 0, 56)]),
  ("30147.m014437", [(3, 143, 138, 2)]),
  ("29785.m000971", [(1, 106, 89, 1)]),
  ("29726.m004084", [(0, 73, 33, 0)]),
  ("29629.m001355", [(1387, 10063, 9509, 1457)])]

end BioLean.ConjectureData
