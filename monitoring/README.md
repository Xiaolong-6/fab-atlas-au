# Automated facility monitoring

## Purpose and scope

The monitor covers every permanent record ID, not just URLs. This is a risk-based evidence check, **not** a remote determination of cleanroom operations. The monitor never changes curated group identity, stage, equipment or logos. V2.6 obtains representative IDs from the active physical group registry.

| File | Role |
|---|---|
| `contracts.json` | Explicit facility-source evidence rules. Each URL and scope has groups of required terms. |
| `retired-contracts.json` | Immutable prior definitions, retirement reasons and replacement IDs. |
| `engine.py` | Normalised anchor matching, retry policy, facility aggregation, alert queue. |
| `dispositions.json` | Explicit human closure ledger keyed by review alert ID (with review date, evidence and reason). |
| `verify.py` | Report consistency and release gate. |
| `page.mjs` | Static dashboard and downloadable reports. |
| `../monitoring/reader.py` | Host-grouped HTTPS fetch, public Chrome rendering, PDF extraction, history. |
| `../test_monitoring.py` | Regression tests for independent contracts, access policy, PDF fallback and coverage. |
| [audit manifest](../data/audit-manifest.json) | SHA-256, byte length, timestamp, run count and immutable archive asset identity. |
| `data/audit.json` (materialised, ignored by Git) | Latest exact evidence report, source states and bounded 52-run primary history; unchanged public download shape. |

## Contracts

A contract has a permanent `id`, `facilityId`, exact HTTPS `url`, `scope`, and `anchors`. Every group in `anchors` must match, with alternatives within a group. Matching is case-insensitive, token-boundary aware and punctuation-normalised. Public HTML is stripped of script/style/navigation/footer/header, then interpreted as text; PDF sections are extracted locally. The same shared URL can support multiple facilities only when **each** distinct contract matches. A readable page alone cannot establish facility evidence. A failed or deferred read never counts as a current match, even if a previous digest exists.

Scopes:

- `facility`: the specific facility or a named capability is documented on an operator/institution/partner page. This is evidence availability, not operating status, access or independent physical fab identity.
- `project`: specific funding, planning, construction or commissioning documentation. No stage progression is inferred.
- `documentary`: dated announcements, historical publications or narrow supporting records, including accreditation. These cannot establish present operating status.

The provisional physical fab groups also receive a separate coverage count, using only the already-counted representative ID from the census; related rows cannot inflate this metric. A facility summary ranks fresh matched facility/project evidence above documentary-only evidence. If nothing matches, it is unverified this run. Anchor absence can reflect a redesign, changed terminology, partial extraction or real change; manual verification is required. Review the report before editing technical records.

## Weekly execution

The production workflow runs Sunday 22:17 UTC, or manually. HTTP, Chrome and PDF readers are bounded and grouped by host; evidence-contract endpoints are prioritised, and each host queue has a nine-minute budget (remaining checks explicitly skipped, not counted as readable). independently registered supplementary sources do not change the primary URL denominator. On temporary network failures an HTTP/1.1 retry is permitted. Explicit 401/403/429/451, CAPTCHA redirects or challenge pages are not reattempted in the same cycle; no proxy, login, CAPTCHA handling or alternate runner is used to get around access restrictions. Unsuccessful checks retain last successful digest/date for reference, but not fresh coverage. Success next eligible after six days; temporary/other failures after 7/14/28 days; blocked after 14/28/56 days. HTTP 429 Retry-After can extend that period. Deferred URLs remain in reports and the facility registry. If any host returns 429 the remainder of that host queue is skipped. A separate rolling eight-day metric counts recent successful matches not yet due and excludes any subsequent failure. It is not a fresh run metric. A systemic outage guard fails the workflow rather than replacing the last validated report when a large set of previously readable primary sources collapses by more than half, or no source is readable in a large run. A scheduled run is a scan of all records, not a promise to contact every source every week.

PDF text extraction is bounded to 64 MB. Explicit #page fragments use the designated page. OCR uses the selected page or at most the first three pages, 150 dpi; the extraction method is visible. OCR text is not a full-document verification. Changes in extraction method may invalidate fingerprint comparability and are flagged as extraction changes. No body text, cookies or credentials are persisted. Redirect query strings not present in the curated original URL are removed (including challenge tokens). Source hashes are for change detection, not a semantic certification.

## Maintenance and review

