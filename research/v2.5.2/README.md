# V2.5.2 — Automated monitoring

Base: V2.5.1 commit `bda335e834b9ab6503c5e3e86bc4fe7e72d1d91b`. [Frozen baseline](baseline.json) records the exact 223 primary source outcomes (170 readable, 53 incomplete). The existing 89 directory records (78 existing, 11 project) and 44 provisionally documented fab groups remain unchanged.

## Objectives

- All permanent IDs have named, independently evaluated evidence contracts.
- Source accessibility, facility-specific public evidence, documentary evidence and real-world availability are kept distinct.
- Supplementary routes are separately audited; shared documents cannot inherit another facility's successful match.
- Bounded transient network retries, PDF OCR fallback, respectful backoff, persistent failure state.
- Machine-readable review queue and public facility monitoring report with traceable sources.
- Candidate network and browser verification before deployment.

Methodology and registry: [monitoring/README.md](../../monitoring/README.md), [contracts.json](../../monitoring/contracts.json). The baseline is immutable; the generated audit/report is the latest run. A matching dated announcement does not verify operations; no status/capability changes are made by this release. New facilities or material changes require review.

## Verified release readings

The first candidate run [50498035572](https://github.com/Xiaolong-6/fab-atlas-au/actions/runs/50498035572) initially reported 150/223 readable. Review identified four CAPTCHA redirects, two of which were incorrectly counted readable; the corrected first-pass count was 148/223. The second [candidate run 50499587701](https://github.com/Xiaolong-6/fab-atlas-au/actions/runs/50499587701) completed the targeted network collection but failed report serialization on a missing historical diff field. No release occurred. Its [actual failed reading outcomes](verification/refinement-attempt.json) were preserved from runner logs, not treated as fresh evidence. The final candidate re-read successful/newly configured endpoints and retained documented unsuccessful attempts without retrying denials. [Final artifact and test details](verification/hosted-audit.json).

| Metric | Verified outcome |
|---|---:|
| Directory records with configured evidence rules | 89/89 |
| Evidence contracts | 182 |
| Records with any matching specific evidence | 86/89 |
| Facility-specific evidence | 52 |
| Project-specific evidence | 11 |
| Documentary-only evidence | 23 |
| No matching evidence | 3 |
| Counted fab representatives with facility-specific evidence | 33/44 |
| Counted fab representatives documentary only | 10 |
| Counted fab representatives unverified | 1 |
| Readable primary source URLs | 165/223 |
| Readable supplementary source URLs | 28/42 |
| Records without a readable primary but with matching alternate evidence | 10 |
| Persistent review items | 43 |

V2.5.1's raw 170/223 primary readings are a historical baseline, not a facility-evidence coverage measurement. V2.5.2 classifies access interstitials, identifies exact facility/project evidence and retains other failures. The source denominator is unchanged. The counts do not certify operation, commissioning, equipment availability, or completeness of the national census.

[Remaining evidence limitations](verification/coverage-gaps.json) enumerate all 26 documentary-only or unverified records and their exact source outcomes. No missing evidence is converted to a fabricated operational claim. The scheduled job remains Sunday 22:17 UTC; explicit denial/backoff, failure preservation, and persistent human review are documented in the [monitoring method](../../monitoring/README.md).

Release validation: 37 Python tests, 10 JavaScript tests, generated report consistency plus static build and browser smoke checks at 1440, 1366, 1120, 768, 390 and 360 px. The final real-network candidate artifact was validated before publication.
