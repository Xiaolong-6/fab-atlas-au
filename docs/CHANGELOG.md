# Changelog

## V3.0.4 (2026-12-23)

- Retain 96 directory records and 46 documented physical groups (19 semiconductor or general and 27 specialised). Publish separate operation notes, pin qualifiers and exact links between census decisions and automated checks.
- Correct the QMF evaporation and AIBN reactive ion etching filters. Tie the 300 mm EpiFlx process to silicon substrates and a SiC film. Add lithography at MCN and Melbourne Physics, hot embossing and Hall evidence. Retain all previous specification IDs.
- Count matching groups consistently in Fabs, keep drill-downs within the active selection and export member and representative IDs. Fix the template for four existing records, equipment qualifiers, historical links and discovery review fields.
- Replace superseded UTS citations. Separate AIBN and COPE evidence. Require more specific evidence for CARF and SunDrive. Keep retired readings and require a new observation before crediting a replacement rule.
- Keep deferred first checks in the queue, compare coverage over a consistent eight-day window, distinguish scheduler activity from readings and flag expiring evidence. Retry incomplete model responses in smaller batches within the existing free quota. Retain manual review.

## V3.0.3 (2026-12-22)

- Add Micro-X's Tonsley CNT field-emitter manufacturing facility as one existing specialised device fab, distinct from externally supplied tube components. No wafer specification, raw CNT synthesis, equipment model or cleanroom class is inferred.
- Publish the documented building address and a named OpenStreetMap building marker (room unconfirmed). Preserve Micro-X as a compound search term rather than matching unrelated microfabrication and X-ray records.
- Add Triton Biosensors' Rowville strip line to high-priority revalidation. Local in-house strip production and historical reel-to-reel equipment are documented; specific local front-end functional structure formation remains unresolved, so do not count Triton.
- Record the dated candidate evidence ledger and append source contracts without crediting manual evidence as an automated reading.
- Update the census to 46 documented Fab groups and 96 directory records. Preserve the previous monitoring readings; the new facility awaits the first eligible automated match.

## V3.0.2 (2026-12-22)

- Record the 22 December connected-browser revalidation of 25 distinct blocked primary URLs across 15 facilities, with 22 readable. Preserve the dated `agent_checked` ledger and its follow-up; distinguish browser access from official PDF and indexed evidence.
- Clarify ACROSS's historical inventory and current centre activity, Monash AMB's PC2 microfabrication room and room-unconfirmed printer, and Monash REL's dated equipment list.
- Replace broken Quantum Diamond Foundry citations, retain historical automated observations, and remove the uncertain precise map pin. Clarify the Lindfield property transfer without inferring closure.
- Use the compact mobile heading “Australian Fab Atlas” and search placeholder “Search fabs or tools”; preserve the desktop title and accessible search label.
- Preserve all historical automatic check results and dates; new source contracts await automated checks. The census remains 45 documented Fab groups and 95 directory records, with 43 groups having facility-level automated evidence and two documentary-only at release review.
- Regression checks include narrow mobile widths down to 320 px, the existing map and filters, and evidence-ledger integrity. No paid models or scope expansion.

## V3.0.1 (2026-12-22)

- Correct technical-filter semantics and Fab group member matching; keep original cited evidence, 45 groups and 95 records.
- Improve source traceability, project review reminders, reproducible setup and explicit dispatch-based release controls.

## V2.8.2 — 20 December 2026

- Move recurrent monitoring snapshots out of the Git tree into checksummed, content-addressed gzip Release assets; keep a small manifest and exact bootstrap Git reference.
- Restore and verify before every consumer workflow; archive and verify only after production tests and before the bot commit or deployment.
- Preserve the complete prior snapshot, 52-run monitoring window, existing historical Git commits, public downloads, Fab census and financing evidence.

## V2.8.1 — 20 December 2026

