# Funding-led discovery review · V2.6.4

Reviewed 20 December 2026 against the published V2.6.3 census. **45 physical Fab groups, 95 directory records; neither count changed.** This is a targeted, public-source review, not a complete capital-market dataset or a new definition of Fab.

## Source and event coverage

- [Discovery registry](../../discovery/registry.json): 107 sources, including 39 finance-specialised sources (32 new URLs; seven existing sources migrated). Government award registries, ARC LIEF/results, AEA, NRFC, state manufacturing programmes, AIP plans, ARENA, VC portfolios, ASX disclosures, EFA and CEFC. The old Breakthrough Victoria announcement remains historical; Innovation Victoria is the active news entry.
- [Reviewed financing records](funding-review.json): independently read primary announcements. A round total, a named investor contribution and a cumulative amount are **not additive**. Syenta's $37m Series A includes NRFC's $10.1m. SQC's initial $20m and later $40m are two separate tranches; do not enter $60m as a third event. BluGlass's financing facility is debt, not a fabrication building.
- [Added monitoring contracts](added-contracts.json): four independent documentary rules for SQC, Diraq and Syenta, not operational-status evidence. Four newly registered URLs are pending actual bot readings; earlier readings/timestamps and past decisions retained with the V2.6.3 reconciliation utility.
- Advanced Navigation's NRFC corporate investment is not proof of chip-fab CAPEX. Quantum Brilliance already has an existing group. Morse Micro does not become an Australian physical Fab on a chip scale-up announcement. Tindo module assembly and ANU tandem R&D are not extra Fabs. An IP Group portfolio check also surfaced Forge Photonics: its operator describes system-level fibre optic gyroscopes using standard telecom components, not domestic wafer fabrication ([operator](https://forgephotonics.com/about-us/)); no addition.
- Queensland Semiconductor Initiative's AIP plan and AMRF Bradfield are already in the directory. Future plans, finance announcements and capital raising do not independently establish a new physical site or commissioning.

## Automation

Funding leads are handled in the existing discovery queue and bot issue, with a topic gate separate from physical evidence. A public listing may have opaque recipient names; configured same-origin detail paths are rotated even if the link itself lacks fabrication keywords. Irrelevant attempted links are remembered separately. Registered listing pages with public numeric pagination can follow **one** link-discovered next/older page per seed visit, maintaining a frontier and page history. This does not allow arbitrary queries, searches, redirects or cross-origin link following. Origins remain subject to robots, backoff, request and runtime budgets. Portal checks explicitly label the underlying data unverified (GrantConnect inaccessible in manual retrieval; ARC/ASX dynamic results not yet fully automated). The source list is not proof of read success.

Automatic deduplication uses an explicit unique government award identifier or a canonical detail URL, and source-scoped exact listing fragments (even if the row moves to another page). Independent sources are retained for matching award IDs. Co-investment reports without an unambiguous common ID cannot safely be merged by name, amount, or timing alone; they remain review leads, **not an event count**. Confirmed event-level decisions live in the review ledger; no capital totals are calculated. The curated aliases only suggest facility overlap, not physical identity.

Discovery passes run Sunday, Wednesday, Friday UTC, with the original weekly facilities audit on Sunday. The source check ceiling increases from 24 to 32 per pass, 96 to 112 requests and 240 to 300 seconds, unchanged per-origin bounds. Large registries will need multiple rotations; no promise of weekly all-source scans. The IP Group dated news page needs a year rollover review; its evergreen portfolio remains monitored.

## Outstanding limitations

- Public web-index evidence was manually checked but new endpoints have not yet been read by GitHub's scheduled crawler. Access denials and dynamic portals remain explicit gaps.
- GrantConnect, ARC RMS/Data Portal and ASX interactive lists are not full data integrations. No private accounts, circumvention or speculative API calls.
- Funding leads are candidates for manual scope, use-of-proceeds, location and identity review, not confirmed fabrication projects.
