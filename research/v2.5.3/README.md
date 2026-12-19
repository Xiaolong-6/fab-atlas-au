# Fab Atlas V2.5.3 — Automated maintenance and monitored blind spots

V2.5.2 baseline: commit `003c73c4d04a8d5c5db9e82eec3265c2b2e96f51`, 89 records, 44 provisional counted physical Fab groups, 182 rules, 223 primary and 42 supplementary endpoints. 52 facility-specific, 11 project-specific, 23 documentary-only, 3 unverified; 33/44 counted groups with facility-specific evidence. `baseline.json` freezes those actual readings; no source or census count was rewritten merely to improve metrics.

This release prioritises the 11 counted groups with evidence gaps and all 58 incomplete primary endpoints. `source-additions.json` records manually reviewed candidate endpoints and limitations. The target probe runs in a read-only candidate workflow, retains the actual dated same-day V2.5.2 observations, explicitly records attempts at new endpoints and the one prior transient URL with a new rule, and never retries prior access denials. Source additions remain exact independent contracts; historical or institutional identity evidence does not establish a separate physical lab or uptime. The Monash named AMB Lab profile is documentary only, and the original room-specific official sources remain blocked. The picoFAB author affiliation is historical and does not resolve its possible overlap with an existing group. The new Quantum Brilliance operator account requires review of actual on-site production scope versus the partner supply model; the census classification is not automatically changed.

The [maintenance method](../../maintenance/README.md) defines access policy, discovery budgets, issue synchronisation and verification. Real candidate artifacts and exact observed outcomes will be recorded in `verification/` after validation.

## Verified release results

[Read-only candidate workflow 50502197783](https://github.com/Xiaolong-6/fab-atlas-au/actions/runs/50502197783); candidate commit `2f62ed8c15ec80ca44d41f5085628617b6a30f9a`. [Actual hosted readings, discovery outcomes, test metadata and artifact hashes](verification/hosted-release.json). This is a same-day targeted release, not a second comprehensive network audit: 20 targeted endpoint attempts, 264 retained V2.5.2 observations, with exact source dates. No denied URL was manually retried for this release. New reviewed contracts: 22, of which 15 had readable sources and 15 matched the specified rule.

| Metric | V2.5.2 | V2.5.3 release |
|---|---:|---:|
| Facility records | 89 | 89 |
| Evidence contracts | 182 | 204 |
| Facility-specific evidence | 52 | 55 |
| Project-specific evidence | 11 | 11 |
| Documentary evidence only | 23 | 23 |
| Unverified | 3 | 0 |
| Counted Fab representative facility-specific coverage | 33/44 | 36/44 |
| Counted representatives documentary only | 10 | 8 |
| Counted representatives unverified | 1 | 0 |
| Primary readable | 165/223 | 165/223 |
| Supplementary readable | 28/42 | 43/63 |

**Status changes:**

- Quantum Diamond Foundry: documentary → facility
- Norseld Photonics · Thin-film cleanroom: unverified → documentary
- Silanna picoFAB: unverified → documentary
- SQC · Silicon quantum chip manufacturing: documentary → facility
- SunDrive Solar · Pilot production facility: documentary → facility
- Applied Microfluidics and Bioengineering · Microfabrication Lab: unverified → documentary

The [first-pass log](verification/first-pass.json) records 47 bounded HTTP requests, 18 investigations, 3 feed checks, 10 retained candidates and one anchor-matched RMIT proposal. That RMIT proposal was manually reviewed at its official source, narrowed to a documentary-only contract and re-read in the final candidate. The earlier held endpoints' exact retry dates were restored from the first-pass raw artifact; no new observation was invented.

**Actual final-pass automatic discovery:** 38 HTTP requests (including robots and sitemaps), 18 facility investigations, 0 news-listing checks, 18 retained candidates and migration reviews, 5 matched link proposals, 0 unreviewed headline leads. All candidates remain outside canonical evidence. All 58 incomplete primary URLs are tracked, alongside 23 facility evidence gaps, 8 of which are counted representative IDs, and 50 persistent evidence-review items. 8 counted Fab representatives still lack facility-specific evidence: Central Analytical Research Facility, EpiBlu Foundry, Printed Photovoltaics Facility, ACROSS · Microfluidic Chip Fabrication, Renewable Energy Laboratory, Halocell · Perovskite manufacturing, Applied Microfluidics and Bioengineering · Microfabrication Lab, La Trobe · Atom-Scale Laboratory.

[Exact remaining evidence gaps and source queue](verification/coverage-gaps.json). Source access denial and documentary-only evidence are not conclusions of closure or operation. The scope of the physical census is unchanged. The production Issue job is independently checked after deployment and must not edit the curated data set.

Validation: 56 Python unit tests, 10 JavaScript tests, report consistency, generated site and real browser smoke tests at 1440, 1366, 1120, 768, 390 and 360 px.

[Manual source index review](verification/index-review.json) documents the remaining source-limited records separately from successful programmatic evidence.