- Separate release metadata and schema versions in census, discovery and maintenance; tests reject incompatible schemas, not newer release strings.
- Publish the sitemap and an explicitly named origin-root robots example, not a misleading project-path policy. Host administration is still required.
- Restore the Advanced Navigation reviewed official logo and pin its source (PR #2).
- No changes to the Fab census, financing evidence or monitoring observations; the large audit snapshot remains tracked.

## V2.8.0 — 20 December 2026

- Consolidate source, data, scripts and tests; preserve public paths and stable records.
- Add reviewed funding event ledger, cross-channel award-ID grouping and separate index-only fallback evidence.
- Validate schema, share escaping, lazy-load audit detail and add independent CI, release metadata and citation.
- See [release notes](RELEASE.md) and [maintenance guide](MAINTENANCE.md).

## V2.7.0 — 20 December 2026

- Add optional Tavily index-first discovery, rotating all 45 existing Fab representatives and national financing/infrastructure searches; cap provider requests to the free-tier budget.
- Optional OpenRouter free-model classification, validate exact source IDs and snippet excerpts; indexed results remain unverified candidate metadata, never direct source reads or census additions.
- Separate candidate cache, normalized URL deduplication, explicit review dispositions, dry-run and live-smoke gates. See [policy and setup](../discovery/README.md#v27-index-first-ai-search).

## V2.6.6 — 20 December 2026

- Review all 49 deployed HTTP 403 endpoints, including seven supplementary URLs. Preserve all primary URLs and the 45-group census.
- Select an active freshly matched source per record, prefer facility-specific evidence and independent network fallback where applicable. Display source expiry, scope and domain distinction; stale or denied evidence cannot silently inflate rolling coverage.
- Prioritise due facility-level alternate checks in the bounded Wednesday/Friday recovery runner. New evidence rules require actual matching reads before activation. See [403 review](../research/v2.6.6/README.md).

## V2.6.5 — 20 December 2026

- Add bounded source recovery on Wednesday and Friday and on explicit recovery release. First check previously pending endpoints and retry eligible non-denial failures, with individual timestamps and origin/robots holds.
- Retain all 242 primary URL identities; add six independent supplementary contracts for existing records, with no Fab promotion. Separate newly requested URLs, held URLs and retained observations.
- See [recovery review](../research/v2.6.5/README.md).

## V2.6.4 — 20 December 2026

- Add 32 public financing/project sources and migrate seven existing feeds to funding-specific discovery; distinguish dynamic portals from readable award/project listings.
- Rotate bounded same-origin portfolio detail links and explicitly linked numeric listing pages; retain attempted detail history, merge unambiguous award IDs and keep corroborating links.
- Distinguish debt facilities, grant awards, equity rounds and planned projects from operational fabrication. Apply independent documentary rules for SQC, Diraq and Syenta, without counting another Fab or summing co-investments.
- Add a third weekly discovery rotation without changing the weekly known-facility monitor. Census remains 45 groups / 95 records. See [funding review](../research/v2.6.4/README.md).

## V2.6.3 — 20 December 2026

- Reconcile named S3B roadmap infrastructure against official sources: 95 directory records, still 45 physical fab groups (19 general, 26 specialised).
- Add three related test/integration labs, a UTS shared-facility record, and one uncommissioned photonic-chip manufacturing project; no automatic Fab promotion.
- Register 11 additional official discovery sources, policy/body-change watches and 10 monitoring contracts (new endpoints pending first bot reading). Fix candidate starvation by applying retry eligibility before the request limit; add directory-listing discovery.
- Remove the remaining comparison link from generated facility pages. See [roadmap evidence review](../research/v2.6.3/README.md).

## V2.6.2 — 20 December 2026

- Remove facility comparison, including the card controls, selections, modal/table, difference filter, dedicated CSV, URL state and unused styles. Old comparison URLs discard obsolete parameters while retaining supported filters and record links.
- Remove redundant standalone copy-link controls and repeated hub shortcut in record dialogs. Search URLs and permanent facility pages remain shareable via the browser. Resources remains the sole auxiliary navigation and stays below the expanded map.
- Retain Fab census, maps, filter-based exports and all source evidence, discovery/monitoring data and bot behaviour. No census or source data changes.
- Replace comparison tests with legacy URL, control removal, record navigation and responsive-menu regressions.

## V2.6.1 — 20 December 2026

- Targeted census and monitoring coverage review; one additional specialised, shared-instrument printing operation counted once. Preserve all original failed URLs.
- Independently reviewed evidence rules; discovery rotates twice weekly with bounded request budgets.
- Consolidated explorer links in Resources, corrected release-asset versioning and added mobile count regression checks.
- See [V2.6.1 evidence dossier](../research/v2.6.1/README.md) for individual decisions, endpoint checks and outstanding limitations.

## V2.6.0 — 20 December 2026

- Dedicated physical Fab registry, stable group IDs, per-record evidence decisions and group-level exports/pages.
- Fab-first default explorer with explicit Other, Projects and All scopes; legacy shared filter URLs remain usable.
- Independent, bounded official-source discovery with a persistent queue, site/sector coverage, duplicate hints, access holds and no automatic promotion.
- Single GitHub bot issue integrates the discovery queue; existing monitoring and maintenance evidence retained.
- Freeze prior census/source repair artifacts; regression tests permit growth without rewriting history.



Released versions and candidate checkpoints. Counts describe directory rows unless explicitly qualified as fab groups.

## V2.5.3 — licensing notice (20 December 2026)

- Adopt MITNC-1.0 for project-owned original material; retain bundled Leaflet's BSD 2-Clause license and third-party rights.
- Publish the license, third-party notices and a scoped crawler-reservation example. Project-path robots.txt is not the GitHub Pages host-root policy. No changes to census, data, monitoring or Bot.

## V2.5.3 — 19 December 2026

- Prioritised facility and per-primary-URL maintenance ledger, rotating discovery, bounded public HTML/sitemap checks and official news leads.
- Same-origin candidate evidence checks, source migration proposals, persistent host holds and one idempotent bot-owned review issue.
- Additional independently reviewed named-facility and documentary source rules; no curated record, group count, equipment or logo edits.
- Verified release: 204 contracts, 55 facility-specific, 11 project-specific, 23 documentary-only, 0 unverified; 36/44 counted representatives with facility-specific evidence.
- [Release dossier](../research/v2.5.3/README.md) and [maintenance method](../maintenance/README.md).

## V2.5.2 — 19 December 2026

- 182 evidence contracts for all 89 records: 52 facility-specific, 11 project-specific, 23 documentary-only, 3 unverified. 165/223 primary and 28/42 supplementary URLs readable.
- Respectful bounded retry policy, PDF OCR, supplementary checks and generated review queue.
- New monitoring page/CSV/JSON and consistency gate; candidate and production checks before publishing.
- No changes to the 44 provisional fab groups, existing facility IDs, curated specifications or logos.

See [release verification](../research/v2.5.2/README.md).

## V2.5.1 — 19 December 2026

Developed on `v2.5.1-source-repair`. [Source repair dossier](../research/v2.5.1/README.md) preserves the 55 original failures and all dispositions; nine links are migrated/replaced. Adds a public source verification page and downloadable evidence, while keeping independent review separate from the automated monitoring results.

- Replaced Halocell obsolete news links, redundant QUT repository citation, weak La Trobe contact, conflicting Victorian press URL, canonical Deakin redirect and legacy Adelaide document/maps.
- Cross-checked Lindfield property transfer, UWA Helios instrument, Finisar manufacturing, QCIP scope and ARC 3D nanofabrication grant. Qualified unconfirmed historical tools, exact rooms and project location.
- Addressed two brand-key mismatches and added seven reviewed operator/parent marks.
- Release re-check: 170/223 primary sources readable (53 incomplete), compared with 164/219 (55 incomplete). No previously readable URL regressed; retained original access limitations remain transparent.
- All permanent facility IDs, stages and census count group classifications preserved (89 records; 44 provisional fab groups).

## V2.5 — 19 December 2026

Release developed on `v2.5-national-fab-census`; the [verification directory](../research/v2.5/verification/) pins candidate checks and audit evidence.

- Batch 01: review of 78 V2.4 rows; six new directory entries; 84 total rows and 38 provisionally documented fab groups; first-pass 38-university roster.
- Batch 02: CSIRO Lindfield and La Trobe Atom-Scale Laboratory added; QUT CARF reclassified on device-fabrication evidence, with no second QUT lab counted. 86 directory entries and 41 provisional fab groups. Halocell supplier evidence added. Additional candidate/exclusion cases recorded.
- Batch 03: add Neo-Bionica, Innofocus and Adelaide LPPDL; record 16 identity checks and eight-jurisdiction industry/government coverage. 89 directory rows, 44 provisional fab groups (10 commercial, 2 government, 32 university-related); 57 follow-up decisions.
- Pin references for all eleven additions, with site/campus/contact/area precision kept separate from address precision.
- New census page and exports, permanent ID-based classification, conservative duplicate handling and a generated summary.
- Documentation separated into durable methodology, version-indexed research evidence, batch narratives and pinned verification. No redesign or broader supply-chain inventory.

See [the release dossier](../research/v2.5/README.md) and [live generated count input](../research/v2.5/summary.json). The census is incomplete; the group count is not Australia's total operating fabs.

## V2.4 — released, 19 December 2026

Release baseline commit `c5950840d6e3ad7e5d1a6b63d76538b1dae0820d`.

- 78 directory rows (67 existing, 11 project); 22 ANFF institutional memberships.
- 279 equipment inventory entries, 111 individually cited technical specifications across 51 existing records.
- Evidence ledger, source checks, reconciled project states and map scrolling: Ctrl/⌘ + wheel in normal view, wheel alone in expanded view.
- [Release research archive](../research/v2.4/README.md); comparison to V2.3 in its change summary.
