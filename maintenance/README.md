# V2.5.3 — Source maintenance bot

## Boundary and priority

The bot is GitHub Actions + Python standard library (the existing audit uses Chrome/PDF tools). It uses no LLM API key, search-engine scraping, CAPTCHA solving, proxy or paid model tokens. It does **not** operate the directory as an autonomous editor: technical facts, facility identities, duplication decisions and commissioning status still require an explicit review. An exact same-origin relocation is already followed by the original reader when permitted; a redirected URL or a newly discovered candidate does not become an approved contract by itself.

Every missing primary endpoint is represented once in `state.json` with its exact original URL, affected IDs, failure, first-seen date and next eligible check. The separate facility task list prioritises the counted physical Fab representatives with no current/rolling evidence, then documentary-only representatives, other coverage gaps and partial primary-source outages. A readable alternate does not suppress tracking of an inaccessible primary. Normal deferred successful reads are not classified as failed endpoints. A source may be technically readable without matching the relevant facility. The V2.5.2 record and group counts are not edited.

## File layout

| File | Responsibility |
|---|---|
| `policy.json` | Explicit budgets and curated official news listings |
| `discovery.py` | Strict HTTPS origin validation, robots policy, bounded public HTML/sitemap reader, candidate anchor checks |
| `state.py` | Stable facility and URL tasks; evidence-preserving proposal generation, persistent discovery history, new-fab headline leads |
| `state.json` | Generated, versioned ledger; current repair tasks, candidates, access holds and last-run request outcomes |
| `verify.py` | Reconcile ledger with the verified audit; proposals cannot count as canonical evidence |
| `issues.py` | One bot-owned GitHub issue; dry-run by default; updates only when meaningful content changes |
| `page.mjs` | Public dashboard and machine-readable report generation |
| `release_probe.py` | One-time read-only V2.5.3 candidate, new reviewed endpoints only; not a scheduled retry override |
| `../test_maintenance.py` | Unit and safety regressions |
| `../.github/workflows/audit.yml` | Weekly audit, discovery, validation, build, Pages deploy, then issue sync |

## Discovery policy

1. Initial task ordering follows evidence severity and existing physical-count representative IDs. Later runs process the longest-waiting eligible tasks first (then severity), so the queue does not starve less critical records. The cap is 18 investigations per run, but request/time budgets can reduce this. No claim that every broken source is directly contacted every week.
2. Use a currently readable URL already registered for the exact facility as the seed. Rotate eligible seeds across runs. Only exact seed origins are permitted; arbitrary HTML links and XML sitemap content are untrusted. A public DNS check rejects non-global addresses; no IP URLs, user info, custom ports, query or fragment candidates or login/search/challenge paths. The discovery reader follows no redirects. A URL overlap or title match only queues the link; an independent body must match the original full evidence contract. The original scope is preserved. Matched candidates generate additive, approval-required contract suggestions in `maintenance-contract-proposals.json`; no primary is removed. PDF discoveries require manual document and page checks. A successful same-origin redirect from the existing audit can generate a migration proposal; page- or query-scoped redirects remain manual-only.
3. Robots rules are requested per origin with an identifying user agent. A 404/410 robots response is treated as no file; other unavailable/invalid robots responses fail closed. Crawl-delay over one second or declared request-rate limits are conservatively skipped. Holds from official source denials are inherited, and fresh discovery denials stop that host immediately and are held for at least 14 days (429 Retry-After can extend this). No alternative host aliases, client switching, or retries to bypass access restrictions.
4. Limits: 48 HTTP requests total including robots and sitemap, 6 per host, 130 seconds between request starts, 8-second socket timeout, 2 MB body, at most one sitemap index and one child, 3 candidate validations per facility investigation. A candidate is not retried until at least 14 days; facility discovery at least 7 days apart. Failures are kept in the ledger instead of erased. Candidate history is limited to 300 and headline leads to 100. Request outcomes and hashes are persisted, never page HTML, text, cookies or credentials.
5. Curated ANFF and ARENA public listings can produce potential new-Fab leads via link/headline patterns. These are not verified sites, not deduplicated and must not affect statistics; no broad industry-chain crawl. Feed and source discovery are limited to public listings with allowed robots policy. Other verified official sources can be added to the policy by a reviewer.
6. A separate issue job runs **only after successful production validation and deployment**, with `issues: write` and `contents: read`, bound to the exact saved snapshot. The source crawler has no issue token. The issue client only modifies a single issue created by github-actions[bot] containing the fixed ownership marker and title; existing human issues/PRs are untouched. It refuses duplicates rather than guessing, avoids churn on identical content, honours human closure while content is unchanged, and reopens only for changed unresolved work. Review evidence before editing `monitoring/contracts.json` or the underlying facility records; no automatic PR or merge is performed. Write failures are visible in Actions but do not invalidate the already published, tested site.

## Review and release

- `python3 -B -m maintenance --offline` computes the queue without a network or issue write.
- `python3 -B -m maintenance` discovers eligible candidate URLs with bounded HTTP requests.
- `python3 -B -m maintenance.verify` verifies state against the audit.
- `python3 -B -m maintenance.issues` prints a preview without writing to GitHub. `--apply` is limited to the main GitHub Actions environment and requires its scoped token.
- `python3 -B -m unittest`, `node --test explorer.test.mjs`, `node build.mjs` and the existing desktop/mobile browser test must pass before publishing.
- For durable repairs, manually confirm the exact origin, source relevance, site and scope. Add a new independent rule to `monitoring/contracts.json` (do not delete a primary solely to make the success metric higher). Retest the source and build. A persistent review item closes only via the explicit dispositions ledger. New facility leads must undergo the normal census and duplicate review.

Public outputs: `maintenance/`, `maintenance.json`, `maintenance-sources.csv`, `maintenance-proposals.csv`, `maintenance-contract-proposals.json`. The current evidence count comes only from the verified audit, not this discovery queue.
