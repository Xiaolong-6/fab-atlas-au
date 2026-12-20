# V2.8 core review and evidence

Baseline: [deployed V2.7.0](https://github.com/Xiaolong-6/fab-atlas-au/commit/256800e98b9d4d39a2dc38892d27bb9ab3586182). [Frozen counts and byte hashes](baseline.json). Original facility data and physical group registry match byte-for-byte, with paths moved only.

| Review finding | V2.8 resolution |
| --- | --- |
| Release vs schema version lock | Validate schema major and one-to-one census IDs; separately generated version and README metadata. |
| Duplicate data and missing city mapping | Canonical geography JSON, validated in tests and loader; facility/census/monitoring remain independent truth domains. |
| Duplicate financing stories / company-only merge | Reviewed financing event ledger, unique award-ID clusters, explicit source associations, no speculative totals. |
| Index hallucination / 403 | Exact contract anchor matches on registered inaccessible URLs; clearly index-only and dated, no bypass and no direct count. |
| Heavy startup and injection risks | Compact source snapshot, lazy full audit, shared escaping, safe URLs for audit source links. |
| URL history and slow search refresh | Frame-batched rendering, single map navigation history update, URLSearchParams compatibility. |
| Release and testing | Separate PR CI, candidate live smoke, full browser-width matrix, release gate. |
| Crawler rules and external tiles | No host-level exclusion claim; preserve license and current OSM attribution. Provider changes and DOI deferred. |
| Archive growth | Bounded rolling audit, Git history preserved; no irreversible rewrite or external storage change. |

[Live candidate index check](index-smoke.json) matched two of three currently documentary-only groups, UTAS ACROSS and Monash AMB. Those are indexed snippets, not direct HTTP reads. The direct monitor remains 42/45 at the baseline snapshot. The CSIRO group did not yield an exact matching inaccessible contract in this test. Original 403 results are retained. The candidate smoke used three provider credits separate from production reservations.

First browser matrix caught an asynchronous search result regression in the test's immediate assertion; wait for the actual rendered result count and rerun before release. See the [original candidate checks](https://github.com/Xiaolong-6/fab-atlas-au/actions/runs/50598093749) and [successful live smoke](https://github.com/Xiaolong-6/fab-atlas-au/actions/runs/50598093719).
