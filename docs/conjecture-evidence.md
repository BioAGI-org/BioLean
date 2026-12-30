# Which observations are already available?

A follow-up to [the BioLean pilot](conjectures.md), 30 December 2026.

**The best lead is the reverse peanut cross.** We found the original leaf RNA runs and a
paper reporting the reverse hybrids with matching parent accessions. We could not verify a
matched reverse leaf expression dataset or recover the catalogue's exact list of 98 loci.
The deciding observations are still missing.

We chose two more questions from the [270 indexed entries](https://conjectures.claude.com/genome-gazing)
because their published counts let us test how a subset or an ambiguous label changes a
conclusion. This was a deliberate choice after reading the results. We did not screen all
270 for eligibility or estimate a success rate. Both new questions remain open.

| Entry | Data checked | What follows |
|---|---|---|
| [232 · peanut](https://conjectures.claude.com/genome-gazing/232) | NCBI run records and a reciprocal-cross paper | Three diploid leaf libraries cover one direction. The paper identifies possible material for the other. |
| [273 · inner ear](https://conjectures.claude.com/genome-gazing/273) | Mouse expression matrices at three ages | All five genes are enriched in two marker comparisons. Independent evolutionary losses need separate evidence. |
| [152 · human duplications](https://conjectures.claude.com/genome-gazing/152) | Published origin counts and database membership totals | A maternal majority holds across all 78 sites. It remains open in the 38-site subset absent from the discovery database. |
| [49 · moths and butterflies](https://conjectures.claude.com/genome-gazing/49) | Published species calls and independent specimen metadata | A strict majority depends on three unresolved species. Four comparison runs trace to a single second moth. |

## 232 · Finding the right peanut data

The [15-run manifest](../data/conjectures/arachis.tsv) links experiments, samples, tissue and
replicate labels in [BioProject PRJNA380954](https://www.ncbi.nlm.nih.gov/bioproject/PRJNA380954).
[Download NCBI's run metadata](https://trace.ncbi.nlm.nih.gov/Traces/sra-db-be/runinfo?acc=SRP102938)
or open the diploid hybrid runs directly.

| Leaf RNA | Accessions | Interpretation |
|---|---|---|
| Diploid F1 | [SRR5409263](https://www.ncbi.nlm.nih.gov/sra/SRR5409263), [SRR5409264](https://www.ncbi.nlm.nih.gov/sra/SRR5409264), [SRR5409265](https://www.ncbi.nlm.nih.gov/sra/SRR5409265) | All labelled IpaDur2 diploid hybrid. The archive gives no developmental age. |
| Parent species | SRR5409266–68 and SRR5409269–71 | *A. ipaensis* K30076 and *A. duranensis* V14167 |
| Induced allotetraploids | SRR5409260–62 and SRR5409257–59 | First and ninth generations. Ploidy differs from the F1. |

The three diploid libraries are also available as direct SRA-format downloads from the
[NCBI public archive](https://registry.opendata.aws/ncbi-sra/).
[SRR5409263 (966 MB)](https://sra-pub-run-odp.s3.amazonaws.com/sra/SRR5409263/SRR5409263),
[SRR5409264 (824 MB)](https://sra-pub-run-odp.s3.amazonaws.com/sra/SRR5409264/SRR5409264)
and [SRR5409265 (853 MB)](https://sra-pub-run-odp.s3.amazonaws.com/sra/SRR5409265/SRR5409265)
contain raw data. We checked availability and sizes without downloading the libraries.

The [catalogue analysis](https://conjectures.claude.com/genome-gazing/232) assigns *A. ipaensis*
as mother using plastid evidence. In [Figure 3a's counts](../data/conjectures/peanut-expression.tsv),
the fraction of loci with under 10% maternal RNA is 64/98 in the half-methylated panel
and 295/15,480 among other genes. That is a **34.3-fold** difference in frequency.
The opposite extreme occurs at 1/98 and 317/15,480, respectively. The enrichment describes
one direction. Both strain and parental role remain possible explanations.

The files listed in [version 3](https://conjectures.claude.com/data/c/232/v3/page.json) are
figures and a preview image. The named per-gene outputs do not appear there as a downloadable
table. We used the authors' tally and inspected the public metadata. We did not reconstruct
their allele assignments from raw reads.

### A concrete lead and a naming trap

[García et al. (2020), Table 1](https://doi.org/10.1002/csc2.20233) reports four diploid
K30076 × V14167 hybrids (IpaDur3–6) and six V14167 × K30076 hybrids (DurIpa7–12). The study
examined cytogenetics and pollen. **Do not join records by the name IpaDur2.** In that paper,
IpaDur2 involves K7988. The [neopolyploid study](https://doi.org/10.1093/g3journal/jkab289)
uses IpaDur2 for material from the K30076 and V14167 stocks. Even matching accessions do not
establish that two stocks or samples are identical.

The [study at IBONE in Corrientes, Argentina](https://ainfo.cnptia.embrapa.br/digital/bitstream/item/219072/1/csc2.20233.pdf#page=3)
reports marker confirmation of hybrid identity. The material dates to 2013–14. The authors
mention storage of fruit at the IBONE germplasm bank before germination. This is a lead for
tracking the specimens, with no evidence that the bank retains them today.

The first questions for collaborators are whether RNA, archived leaves or living material
survive for the two directions, and whether parentage, plant identities, leaf stage and
replicates can be matched. Request the original 98 IDs, reference versions, eligibility flags
and per-allele counts from the catalogue authors before looking at new outcomes. A new panel
requires its own statement. A comparison restricted to the reported 64 forward positives
requires accepting those calls first. At the pilot threshold, 24 validated switches suffice
and 41 validated failures exclude the pattern. Unknowns stay open. A switch alone cannot
establish imprinting.

### What the search ruled in

On 30 December the SRA query `"Arachis"[Organism] AND "RNA-Seq"[Strategy]` returned 5,863
experiments from 306 studies. We screened experiment, sample and study metadata for both
species names, both parent accession numbers, IpaDur or DurIpa, reciprocal crosses and
diploid hybrids. The [screen](../scripts/conjectures/archive.py) returned 39 candidate
experiments. Each row below counts only hits within the study.

| SRA study | Hits | Reason for classification |
|---|---:|---|
| [SRP102938](https://www.ncbi.nlm.nih.gov/sra/?term=SRP102938) | 9 | Three diploid libraries in one direction and six tetraploid libraries |
| [SRP318344](https://www.ncbi.nlm.nih.gov/sra/?term=SRP318344) | 9 | IpaDur in an [allopolyploid comparison](https://doi.org/10.1093/genetics/iyac118) |
| [SRP345777](https://www.ncbi.nlm.nih.gov/sra/?term=SRP345777) | 6 | Cultivated peanut growth forms. The abstract names both ancestors. |
| [SRP608349](https://www.ncbi.nlm.nih.gov/sra/?term=SRP608349) | 3 | IpaDur seed samples |
| [SRP651023](https://www.ncbi.nlm.nih.gov/sra/?term=SRP651023) | 12 | The two parent species and cultivated peanut, no labelled reciprocal F1 |

We also checked [SRP754154](https://www.ncbi.nlm.nih.gov/sra/?term=SRP754154), another
allotetraploid study cited in the card, and [GSE71357](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE71357),
a leaf DNA methylation study. Sparse labels, unpublished results and other repositories remain
possible sources. The screen cannot prove that a reverse dataset does not exist.

## 273 · Rechecking the expression evidence

The [catalogue](https://conjectures.claude.com/genome-gazing/273) describes four affected
lineages as New World porcupines, quolls and two bat lineages. The [published files](https://conjectures.claude.com/data/c/273/v3/page.json)
do not identify the full set of 13 lineages with per-gene calls and branch assignments. That
prevents an independent recount. The original result remains conditional on those assignments.

A separate claim on the same card is directly checkable. We used the deposited
[GSE274279](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE274279) gene count matrices
from the mouse inner-ear [study](https://pubmed.ncbi.nlm.nih.gov/40440168/). We took the
utricle samples at 3, 12 and 24 months and matched genes by Ensembl ID. In particular,
[Gm29133 in the matrices is Lrrc77](https://www.informatics.jax.org/marker/MGI%3A5579839)
(ENSMUSG00000100962).

We used [two hair-cell markers](https://pmc.ncbi.nlm.nih.gov/articles/PMC8307294/),
Myo7a and Pou4f3, independently of the five target genes. The primary group has a nonzero
count for both markers. The sensitivity analysis accepts either marker. The same reference
group has neither marker detected. We divided each gene's sum by the sum across all genes
in its group, then divided the positive fraction by the reference fraction. A denominator
of zero cannot provide a fold estimate.

| Age | Both positive / neither detected | Range over five genes, both markers | Range with either marker |
|---|---:|---:|---:|
| 3 months | 207 / 3,376 | 1.56–1.80× | 1.73–2.06× |
| 12 months | 158 / 4,156 | 1.87–2.33× | 1.90–2.23× |
| 24 months | 286 / 3,635 | 3.57–4.29× | 3.15–3.80× |

All five genes have a larger normalized fraction in the positive group in each sample under
both definitions. The [30 rows](../data/conjectures/utricle.tsv) give the counts and denominators.
The catalogue reports 14–26× against neighboring cells. Our marker proxy uses a broader
reference and can misclassify nuclei with sparse counts. The direction agrees, while the
magnitude remains sensitive to the comparison. These are overlapping analyses of the same
data with one matrix per age. They establish neither an age trend nor a genetic loss event.

## 152 · Does the maternal majority survive removing discovery sites?

[Figures 3 and 4](https://conjectures.claude.com/genome-gazing/152) summarize a reanalysis of
[Icelandic family data](https://zenodo.org/records/14025565). Of 78 de novo hotspot duplication
sites, 41 were assigned to the mother. Even if every other site is paternal, 41 is a majority.
That inference assumes correct assignments. The evidence for enrichment excluded 40 sites
also listed in gnomAD, which helped define the hotspots. The origin comparison included them.

**Ask for the cross-tabulation of parental origin by database membership.** How many of the
38 retained sites are maternal? All 40 removed sites could be among the 41 maternal ones.
Alternatively, all 38 retained sites could be maternal. The [Lean theorem](../BioLean/Proto/Conjectures.lean)
`Bounds.allows_subsetCount_iff` proves the two-sided bound is exact given only a panel count
interval and the subset size. It places no distributional assumption on missing labels.

The new statement asks specifically about the 38 unlisted sites. Twenty confirmed maternal
sites establish a majority. Nineteen confirmed nonmaternal sites rule it out. A table with
zero maternal sites among the 38 would contradict the reported aggregate. This question
needs the precise map and matched assignments. Generalization to new families would require
an independent cohort. We used published summaries only.

## 49 · What does a second animal establish?

[Figure 3](https://conjectures.claude.com/genome-gazing/49) classifies 16 species by whether
junctions between chromosome fragments recur in another animal. Eight show sharing along
the stretch, three have partial sharing, two have none and three are undetermined.

The new statement asks whether a **strict majority** of these species have sharing along
the stretch. Holding partial calls separate gives 8–11 qualifying species. One more full
call settles it positively. All three undetermined cases must fail to rule it out. Counting
even localized sharing changes the endpoint and already gives at least 11. Neither definition
demonstrates transmission from parent to offspring. That needs evidence from related animals
and a comparison against recurrent formation.

We checked the [specimen metadata](../data/conjectures/footman.tsv) behind the dingy footman
example against the [assembly paper](https://doi.org/10.12688/wellcomeopenres.23966.1).
ERR11867197 belongs to SAN00002654. The four comparison runs ERR11872546–49 all belong
to Ox000067. The second specimen's sex is unrecorded in SRA. We count one second animal
and leave its sex unspecified. This verifies the specimen distinction only. The junction
counts remain the catalogue authors' calls.

## Reproduce the checks

The [two new statements](../BioLean/Examples/ConjectureFollowup.lean) retain vacuous opinions.
The original three-question planner still works. In the extended menu, six complete readouts
cover all five questions if a fresh mammal audit is required. The two additions are the origin
cross-tabulation and adjudication of the three species. The costs count readouts, regardless
of the number of specimens, experiments or files needed.

Run the offline checks from the repository root.

```sh
scripts/dev/lake.sh build BioLean.Tests.Conjectures
scripts/dev/lake.sh env lean --run BioLean/Tests/Conjectures.lean
uv run --locked pytest -q tests/test_conjectures.py tests/test_conjecture_evidence.py
```

Optional online checks compare the five cards and two specimen manifests to the sources.
The full survey is live and counts can change. The GEO archive is about 210 MiB. The script
verifies its SHA-256 digest and reads the processed expression matrices in place.

```sh
uv run --locked python scripts/conjectures/check_sources.py
uv run --locked python -m scripts.conjectures.archive --survey
work=$(mktemp -d)
curl -fSL https://ftp.ncbi.nlm.nih.gov/geo/series/GSE274nnn/GSE274279/suppl/GSE274279_RAW.tar -o "$work/GSE274279_RAW.tar"
uv run --locked python scripts/conjectures/utricle.py "$work/GSE274279_RAW.tar"
```
