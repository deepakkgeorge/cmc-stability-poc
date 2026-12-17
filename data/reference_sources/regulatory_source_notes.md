# Regulatory and standards sources collected for the mock dataset

This is a source inventory for later requirements and ontology work. It does not assert that every reference applies to every mRNA-LNP product, nor does it define compliance rules.

| Source | Relevance to the collection | Notes |
|---|---|---|
| [21 CFR §211.166 — Stability testing](https://www.ecfr.gov/current/title-21/chapter-I/subchapter-C/part-211/subpart-I/section-211.166) | U.S. drug-product stability-testing regulation; points to written programs, intervals, storage conditions, methods, marketed container-closure, batches, and records. | Jurisdiction-specific legal text; retain the accessed version/date when it is modeled later. An automated fetch on 2 December 2026 did not return the section text from this environment (the response ended at unblock.federalregister.gov). The link was not re-verified and has not been replaced. |
| [ICH Q1A(R2)](https://database.ich.org/sites/default/files/Q1A_R2_Guideline.pdf) | Stability-study design and data package terminology. | Guidance source; product-specific interpretation remains separate. |
| [ICH Q1B](https://database.ich.org/sites/default/files/Q1B_Guideline.pdf) | Photostability context for light exposure studies. | Use as a reference when describing the public light-exposure experiment; do not assume its study is a formal ICH Q1B study. |
| [ICH Q1D](https://database.ich.org/sites/default/files/Q1D%20Guideline.pdf) | Bracketing and matrixing design terminology. | Source for future study-design context, not a claim that the synthetic study follows a regulatory design. |
| [ICH Q1E](https://database.ich.org/sites/default/files/Q1E_Guideline.pdf) | Evaluation of stability data. | No shelf-life inference is made from the synthetic values in this collection. |
| [ICH Q5C](https://database.ich.org/sites/default/files/Q5C_Guideline.pdf) | Stability testing of biotechnological/biological products. | Applicability to a specific mRNA-LNP product requires domain/regulatory review. |
| [ICH Q6A](https://database.ich.org/sites/default/files/Q6A%20Guideline.pdf) and [ICH Q6B](https://database.ich.org/sites/default/files/Q6B_Guideline.pdf) | Specification, test procedure, and acceptance-criteria terminology. | Q6A and Q6B have different scopes; do not apply their criteria mechanically to the synthetic example. |
| [PMDA Moderna review report](https://www.pmda.go.jp/files/000243267.pdf) | Public product-review source for an mRNA-1273 example. It lists stability attributes and describes the primary long-term study context. | Table 4 on PDF page 8 gives study design (three pilot-scale batches, -20 ± 5 °C, ambient humidity, package, and six-month period); it is not a row-level numeric result dataset. |

The [open-access experimental study](https://pmc.ncbi.nlm.nih.gov/articles/PMC9697436/) is registered separately as a measured-value source. Its tables concern an experimental standard-composition mRNA-LNP, not mRNA-1273 or a marketed product. The paper states CC BY 4.0; preserve attribution and source location with any copied values.
