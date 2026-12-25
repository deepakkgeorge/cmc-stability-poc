# CMCP-O copy

This folder is a verbatim copy of the public CMC Process Ontology release used by this project. The files were not edited.

| Field | Value |
|---|---|
| Ontology | Pistoia Alliance CMC Process Ontology (CMCP-O) |
| Release named by the publisher | v1.1.1 |
| Version written inside the ontology | `owl:versionInfo` **1.1.0** |
| Ontology IRI | `https://spec.pistoiaalliance.org/cmc/ontology/PharmaceuticalProcess/PharmaceuticalProcess-Merged` |
| Version IRI | `https://spec.pistoiaalliance.org/cmc/ontology/20260921/PharmaceuticalProcess/PharmaceuticalProcess-Merged` |
| Source repository | https://github.com/Pistoia-Alliance-Inc/Pharmaceutical-CMC-Process-Ontology-Public-Release |
| Commit copied | `2549468f3e59f8e179dd4172e6dabc0b6a20638b` |
| Tag `v.1.1.1` | points at `7e009dd26b4b2587639639a61c7eae8c84b43807`. Commit `2549468` is the later public-release merge of that tag and adds the OWL serialization. |
| Licence | MIT, as stated in the upstream README and in `dct:license` on the ontology |
| Copied on | 2026-12-25 |

The README says v1.1.1. The ontology file itself says 1.1.0. The commit hash is the unambiguous record.

## Files

| File | SHA-256 |
|---|---|
| `PharmaceuticalProcess-Merged.rdf` | `ff08f6f2a697e1dbc28679dfa6fd08d927b5c5d27f20e212f60f1e35be73de18` |
| `PharmaceuticalProcess-Merged.owl` | `27e29d1282b3f70db1b1c1b99544c26559c69829f027d99dd8aff449c55f5765` |
| `CMCProcessOntologyTermIndex.csv` | term index published with the release |
| `modules/*.rdf` | the three ontology modules and their catalog |
| `UPSTREAM-README.md` | upstream README, renamed so it is not read as project documentation |

Lookup and tests use `PharmaceuticalProcess-Merged.rdf`. The `.owl` file is the same ontology in OWL functional-style RDF/XML as published; RDFLib 7.6 does not parse that serialization.

Recipe Graph demonstration code and the SKOS converter were not copied. They are tools, not the ontology.
