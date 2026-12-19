# Australian Fab census — V2.5

As of 19 December 2026. V2.4 is pinned at commit `c5950840d6e3ad7e5d1a6b63d76538b1dae0820d`. This is a first documentary census pass, not an assertion of exhaustive coverage. The purpose is to inventory physical semiconductor and micro/nanodevice fabrication infrastructure in Australia, including non-ANFF, privately operated and specialised facilities. No operator was contacted.

## Reading this directory

[Permanent counting methodology](../../docs/CENSUS.md) · [Data dictionary](../../docs/DATA.md) · [Changelog](../../docs/CHANGELOG.md) · [Research archive](../README.md)

The [2026 National Semiconductor Roadmap](https://www.ansto.gov.au/media/9687/download?inline=#page=14), figure 3.2, is a cross-check. Its core infrastructure labels are already represented in V2.4 (including projects and support services); it notes the late-2024 Bosch Melbourne closure. This directory has a broader device-fabrication scope while excluding the general semiconductor supply chain.

| File / directory | Purpose |
|---|---|
| [census-review.json](census-review.json) | Current classification, evidence URLs and rationale per stable facility ID. |
| [new-records.json](new-records.json) | Additions manifest against V2.4, linked by ID and batch; full record content lives only in [facilities.json](../../facilities.json). |
| [follow-up.json](follow-up.json) | Current lead, excluded/ambiguous sites, evidence and next question. Some investigated leads have now been added; consult their disposition. |
| [discovery-log.json](discovery-log.json) | Targeted searches and material result URLs, not complete SERPs. An indexed result is not a direct check. |
| [university-coverage.md](university-coverage.md) | First-pass Universities Australia roster, additional providers and follow-up. |
| [industry-government-coverage.md](industry-government-coverage.md) | State-by-state and government/corporate discovery coverage, explicit gaps. |
| [duplicate-review.json](duplicate-review.json) | Pairwise/cluster identity checks, canonical counted groups and source links. |
| [batches/03-industry-government.md](batches/03-industry-government.md) | Batch 03 decisions and bounded coverage. |
| [verification/03-hosted-audit.json](verification/03-hosted-audit.json) | Final candidate source audit and browser checks, pinned to exact source set. |
| [verification/02-hosted-audit.json](verification/02-hosted-audit.json) | Pinned checkpoint 02 source and browser results. |
| [batches/02-follow-up.md](batches/02-follow-up.md) | Batch 02 decision notes and source limitations. |
| [verification/01-hosted-audit.json](verification/01-hosted-audit.json) | Pinned checkpoint 01 hosted audit: source-level results for the first six additions and actual browser checks. |
| [summary.json](summary.json) | Derived totals; regenerate with `python3 research/v2.5/summarise.py`. |

## Release census

See the [generated summary](summary.json) for the authoritative counts. Release totals: 89 directory records, 78 existing records and 11 project records. 44 provisionally counted fab groups (19 semiconductor/general and 25 specialised), 11 process services, 4 shared/possible duplicate records, and 7 unresolved. By directory operator type: 18 ANFF/university, 14 university, 10 commercial and 2 government groups. Eleven additions relative to V2.4; 57 lead/decision rows and 16 duplicate identity cases. These counts do not estimate all operating fabs in Australia or the number of cleanrooms. No operator was contacted.

The 86-record hosted source audit completed with 149/199 readable URLs. The 50 incomplete readings are not all invalid URLs, and the audit result does not by itself validate a facility claim. Browser checks passed all six viewport widths. See the pinned verification record. Batch 03 completes the bounded commercial and government screening; the final hosted audit read 164/219 directory source URLs (55 incomplete), with every incomplete reading retained in the pinned result and live audit. Browser checks passed at all six widths; see verification 03. The audit checks directory source URLs, not every discovery/lead link.

## Remaining work

- Resolve campus/room/equipment identity in provisional groups and review the current operational status of historical leads.
- Extend corporate and public-agency rosters and unresolved site-level evidence beyond the completed targeted coverage pass. No positive or negative search alone establishes saturation.
- Verify current evidence for projects before changing operating counts; bounded source failures and uncertainties must be documented before release.
- Run tests and the candidate workflow for future revisions. Release verification is recorded separately from data decisions. Future updates require the same review gate.
