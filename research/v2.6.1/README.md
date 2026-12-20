# V2.6.1 — evidence coverage and omission review

Review date: 20 December 2026. Preserve the V2.6.0 baseline and its exact primary failures; this is a targeted release probe, not a fresh full audit.

- [Baseline counts and 58 original failed URLs](baseline.json)
- [Individual failed-primary source disposition](failed-primary-review.json): links each failure to affected records, prior matching evidence and newly registered alternatives. A matched alternative does not restore the failed original endpoint.
- [New evidence contracts and rationale](added-contracts.json)
- [Omission and duplicate decisions](omissions.md)
- [Eight baseline Fab monitoring gaps](monitoring-gaps.md)
- [Reproducible read-only candidate probe](probe.py)

Original denial or retry cooldown is respected. The new target endpoints are checked independently; pending or failed reads never count as a match. Both previous observations and the actual new observation timestamps remain in audit.json. Documentary and project evidence are not treated as facility-specific operating evidence. Discovery remains a bounded review queue; no automated promotion.

## Candidate verification

[Candidate run 50571363490](https://github.com/Xiaolong-6/fab-atlas-au/actions/runs/50571363490) completed successfully, including the 13 new endpoints (nine page requests, four deferred; eight readable, one local PDF-tool failure), and two discovery rotations. All 64 registered sources have now been considered, 40 ever returned readable content; a considered source under a hold is not a successful request. All earlier evidence observations retain original dates. [Candidate snapshot and counts](verification/candidate.json), [actual initial endpoint readings](verification/initial-readings.json). Two bot leads reviewed and resolved without adding duplicate/out-of-scope fabs.

The final candidate retries the single PDF only after installing required parser tools; no restricted or cooldown URL is retried. See retry-pdf.py.

## Release snapshot

[Final candidate run 50571652184](https://github.com/Xiaolong-6/fab-atlas-au/actions/runs/50571652184) installs the missing PDF parser and retries the ASX report. It reads successfully but does not match the full contract, so no additional evidence claim is made. [Actual PDF retry](verification/pdf-retry-reading.json) · [Final verified audit metrics and exact run provenance](verification/final.json).

45 provisional physical groups (19 semiconductor/general, 26 specialised), 90 total records, 37 counted groups with facility-specific evidence and 8 documentary only. 166/226 primary and 51/73 supplementary URLs are readable in the retained-plus-targeted snapshot; 58 baseline failures remain incomplete and two new primaries are deferred. Eight new pages matched nine independent contracts; the re-read PDF is readable with anchor mismatch; four new endpoints were not contacted under robots or origin holds. No claim is made that the national inventory is complete.
