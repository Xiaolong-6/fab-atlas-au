# Batch 02 — Resolve candidate fab sites and source gaps

Reviewed 19 December 2026. Previous checkpoint: `1e53c45ed0877740ac10638c7d98799c61e424cc`.

## Count changes

| Stable ID | Decision | Evidence and remaining limit |
|---|---|---|
| `csiro-lindfield-superconducting-microfabrication` | Add; semiconductor/general group | [MCN partner lists local superconducting microfabrication cleanroom](https://nanomelbourne.com/about-us/governance-and-network/csiro/). [September 2026 publication](https://pubmed.ncbi.nlm.nih.gov/42660191/) attributes authors to Lindfield and reports fabrication of YBCO nanobridges via thermal scanning probe. [December 2026 CSIRO project](https://research.csiro.au/iphd-opportunities/on-chip-quantum-light-sources/) names current local facilities. These together support a provisional local operation, not a current tool inventory. [Annual report](https://www.csiro.au/-/media/About/AnnualReport/Files/2025-26/26-00132_CORP_REPORT_AnnualReport2025-26_WEB_261015.pdf#page=112) shows property ownership moved to DISR on 1 July 2025; operator/room status and access still to confirm. |
| `la-trobe-atom-scale-laboratory` | Add; semiconductor/general group | [University facility page](https://www.latrobe.edu.au/department-of-mathematical-and-physical-sciences/facilities) explicitly separates Atom-Scale Laboratory and CMSS and identifies metal/oxide UHV MBE, microwave hydrogen plasma and diamond device fabrication. [Current grant roster](https://scholars.latrobe.edu.au/cpakes/grants) supports ongoing activity. No room or cleanroom-grade inference. |
| `central-analytical-research-facility` | Existing record: process service → specialised device fab | [2024 publication](https://advanced.onlinelibrary.wiley.com/doi/full/10.1002/admt.202301786) acknowledgements explicitly attribute organic transistor chip fabrication and testing to CARF (search-index text; publisher page direct retrieval blocked). [QUT repository entry](https://eprints.qut.edu.au/254409/) and [research group profile](https://www.qut.edu.au/about/our-people/academic-profiles/sonar.prashant) support the work. Count one local group rather than adding a second QUT lab; dedicated process-room/equipment separation remains open. |

Two directory additions and one classification change. 84 → 86 directory records, 38 → 41 provisionally documented fab groups. No new project or physical map pin. Prior 78 stable IDs retained. QUT's paper is evidence of demonstrated device fabrication, not proof of the present availability of every process to external users.

## Source verification

The first hosted candidate audit on the 84-record checkpoint completed. It returned 134/189 readable direct URLs. 55 direct readings were incomplete. The [compact snapshot](../verification/01-hosted-audit.json) records per-source outcomes for the six new entries. Both Halocell operator news URLs were marked possible 404; the search index returned the news text. Added [infinityPV's supplier case study](https://www.infinitypv.com/case-study/high-quality-perovskite-solar-modules-produced-using-roll-to-roll-coating-technology-at-halocell-energy) describing the functional perovskite module coating work at lab scale and retained the operator's location source. The grant remains a separate project. Modular Photonics and Monash AMB operator pages returned 403 in the automated run; keep indexed evidence and status flagged rather than claiming direct verification.

All prior six responsive widths passed browser tests. Local batch 02 tests and static build passed; latest hosted checks must be verified for the batch 02 commit. Production's `audit.json` and V2.4 historical files remain unchanged.

## Exclusions / unresolved cases

The [follow-up register](../follow-up.json) now documents Archer Materials (local final processing historical; present fab site unconfirmed), Vaxxas (local microarray patch manufacturing but exact microstructure forming location unproven), Reid printed sensors (micro/nanoscale processing unresolved), McMahon Micro (local lithography room unconfirmed), D2D (prototype engineering facility confirmed; microfab tools unknown), Finisar (optical product manufacture, silicon processing unknown) and Syenta (setup, commissioning evidence still required). CSIRO Clayton and Newcastle historical micro-energy cleanroom remain open. None is added merely because its company or programme exists.

## Next verification

Resolve room/tool overlap for provisional counted groups, expand government lab and commercial coverage, reconcile TEQSA roster beyond Universities Australia, and revisit incomplete source checks. The research archive is not a complete national roster; no claims of exhaustive coverage.
