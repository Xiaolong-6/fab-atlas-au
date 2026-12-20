# Automatic Fab discovery

Separate from monitoring known facilities. The versioned source registry covers public federal/state, ANFF/network, university and commercial operator sources. It includes both recurring directories/news and specific grant/announcement pages; not all are continuous feeds. Registration is not successful retrieval or evidence that all sites are covered. An eligible source considered under a host or robots hold may have no actual page request; the dashboard distinguishes readable sources, considered sources and the HTTP request count.

Each Sunday, Wednesday and Friday run rotates oldest eligible sources by sector, checking at most 32 seeds, two detail links per seed, two grant text fragments per listing, 112 requests, six per origin (including maintenance's actual requests), and 300 seconds. News is normally eligible after seven days; other sources after 21 days. Robots restrictions, timeouts, origin boundaries and shared access holds are respected. It does not crawl the general web, bypass access restrictions, run paid search APIs, or automatically add records. See `policy.json` for operative parameters.

- `registry.json`: reviewed seed URLs, organisations, sector, region and scheduling.
- `engine.py`: candidate extraction from public links and short grant fragments, lexical scope checks, broader headline cues for micro/nano research and semiconductor infrastructure, possible duplicate hints. A readable body with Australian, fabrication and site terms is a candidate, not verification of local independent device fabrication.
- `state.json`: last run, source history, bounded candidate history, request and hold evidence.
- `dispositions.json`: explicit human decisions with lead ID, reviewedAt, rationale and groupId for duplicate/acceptance. A separate curated edit is required to add or change a Fab.
- `verify.py`: validation, constraints and no implicit promotion.
- `page.mjs`: public dashboard and exported queue.

Run `python3 -B -m discovery` for a live scan and `python3 -B -m discovery.verify` to validate it. Offline mode is for tests only; it is labelled and never claims live reads. Unreadable/uncrawled sources remain visible. Review new sources and stale source results periodically; add evidence-linked seed sources via a registry commit. The bot links the queue in its single maintenance issue. See [census review](../census/README.md).

V2.6.1 adds a Wednesday discovery-only rotation. It preserves the most recent Sunday facility audit rather than treating a no-due check as a fresh audit. On the same UTC day, candidate discovery passes share origin request budgets with the preceding maintenance and discovery pass; subsequent days rotate eligible sources normally.


### Roadmap coverage (V2.6.3)

The official source registry includes S3B implementation, network case studies, UTS, Macquarie, UOW, COMBS and industry sources. Directory fragments can surface a candidate even when no detail link exists; they require independent physical site evidence. Watch seeds fingerprint normalized readable page text and create an initial or changed-page review lead, never a body-supported Fab candidate. An unchanged watch does not create another lead. Retry eligibility is applied before the detail-request quota; budget-skipped candidates are not treated as checked. Existing host policies and human census decisions remain authoritative. Offline reconciliation retains the prior source-check snapshot and request accounting.


### Funding-led discovery (V2.6.4)

The funding source kind has a narrower device/semiconductor/photonics topic gate, separately labelled funding leads and explicit portal gaps. It never labels a finance lead body-supported physical Fab evidence. Source-specific same-origin detail path prefixes allow rotating even opaque company names; attempted links including unrelated portfolios are retained in a bounded history. A listing may opt into link-discovered numeric `page=N` pagination on its exact registered path (one extra page per visit and no arbitrary query). Award/project IDs merge a lead across reporting sources, preserving provenance. URL identity and source-scoped exact snippets deduplicate repeated listings; no speculative cross-source round match or capital aggregation. Physical facility group identity remains in the census registry.

See [funding review](../research/v2.6.4/README.md). Wednesday and Friday run discovery alone; Sunday remains the weekly facility monitor plus discovery. Actual coverage depends on the crawl limits and source permissions.
