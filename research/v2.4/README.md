# V2.4 evidence review · 19 December 2026

This release covers 67 operating facilities and services, 22 ANFF institutional memberships and 11 projects. Memberships overlap facility records. The review considered local fabrication, optical and electrical testing, tool details, access and project maturity using public sources. Pages can be cached. No operator was contacted.

| Measure | V2.3 | V2.4 |
| --- | ---: | ---: |
| Inventory entries | 234 | 279 |
| Cited technical entries | 41 | 111 |
| Facilities with cited entries | 23 | 51 |
| Without a publishable specification | 44 | 16 |
| Existing facility coverage | 34.3% | 76.1% |

All 44 initial gaps were investigated. 28 gained one or more entries. Entries can be model and function pairs, rooms, measurement examples or process limits. The figures do not represent unique physical machines or guaranteed performance.

## Review and limitations

- [Scope and sources by facility](facility-evidence.json) and [technical records](../../facilities.json) are joined by permanent facility and specification IDs.
- [Hub review](hub-review.json) groups node and institution. The original [priority subset](p0-evidence.json) is a projection for review. The [project review](project-review.json) records 9 evidenced stages and 2 partial reviews. A verified project stage conveys no equipment availability.
- Verified means that the listed evidence supports the bounded claim. Partial covers shared, location-limited or indexed evidence. Conflicting records retain both published figures. Historical evidence is dated and excluded from present-day parameter matching. Unpublished means no sufficiently specific public specification was found in the material reviewed. No review establishes present uptime or access to all tools.
- For CMM use the Raith instrument page for configuration and the September news for automation. Confirm beam current against the general university page. CMM and NAPF share infrastructure. ANFF-Q St Lucia, COPE, Long Pocket and Griffith are not interchangeable. The two references to B1500A analysis warrant location confirmation.
- The MCN overview and detailed EBL text differ. The directory uses the more conservative figure and displays both. Curtin identifies the LYRA3 GM as the combined system. Imaging resolution is kept separate from fabrication feature size.
- Silex has entered commissioning. Its June construction release and December ASX update support different milestones. For Halocell, the operator news index confirms a grant. The archived account of the upgrade and the cleanroom scope of Syenta remain qualified. No tender, funding decision or proposed opening is counted as operations.

## Sources and reproduction

The [hosted check](https://github.com/Xiaolong-6/fab-atlas-au/actions/runs/50464391158) checked 171 directory sources, including eight successful ANFF Queensland readings. 139 were readable. Of the 32 other links, independent web review retrieved 27 page bodies, located 4 indexed listings and identified one redirect. Automated failures remain visible. [Earlier local blockage](source-audit-blocked.json) describes the initial environment only.

The [baseline](baseline.json) is built from three pinned Git blobs. Run `python3 research/v2.4/generate-baseline.py --verify-baseline` with history and tags to compare the original contents and rebuild derived registers. Running without the flag on an existing baseline needs no network. Edit primary evidence first. Reconcile the corresponding priority subset if the scope changes. Existing statuses come from evidence.

[Current status](current-status.json), [changes](change-summary.json), [facility roster](facility-review.json), [source register](source-register.json) and [follow-up](unresolved.json) are release snapshots. Separate pin and address references are outside the automated set unless also listed as sources. The site reads the newest run from [audit.json](../../audit.json). Future weekly readings may differ.

See [maintenance instructions](../../docs/MAINTENANCE.md) for reproduction and release checks.
