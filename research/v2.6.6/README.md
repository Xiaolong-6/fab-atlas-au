# V2.6.6 — Verified source failover
Baseline: deployed V2.6.5, 2026-12-20, commit `cdf1d88046a5b0f60fd68b7f905e8c28afcef8e4`.
45 physical Fab groups, 95 records; 37 facility-level and eight documentary-only groups.
172/242 primary URLs readable, 56/79 supplementary endpoints readable.
42 primary + seven supplementary URLs returned HTTP 403. None removed.

- [403-review.json](403-review.json) archives each exact denied URL, its observed status, retry date, affected record IDs, distinct-domain matched contracts and reviewed alternatives. A fallback is not a full replacement for all claims on the denied page.
- [target-review.json](target-review.json) records the disposition of all eight documentary-only Fab representatives, source provenance and rejected candidates.
- [added-contracts.json](added-contracts.json) lists new independently reviewed rules (seven new endpoints and two new rules on existing URLs). Sources documenting a specific installed facility or its demonstrated actual production may support facility evidence; funding and historical reports alone remain documentary. Actual bot reads and anchor matches are required.
- [review.py](review.py) reproduces the original review and appends the reviewed contracts **only when run on the original baseline**; do not rerun on latest main.

No facility or census record was added or deduplicated differently. Network accessibility is distinct from verified facility-level evidence and from current operation. Dated source documents, particularly financial disclosures and industry news, still need regular human update as their publication dates age. The active source's eight-day expiry refers to the HTTP observation, not the age of the underlying claim. Read the actual production snapshot for outcomes; writing a new rule is not a successful check.
