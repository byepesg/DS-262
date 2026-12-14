# Datasheet: data used to train and evaluate the ATT&CK query embedder

Format after Gebru et al., "Datasheets for Datasets". Facts come from the AEGIS experiment log; where something was not re-verified for this document it says so.

## Motivation

To teach an embedding model to map the way a SOC analyst (or an alert) describes behavior onto MITRE ATT&CK techniques, and to measure that honestly. Created by the project's authors, who are students; no external funding.

## Composition

| Set | Size | What it is | Role |
|---|---|---|---|
| English examples | 4,094 | the project's first training set | training. *Provenance is described in the AEGIS experiment log (E0-E30); I did not re-verify it for this document.* |
| Operator-style queries | 2,344 | one sentence an analyst might type, per technique, written by an LLM from the technique's text | training |
| ATT&CK procedure examples | 17,108 | public MITRE text (ATT&CK v20.1) describing how malware, tools, groups and campaigns use techniques; 111 removed for overlapping with TRAM test | training |
| TRAM development sentences | 2,641 | sentences from 74 threat reports (CTID TRAM2, Apache-2.0) | training |
| Spanish synthetic exams | 120 + 120 | operator queries (generation details are in the AEGIS log, not re-verified here) and alert titles (LLM-written: 60 techniques chosen at random with seed 11, one short and one long alert each) | evaluation |
| TRAM test | 1,857 sentences, 75 reports (4,498 before the split) | human-labeled threat-report sentences | evaluation (shares domain with training) |
| AnnoCTR | 3,219 sentences, 112 documents, 138 techniques | human-annotated, **CC-BY-SA 4.0** | evaluation only, never trained on |
| Technique documents | 706 | one enriched text per ATT&CK v20.1 technique | the search index |

Labels are technique ids (ATT&CK v20.1). Sentences quoted from public reports are not personal data; the generated text contains none by construction (not exhaustively audited).

## Collection and preprocessing

- Generated sets: an LLM (DeepSeek for the Spanish sets) was prompted per technique; the prompts are in the AEGIS repository (`tests/espanol/`). The label is **the technique the text was generated for, not validated by an expert**.
- Filtering: examples whose 5-gram overlap with an evaluation set was >= 0.5 were removed; sentences whose label is not a valid v20.1 id were dropped (168 in TRAM, 48 in AnnoCTR).
- An error in a filter (escaped backslashes that made an anti-leak regex inert) was caught before training because the counts did not match an earlier run, and fixed.

## Label quality (measured)

Two blind LLM judges re-labeled the Spanish exams: 92 of 120 operator labels matched the judge's main answer, 21 the same technique family, **7 unsupported**, 6 ambiguous; for alerts 81 / 25 / **14** / 26. A random sample of 150 training queries: 4.0 % unsupported, 18 % ambiguous. No human expert has audited any of this.

## Uses and non-uses

Fine for research on mapping text to ATT&CK and for ranking techniques as an analyst aid. Not for training or evaluating automatic attack attribution, and not a substitute for an expert-labeled benchmark.

## Known problems

1. Label noise in generated data (above), concentrated in Resource Development techniques that a SOC cannot observe.
2. **Style bias:** the synthetic sets share one generator; scores on them overstate real-world accuracy.
3. **Overlap:** TRAM test is not independent of what the model saw (63.2 % of its sentences have a nearest training neighbor with the same label); AnnoCTR is the independent check.
4. **Language gap:** the only Spanish exams are synthetic.
5. ATT&CK v20.1 only.

## Distribution and maintenance

ATT&CK text: MITRE, per its terms of use. TRAM2: Apache-2.0. AnnoCTR: CC-BY-SA 4.0 (evaluation only, not redistributed here). Generated sets are not redistributed with this repository. Maintained by the project authors; no update schedule.
