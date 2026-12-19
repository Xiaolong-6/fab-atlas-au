# V2.5.1 — source repair and evidence integrity

Review date: **19 December 2026**. Baseline: V2.5 release commit `efeca6a8fe80f1db991d1d3f893cd0abbf0d4c12`; original automated run `2026-12-19T13:15:09+00:00` (164/219 readable, 55 incomplete). This is a source-integrity patch, not a second discovery census.

[National census](../../docs/CENSUS.md) · [Data dictionary](../../docs/DATA.md) · [Changelog](../../docs/CHANGELOG.md) · [V2.5 release dossier](../v2.5/README.md)

## Directory and reproducibility

| File | Purpose |
| --- | --- |
| [baseline.json](baseline.json) | Immutable exact 219 per-URL automated results, including the 55 failures. Cross-reference the V2.5 [hosted audit](../v2.5/verification/03-hosted-audit.json). |
| [source-review.json](source-review.json) | Exactly one individually reviewed record for every original incomplete check. Includes original URL/outcome, affected IDs, reading method, concise evidence, alternatives, disposition and count impact. |
| [source-migrations.json](source-migrations.json) | Exact old URL → replacement links used in current facility data and generated census evidence; archived URLs remain in historical dossiers. |
| [census-overlay.json](census-overlay.json) | Rationale and added evidence only, applied over the V2.5 census input by `build.mjs`. No count/classification changes. |
| [facility-review.json](facility-review.json) | Per-facility impact: 40 original affected directory entries plus the linked Halocell line upgrade. |
| [summary.json](summary.json) | Aggregate source dispositions and remaining specific uncertainties. |
| [verification/](verification/) | Candidate checks, fresh automated audit and brand-asset review. |

## Method

1. Freeze the 55 original failures by URL (not by hostname or title). The baseline comprises 40 HTTP 403, six HTTP/2 errors, one timeout, one URL error, two possible 404, three HTTP 404, one non-PDF response, and one access challenge.
2. Open each original public URL through independent web retrieval; inspect relevant capabilities, location, publication or project context. Where the source is inaccessible, use public official indexed documents or independent primary evidence. The indexed version can lag the actual site; an index-only observation never becomes a successful automated HTTP check.
3. For stale, redirected, irrelevant or redundant inaccessible citations, replace exact active references and preserve the original in this ledger. A new source supports only its stated claim. A successful response from an unrelated landing page is not a repaired document.
4. Review the affected facility and identity group; keep processing, packaging, measurement and planned projects distinct. No operator was contacted. This does not establish present machine availability or exhaustive coverage.
5. Check every active migration, URL and evidence overlay; compare original and new counts and run the automated reader again. The latest automated total and the independent review are separate. Do not silently drop inaccessible evidence just to improve the pass rate.

## Outcomes

Original URL retrieval: 42 returned document text (including older snapshots; two subsequently failed when reopened), two returned branded not-found pages, two returned redirects, eight were inaccessible, and one returned an access challenge. Of 55, 39 are retained with relevant original body evidence; seven are retained with alternate, indexed or context-only evidence; nine are replaced. All 55 decisions are documented; this does not assert 55 original links are live or that every underlying detail is resolved. Active primary citations increase from 219 to 223 unique URLs: nine retired and thirteen added or promoted from previously separate address sources. This is citation maintenance, not a count increase in fabs.

Key corrections:

- Halocell: replace two dead operator announcements with the federal grant-recipient register and direct infinityPV supplier case study. Grant targets are not current production results.
- CSIRO Lindfield: FY2024–25 financial statements corroborate the site's 1 July 2025 property transfer. Recent nanobridge publication is indexed only; affiliation is not room-level proof. Existing MCN and current CSIRO sources corroborate the operation.
- Monash AMB: operator specifically identifies PC2 microfabrication room 3101b and its PDMS/paper device processes. It remains distinct from the PV research lab.
- La Trobe: current department page explicitly documents the Atom-Scale Lab and MBE/hydrogen-plasma systems; a general research support contact is replaced by the campus contact, without claiming the lab room.
- QCIP: indexed government text and operator evidence identify each relevant Queensland facility. Q-APP is packaging, QPDC and Cryo Lab are measurements, NAPF uses shared CMM infrastructure, and QMF is a fabrication operation. The sixth QCIP facility (NQCT) is a testbed, not a new fab.
- Quantum Diamond Foundry: replace the conflicting Premier link with state department and state investment body announcements; downgrade exact unit address to Notting Hill/Co-Labs.
- ARC 3D Nanofabrication: identify UTS as the administering organisation for LE260100016, ANU as a partner. Canberra is the ANU participant index, not a verified installation site. An equipment register flag is not an independent commissioned fab.
- UWA FIB: indexed exact model and room retained at Indexed level; live CMCA instrument list confirms only the FEI Helios instrument family.
- Silanna picoFAB: historical 2019 PDF is no longer retrievable as PDF. Preserve historical indexed evidence and national roadmap, remove unconfirmed present chamber/model claim; conservative shared group unchanged.
- Adelaide University laser laboratories: replacement current Mawson Lakes map visually checked; it cannot establish the lab's current Building Q assignment. Show campus-level location and current waveguide fabrication evidence, not the lost floorplan or room.
- Finisar: government-filed company statement corroborates Rosebery wavelength-management manufacturing; no evidence of local front-end manufacturing.

V2.5 counts are unchanged: **89 directory records (78 existing, 11 project), 44 provisionally documented fab groups (19 semiconductor/general, 25 specialised).** Counts are facility groups, not physical cleanrooms. No source was promoted to a new counted operation merely because a link became readable.

The public [source verification page](https://xiaolong-6.github.io/fab-atlas-au/sources/) and CSV/JSON are generated from the ledger. The [census](https://xiaolong-6.github.io/fab-atlas-au/census/) links to it. Earlier review files and automated run history are preserved.

## Organisation marks

[Brand review](verification/brand-review.json): reused the existing HC and MU keys for the new Halocell and Monash records and added seven missing operator/parent-domain marks (WearOptimo, Modular Photonics, Hendon, Neo-Bionica, Innofocus, Finisar/Coherent and the National Measurement Institute's host department). Four were retrieved from official site origins; three are visually inspected public domain-favicon cache results. The QSi hosting icon remains intentionally excluded. These marks identify organisations, not necessarily facility-specific logos.

## Hosted re-check

[Fresh automated audit](verification/hosted-audit.json) · [Browser checks](verification/browser-checks.json). The GitHub workflow checked 223 active unique URLs on 19 December at 13:32 UTC: **170 readable, 53 incomplete**. All 164 formerly readable URLs remain readable. Nine original failures were retired with documented replacement evidence; the other 46 still have automated access/parser failures, and seven new primary sources are not automatically readable (including the visually inspected current campus map with no extractable text). Six of thirteen newly monitored sources are readable. The manual review is not an increase to the automated pass total. The exact full run is in the root `audit.json`, with previous runs retained. A revised source URL and independently corroborated evidence do not guarantee automated access.
