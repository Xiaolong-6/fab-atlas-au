# Australian Fab census — V2.5 candidate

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
| [batches/02-follow-up.md](batches/02-follow-up.md) | Batch 02 decision notes and source limitations. |
| [verification/01-hosted-audit.json](verification/01-hosted-audit.json) | Pinned checkpoint 01 hosted audit: source-level results for the first six additions and actual browser checks. |
| [summary.json](summary.json) | Derived totals; regenerate with `python3 research/v2.5/summarise.py`. |

## Current checkpoint

See the [generated summary](summary.json) for the authoritative counts. Current candidate totals: 86 directory records, 75 existing records and 11 project records. 41 provisionally counted fab groups (19 semiconductor/general and 22 specialised), 11 process services, 4 shared/possible duplicate records, and 7 unresolved. Eight additions relative to V2.4. These counts do not estimate all operating fabs in Australia or the number of cleanrooms. No operator was contacted.

The earlier 84-record hosted source audit completed with 134/189 readable URLs. The 55 incomplete readings are not all invalid URLs, and the audit result does not by itself validate a facility claim. The earlier browser checks passed all six viewport widths. See the pinned verification record. Batch 02 addresses Halocell corroboration and resolves additional leads; latest source and browser checks remain to be collected.

## Remaining work

- Resolve campus/room/equipment identity in provisional groups and review the current operational status of historical leads.
- Complete targeted coverage beyond the initial university roster and across corporate/government facilities. No positive or negative search alone establishes saturation.
- Verify current evidence for projects before changing operating counts; bounded source failures and uncertainties must be documented before release.
- Run tests and the candidate workflow. The production branch remains V2.4 until candidate review and release verification are complete.