- Add or update at least one independently supportable contract per permanent facility ID when changing the directory. Prefer current official facility and service pages, then public partner, grant or accreditation documents. Label dated documents honestly. Do not use company home/contact pages to confirm factory operations.
- To repair a missing or blocked endpoint, verify an official replacement and add its own rule. Do not change the authoritative source list simply to improve a metric.
- Inspect unverified records, evidence-anchor mismatches, changes, repeated failures and redirects in `monitor-alerts.json`. Content and source-change alerts persist in the review queue even after later unchanged checks. Close by adding the alert ID to `dispositions.json` with review date, evidence URL and rationale. Current coverage gaps and documentary-only reminders are recalculated each run. An alert is a review task, not a proposed automatic amendment. Source text and equipment keyword differences may be unrelated to operations. Previously unlisted or private sites are outside the monitor.
- No model API, token budget or secrets are required for scheduled checks. Manual research is still needed for new sources and meaningful data amendments. For this release only, the read-only candidate workflow can refine a same-day first pass using `refine.py` and the archived initial contract registry. It retains unchanged observations, rechecks new/changed rules and makes one standard direct attempt for prior non-denial temporary/empty responses. Explicit denials are not rechecked. This is not a scheduled retry override. Candidate report serialization failure recovery archives negative states from verified runner logs only, with their actual timestamps and explicit provenance; successful readings must be re-materialized, never inferred from logs. A separate generated checkpoint artifact protects completed reads if report validation later fails.

Public outputs: `monitor/`, `monitor.json`, `monitor.csv` (one row per evidence contract), `monitor-alerts.json`. The output is generated, not committed. `data/audit.json` is the materialised canonical snapshot: `sources` primary records, `supplementarySources` separately registered alternate endpoints, `monitor` current facility status and review queue, `runs` historical primary status and monitor summaries.

Run `python3 -B -m unittest`, `python3 -B -m monitoring.verify`, `node --test tests/explorer.test.mjs`, `node scripts/build.mjs`. Real-network candidate checks are non-publishing; production validates and builds before writing/deploying the snapshot.

## V2.5.3 maintenance integration

The separately versioned [maintenance bot](../maintenance/README.md) derives tasks from a validated audit, discovers only allowed public links and records independent review proposals. It cannot change current or rolling evidence coverage; only manually approved independent contracts in this directory participate in the monitor.


V2.6.3 registry reconciliation retains previous bot observations and marks newly registered endpoints or untested anchor contracts “not yet checked”. No new HTTP reads are inferred from manual official-source research. New URLs use robots-aware first checks and respect unexpired origin denials; successful body extraction evaluates all registered contracts. See `research/v2.6.3/`.

## V2.6.5 targeted source recovery

The same production workflow now runs `python3 -B -m monitoring.refresh` on Wednesday and Friday UTC, before existing discovery rotation, and on an explicit recovery release. It prioritises eligible pending and non-denial failure endpoints, especially records with no matched evidence. Up to 32 page endpoints per pass, at most four per host plus robots checks; eight independent host workers, 105-second host selection deadline (an in-flight request may finish later). Explicit access denials are not retried by recovery; normal official audit retains the existing backoff. The reader does not bypass origin holds or robots, and redirects are restricted to permitted same-origin destinations. No false successful observation is written for a held or unrequested URL. A recovery report retains the original timestamps and marks which observations were actual new attempts; rolling coverage requires a read within eight days. Supplementary sources are never counted as a successful read of the original primary URL.


## V2.6.6 automatic failover

`failover.py` is a pure selector: facility > project > documentary; within a
scope, prefer a matching primary URL, then a different registered site domain,
then a same-domain fallback. Within the same rank prefer the freshest actual
read and stable contract ID. Matched anchors must belong to this exact record.
An explicit denial, newer failure, pending contract, or read outside the eight-day
window excludes that source. Deferred reads may be fresh only if no later
failure occurred. Site-domain separation is network resilience, not proof of
editorial independence; related publishers may share content. Only the census
representative contributes to group totals. Active URL, scope, expiry and other
matching site domains are in `monitor.json` and the existing dashboard.

The recovery planner prioritises due facility contracts for counted groups
without fresh facility evidence, near expiry, or relying on a fallback. The
six-day success cadence, 32-request/4-host endpoint caps, robots and explicit
denial holds remain unchanged. No alternate proxy/IP or denial bypass, and no
read of a blocked URL is attributed to its fallback. An empty recovery pass
recalculates ageing if coverage changes. Newly approved contracts on already
read endpoints are pending until the next eligible read. The weekly audit
and maintenance/discovery rotation are unchanged.

## Snapshot persistence

Before tests, local builds or source collection, run `python3 -B -m scripts.audit_store restore`. This restores the exact manifest-pinned snapshot and verifies its SHA-256, uncompressed size, monitor timestamp and run count. No missing or corrupt asset is replaced by an empty or older report. The live checker, retry policy and 52-run window are unchanged. Production archives the complete validated snapshot as a lossless, content-addressed gzip Release asset; the manifest is advanced only after download and verification. Every distinct snapshot remains recoverable even after a run ages out of the rolling window. See [storage and recovery](../docs/MAINTENANCE.md#monitoring-snapshot-storage).
