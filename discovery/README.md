# Automatic Fab discovery

Separate from monitoring known facilities. The versioned source registry covers public federal/state, ANFF/network, university and commercial operator sources. It includes both recurring directories/news and specific grant/announcement pages; not all are continuous feeds. Registration is not successful retrieval or evidence that all sites are covered. An eligible source considered under a host or robots hold may have no actual page request; the dashboard distinguishes readable sources, considered sources and the HTTP request count.

Each Sunday, Wednesday and Friday run rotates oldest eligible sources by sector, checking at most 32 seeds, two detail links per seed, two grant text fragments per listing, 112 requests, six per origin (including maintenance's actual requests), and 300 seconds. News is normally eligible after seven days; other sources after 21 days. Robots restrictions, timeouts, origin boundaries and shared access holds are respected. The original direct-source rotation does not crawl the general web or run paid search APIs; neither it nor the optional index-first search bypasses access restrictions or automatically adds records. See `policy.json` for operative parameters.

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

## V2.7 index-first AI search

`ai_search.py` adds a **separate, unverified search-candidate queue** to the
existing discovery page. It uses Tavily's documented search endpoint to
discover indexed public pages, rather than requesting every target URL. A
result is NOT an HTTP observation, commissioning confirmation, new Fab,
validated funding event or substitute for a blocked evidence contract.

- Every one of the 45 existing representative IDs receives two rotating
  queries (facility/operation/update and funding). The national catalog also
  covers regions, federal/state awards, private capital, debt and procurement.
  Oldest eligible queries first, prioritising existing facility evidence gaps
  among equal-age queries. Gap-specific searches exclude domains with denied primary endpoints, seeking independent sources rather than cached duplicates. Targeted results must contain facility/operator identity, and funding leads must have nearby financing-event and physical device-sector signals; generic quantum software, investor conferences and video/social posts are omitted. At three scheduled runs per week, 36 queries per run
  covers the 109-query catalog during ordinary weeks, subject to API failures
  and quota.
- Only basic searches, at most 36 attempts per UTC day and 800 per month.
  An attempted request reserves credit before sending; errors stop the pass,
  no paid retries or alternative paid models. A monthly local budget is a
  safeguard, not a provider billing guarantee; use the free plan without
  pay-as-you-go and account for other applications sharing the key.
- Tavily result excerpts are treated as untrusted index text; only metadata,
  scope signals, snippet digest, exact source URL and possible overlap hints
  are stored. No article bodies or generated descriptions are published.
  Duplicate URLs (including tracking parameters) merge query provenance.
  URLs already registered by the monitoring system or ordinary discovery
  queue are excluded. Explicit award IDs are hints, not consolidated funding
  totals; multiple articles on the same funding round are not unique events.
- Optional OpenRouter classification discovers explicit `:free` chat models
  from the live catalog and rejects any missing or nonzero prompt/completion
  price or other advertised charge. Every request pins a single validated free
  model and a zero provider price cap. Every accepted label requires zero
  reported cost, the requested model, a known ID, allowed label and exact
  copied quotation. No tools, outside facts or model-generated URLs.
  Health-based ranking uses recent valid response rate and latency, with
  retry cooldowns for failed models. Up to eight reserved requests per
  session, across small batches and distinct model fallbacks. An auth,
  unexpected model or unconfirmed cost failure halts the session. No paid fallback.
- `ai-state.json` holds query history, quota reservations and pending candidate
  metadata. Add explicit human dispositions by candidate ID in
  `ai-dispositions.json` (decision, reviewedAt, rationale) to retire a
  duplicate or reviewed lead. When a researcher approves a source, add a
  reviewed exact-source contract in monitoring; direct verification is still
  necessary for the 45-group monitor. No code modifies census or facility
  records. Pending observations are retained in the archived operational state.

### Setup and test before activation

1. Create a free key at https://app.tavily.com/ (Researcher, no card, no PAYG).
2. In https://github.com/Xiaolong-6/fab-atlas-au/settings/secrets/actions
   add repository secret `TAVILY_API_KEY`. Optional:
   https://openrouter.ai/keys → `OPENROUTER_API_KEY` (free models only).
   Never paste keys in commits, public issues, console logs or chats.
3. Candidate branch `v2.8-core`: test-only actions run on every push.
   An explicitly marked `[ai-search-live]` push runs a read-only smoke job
   (at most three credits, three known-gap index queries), preserves
   the separate candidate artifact and fails if real requests fail. It does
   not deploy pages, alter published data, or write the audit.
4. Only after a successful live smoke test, review the actual candidates and
   release as usual. A configured Tavily key enables scheduled live runs; set the Actions
   repository variable `FAB_AI_SEARCH_ENABLED=false` to pause all API
   discovery. Missing secrets skip production searches without modifying AI state. Production
   direct-source monitor and discovery remain operational regardless of API
   health. The provider may return stale or incomplete indexed content.

Local commands: `python3 -B -m discovery.ai_search --max-queries 3` (dry run,
no request), `python3 -B -m discovery.ai_search --verify` (state validation),
`python3 -B -m unittest` (offline transport/limits/dedup/triage tests).
Real API requests require explicit `--live` and credentials in the
environment. Live API run results are recorded separately from direct observations.

Official docs: https://docs.tavily.com/documentation/api-reference/endpoint/search,
https://docs.tavily.com/documentation/api-credits,
https://openrouter.ai/collections/free-models.

## V2.8 funding reconciliation and fallback

`reviewed-events.json` extends the immutable V2.6.4 reviewed event ledger. The public funding-events.json projection merges these records with direct and index source observations. A printed unique official award ID groups pending source observations across channels; valid reviewed event-specific associations link sources to an existing event. Unknown identity stays unresolved. No recipient-only, headline-similarity, portfolio-URL or amount-only event merge. Multiple awards, included investor contributions, and project total vs grant remain distinct. A model hint is not a reviewed association.

The three known monitoring gaps receive an additional index lookup aimed at already registered, inaccessible sources. Each indexed observation must match existing contract anchor groups and records its actual index discovery timestamp and digest. Indexed fallback is explicitly separate from direct monitoring and is never counted as a readable URL, current direct evidence or a new Fab. Independent domain discovery remains in the normal rotation.

Use `python3 -B -m discovery.events` to validate/reconcile and `python3 -B -m discovery.ai_search --reconcile` to apply dispositions without credits. The current review also rejects seven noisy V2.7 links; original review IDs remain in the disposition ledger.

### V2.9 observation identity

The canonical URL identifies a source, not a financing event. AI observations use source URL plus explicit single award ID, otherwise a snippet digest; direct non-ID detail observations distinguish headlines. Multiple observations from a shared portal remain separate provisional clusters unless explicit award identifiers or reviewed event-specific associations justify reconciliation. Historical legacy IDs are retained for existing review decisions. Search excerpts and model labels are not confirmation, and no pending observation is discarded simply because a queue length threshold is reached.

### V2.9.2 exclusion and uncertainty revalidation

`review-watch.json` contains named manual cases, exact approved primary/alternate/context endpoints, historical aliases, lifecycle questions, identity anchors, rationale, related record IDs and explicit reviewed change IDs. `revalidation.py` combines these with every non-representative existing census record (including shared members; projects remain in their existing monitoring lane). The watch includes historical omissions, not new census records.

On each scheduled run, at most eight oldest-due targets, three endpoints per target, 36 actual requests, six per origin shared with other discovery/repair lanes, 220 seconds. Nine priority cases are due after seven days; other exclusions after 21–42 days. Held and unmatched endpoints stay visible; alternatives are exact reviewed sources, never proxy or robot bypass. A context-only match cannot become an active alternative. Direct source anchor matches prove only that reviewed text is present, not that a Fab is operational. Known source first reads establish a baseline; repeat content does not reopen a case. New scoped changes or new matching indexed URLs are stored with timestamps and digests, not page bodies. Human review closes a specific change by adding its ID to `reviewedChanges`; the prior record remains in the archived state.

Up to four of the existing 36 basic index queries per run are reserved for due revalidation targets (two priority slots where available). Existing core queries remain in rotation, usually taking four rather than three runs to cover, and no new provider/API cost is introduced. Indexed excerpts are not direct readings, even on an already reviewed URL. No index URL is automatically adopted as an approved source. The direct and index ledgers share the same target IDs; the public review projection and maintenance Issue count a pending target only once. The existing operational archive retains both ledgers; no new parallel history branch is required.

Commands: `python3 -B -m discovery.revalidation --verify`, `python3 -B -m discovery.revalidation --live`; `--live --release` forces all twelve manually reviewed release cases (up to 60 requests, 250 seconds, still six per origin) for independent actual release acceptance. `--export` generates the public revalidation projection. Failed live release acceptance stops deployment. See [V2.9.2 evidence dossier](../research/v2.9.2/README.md).

### V3.0 quality and financing
National discovery requires a named physical processing context near a change cue; targeted facility repair remains distinct. At least one-third of local slots in a full rotation go to due financing queries; the original shared cap is unchanged. Individual announcement headline identity is used only on specific non-listing URLs; repeated excerpts retain prior digest and ID history. Exact article/title cross-channel clustering is provisional, award IDs remain the strongest automatic hint. Portfolio context remains archived and is excluded from pending financing event clusters. The added portals are not claimed as full dataset reads. Real candidate API acceptance requires successful searches and at least one actual zero-cost classification; a quota-held job fails closed.
