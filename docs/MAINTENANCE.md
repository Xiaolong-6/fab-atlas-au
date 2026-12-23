# Maintaining Fab Atlas Australia

[Directory](https://xiaolong-6.github.io/fab-atlas-au/) · [Data dictionary](DATA.md) · [Workflow](../.github/workflows/audit.yml) · [Run history](https://github.com/Xiaolong-6/fab-atlas-au/actions/workflows/audit.yml)

## Repository layout

| Directory | Purpose |
| --- | --- |
| `src/` | Browser modules, CSS and HTML; no large curated data literals. |
| `data/` | Authoritative facility records, geography and monitoring snapshots; third-party assets remain separately licensed. |
| `census/` | Physical group registry, stable IDs and classification model. |
| `monitoring/`, `maintenance/`, `discovery/` | Direct evidence, repair queue, indexed and finance discovery; each owns its policy and state. |
| `scripts/`, `tests/` | Build, metadata generation, history, tests and browser smoke. |
| `docs/`, `research/` | Current methodology versus immutable historical evidence. Historical scripts use the checkout of their original version. |
| `public/` | Generated output only, not committed. Legacy hosted URL paths unchanged. |

`version.json` is the release metadata source. Its numeric `schemas` entries separately describe the census export, discovery state and maintenance state. Generators set `version` from the release metadata; validators check `schemaVersion`, not the release string. Changing the release version alone does not require migrating data. The V2.8 state-envelope migration preserved observation timestamps and evidence. Run `python3 -B -m scripts.release_meta` after updating it or census counts; CI rejects stale README and citation content.

## Architecture

The explorer and the generated pages consume the same curated records. The weekly checker has a separate output so that a page edit cannot silently rewrite technical claims.

| Task | Source of truth or entry point |
| --- | --- |
| Change a facility, project, access note, technical parameter or citation | `data/facilities.json` |
| Change a census classification or duplicate grouping | `census/registry.json`; follow [the census rules](CENSUS.md), validate with `python3 -B -m census`. Record additions must have a permanent ID, explicit decision and, if counted, a physical group. Document changed evidence; historical decisions remain immutable. |
| Change a pin or city overview | `src/locations.js` for coordinate evidence, `src/map.js` for the schematic and Leaflet, `src/data.js` for state codes |
| Change a process alias or matching rule | `src/search.js` for keywords and capabilities, `src/catalog.js` for specification filters and inventory |
| Change the UI or a shared URL | `src/index.html`, `src/atlas.css`, `src/app.js`, `src/state.js`, `src/ui.js` and `src/records.js` |
| Change statistics, exports or correction links | `src/insights.js`, `src/exports.js` and `src/inventory.js` |
| Change Resources navigation, report sections or documentation | `scripts/resources.mjs`, `src/navigation.js`, `scripts/build.mjs`, each report’s `page.mjs`, `docs/guide.html` and `src/atlas.css` |
| Change source monitoring | `monitoring/reader.py`, [monitoring/](../monitoring/README.md), `test_check.py` and `test_monitoring.py`. The explorer reads `data/audit.json` and optional dated evidence from `data/independent.json` in `src/data.js`. |
| Inspect published data edits | `scripts/history.mjs` compares successive Git snapshots of `data/facilities.json` with permanent IDs. |
| Update institution icons | `data/brands.json`, `scripts/refresh_marks.py`, `data/marks.json` and the exceptions in `src/records.js`; reuse existing brand keys across records. |
| Repair incomplete citations | Versioned [source-review ledger](../research/v2.5.1/README.md), migrations and census overlay. Preserve original audit outcomes separately. |

## Build and preview

Use a full Git checkout, Node.js 24 and Python 3. Run commands from the repository root in a POSIX shell. The static build uses Node’s standard library. Chrome and Playwright are needed for the browser checks. The workflow adds the social preview image using Chrome.

```sh
git clone https://github.com/Xiaolong-6/fab-atlas-au.git
cd fab-atlas-au
npm run setup
python3 -B -m unittest
node --test tests/explorer.test.mjs
```

Node 24 (see `.nvmrc`) and Python 3.12 are pinned in CI. The build recreates the generated `public/` directory, copies static assets and writes the content-addressed modules and public JSON. Never store manually edited files there.

```sh
npm run build
npm run history
python3 -m http.server 8760 --bind 127.0.0.1 --directory public
```

Open [the local explorer](http://127.0.0.1:8760/) and [guide](http://127.0.0.1:8760/guide/). The local build leaves `public/social.html` as a preview. The hosted workflow renders it to a 1200 × 630 PNG and removes the temporary HTML. Do not commit `public/`. When adding a browser module, register it in scripts/build.mjs; the build is the only copy list.

### Browser regression checks

Keep the server running. In another terminal at the repository root, use a temporary dependency directory and an installed Google Chrome. The test selects Chrome by channel.

```sh
deps=$(mktemp -d)
npm install --prefix "$deps" --no-save --ignore-scripts playwright@1.56.0
NODE_PATH="$deps/node_modules" node tests/map_smoke.cjs
```

The test uses 1366 px and 390 px viewports. It blocks third-party map tiles while checking controls and marker behaviour. Check live tile rendering separately after a map change. Test the narrowest card, a project, an unmapped record, a filtered download and a permanent record link. Verify supported filters survive reload and obsolete comparison parameters are discarded. No comparison controls should render.

## Edit a record

1. Check the operator’s current page or dated official document. Search existing names, host, city, project aliases and ANFF memberships before adding a row. A new source or model can belong to an existing record.
2. Keep the existing `id` on edits. For new entries choose a unique, stable, lowercase hyphenated ID. Maintain existing public URLs. Reordering records changes default list order.
3. Populate the fields in the [data dictionary](DATA.md). Use plain text and trusted public HTTPS links. Review any submitted content before inclusion. Keep all four capability arrays present even when empty. Use an existing `accessModes` label and explain eligibility in `access`.
4. Record the review date for the evidence actually checked. Keep each specification’s date and source separate. Add each specification URL to the facility’s `sources` array so the checker can see it. Resolve redirects to an official page that still supports the claim.
5. For a project, maintain `planned`, `highlight` and `milestones`. Keep `fabrication`, `optical`, `electrical` and `equipment` empty. Do not add operational parameters for planned instruments. On documented commissioning, update stage and access, move only confirmed capabilities into operational fields, and remove obsolete planning fields. Both renderers choose the layout from `stage`. An empty planning array does not change an existing facility into a project.
6. Update `data/geography.json` only with supporting location evidence. Apply `pinRole` to historical or reference locations. Use the same ID as the record. Check the pin source, address and site qualifier separately. Omit an unsupported point. For a new city also update `loc` in `src/data.js`, `cityPoints` in `src/map.js` and any count-based checks.
7. For census changes, update the active registry, corresponding facility records and monitoring contracts; document the evidence in a dated research batch. Run `python3 -B -m census`. Keep past versions immutable.
8. Register independently reviewed evidence contracts for every added or changed facility ID in `monitoring/contracts.json`. Validate scope and anchors. Run tests and inspect the generated full page, card, map and exports. Review the diff before committing. A legitimate change to node memberships or coverage may require updating an explicit survey invariant in the tests or About panel.

For a superseded monitoring contract, archive its exact definition in `monitoring/retired-contracts.json` with a reason, review date and replacement IDs for the same record. Never reuse IDs. The synchroniser validates prior definitions and retains the original readings. New rules remain pending until an eligible check. Decision URLs are monitored for readability even if no evidence rule applies.

### Example of a single specification

The Griffith process diameter applies to the silicon wafer for this specific deposition. Keep the substrate and film roles attached to their own materials.

```json
{
  "label": "SPT EpiFlx · SiC epitaxy",
  "detail": "EpiFlx deposits 3C-SiC films on silicon wafers up to 300 mm. Typical film thickness is 20 nm–1 µm. The diameter applies only to silicon substrates for this operation. Confirm recipe and batch availability with QMF.",
  "url": "https://anff-qld.org.au/facilities/deposition/",
  "reviewed": "2026-12-23",
  "diameter": 300,
  "material": [
    "Silicon",
    "SiC"
  ],
  "id": "queensland-microtechnology-facility-spec-02",
  "evidenceLevel": "A",
  "scope": "attributed",
  "diameterKind": "process",
  "materialRole": "mixed",
  "capabilityRefs": [
    {
      "field": "fabrication",
      "label": "SiC epitaxy"
    }
  ],
  "materialRoles": {
    "Silicon": "substrate",
    "SiC": "film"
  },
  "additionalUrls": [
    "https://researchinfrastructureportal.griffith.edu.au/l/425695",
    "https://anff.org.au/wp-content/uploads/2024/06/Appendix-10.11-ANFF-Equipment-List.pdf#page=4"
  ]
}
```

## Candidate verification

In historical release revisions, [census-audit.yml](../.github/workflows/census-audit.yml) runs browser checks at 1440, 1366, 1120, 768, 390 and 360 px, builds the full static site, and verifies the generated summary matches Git. Those historical release workflows used a push with `[audit]` to collect external sources and upload a read-only candidate audit artifact; no Pages or production audit write. A completed workflow can contain incomplete source reads, so inspect the artifact and retain a compact pinned result under `research/v2.5/verification/`. This is separate from the production audit.

## Source monitoring

The schedule in [audit.yml](../.github/workflows/audit.yml) is Sunday at **22:17 UTC** for source monitoring and discovery, and Wednesday and Friday at **22:17 UTC** for targeted recovery and discovery. Ordinary main pushes build and deploy without external polling; manual dispatch selects the operation explicitly. To trigger a check, choose **Actions → Fab Atlas updates → Run workflow → main**. A manual run also builds and publishes the site on success.

| Event | Behaviour |
| --- | --- |
| Push to `main` | Tests, static build, browser checks, then Pages deployment. Ordinary pushes skip external source collection. |
| Scheduled or manual run | Checks eligible official sources, verifies the report, builds the site and runs browser tests before saving and deployment. |
| Manual dispatch `full` | Full eligible official source collection and discovery. |
| Manual dispatch `discovery` / `recovery` | Run only the chosen discovery or targeted recovery lane (plus common checks). |
| Manual dispatch `build` | Build and validate without external source polling. |
| Access restrictions | Do not retry an explicit denial via a different runner or client. Defer according to the retry policy; review independently registered evidence routes. |
| Manual dispatch `marks` | Refresh institution icons. Review the asset changes and fallback initials. |

The checker deduplicates URLs from `sources`, groups by hostname and uses HTML retrieval, selected Chrome rendering and PDF text extraction. The contract registry and legacy supporting URLs are also monitored, separately from primary counts. Standalone address and map links are outside this list unless explicitly included. A separate supporting document can provide context while the primary source remains unreadable.

For a local network audit use a disposable checkout, Chrome, curl, Poppler (`pdftotext`, `pdftoppm`) and Tesseract. This command can update the checkout’s `data/audit.json`.

```sh
python3 -B -m scripts.audit_store restore
python3 -B -m scripts.ops_store restore
python3 -m venv .venv
.venv/bin/python -m pip install playwright==1.56.0
.venv/bin/python -m monitoring.reader
python3 -B -m monitoring.verify
sha256sum data/audit.json  # Compare with data/audit-manifest.json; local changes are not pushed.
```

See [the monitoring method](../monitoring/README.md) for anchors, independent evidence scope, backoff, OCR limits, output schema and review workflow.

### Interpret the report

| Audit event | Next action |
| --- | --- |
| `deferred` | No fresh attempt; respect next eligible date. Not counted as readable. |
| `extractor changed` | Extraction method changed; establish a new comparison baseline. |
| `baseline` | First successful reading. Check whether it corresponds to the intended source. |
| `unchanged` | The content fingerprint matched. The manual review date stays unchanged. |
| `changed` | Inspect the live page and any tracked terms added or removed. Navigation and formatting can affect the digest. Review each linked facility before updating facts. |
| `restored` | A previously unsuccessful URL returned the same content as its last successful reading. |
| `missing` | HTTP 404 or 410. Look for an official replacement and check whether it supports the same claim. |
| `unconfirmed` | A timeout, inaccessible document, content mismatch or another unsuccessful check. Keep the last evidence and investigate. |

If no source is readable the checker raises an error and keeps the previous audit. Partial success can still publish. The materialised `data/audit.json` retains up to 52 runs and successful fingerprints. Each archived snapshot remains recoverable outside that rolling window. **History** uses up to 100 revisions of `data/facilities.json` with a stable-ID baseline. Code-only changes, standalone pin edits and source observations are separate. Use the Git log for the full repository history.

## Monitoring snapshot storage

The tracked [audit-manifest.json](../data/audit-manifest.json) is a small, versioned pointer to the exact snapshot. `data/audit.json` is an ignored, locally materialised file, not a second curated data source. Restore with:

```sh
python3 -B -m scripts.audit_store restore
python3 -B -m scripts.ops_store restore
```

A full clone can restore the original V2.8.1 migration snapshot directly from its pinned Git blob; a shallow or source-archive checkout can retrieve it from the pinned commit. After the first production archive, the manifest names a content-addressed `audit-<sha256>.json.gz` asset in an annual `audit-archive-YYYY` GitHub prerelease (never marked Latest). If immutable-release settings prevent appending assets or the annual archive approaches its asset limit, an individual digest-suffixed prerelease is used. No existing asset is overwritten. No account or API key is required for public downloads; Actions uses its built-in read or write token for the appropriate operation.

The archive contains the complete lossless JSON, including source digests, failures, next retry dates, monitoring evidence, review queue and all retained runs. The production workflow restores the manifest before polling, runs the existing validations and browser tests, verifies the built public audit is identical, uploads a new asset only when content changes, and downloads/decompresses it to verify SHA-256 and size before committing the new manifest and related state. A failed transfer or verification leaves the previous pointer intact and blocks deployment. The Issue job restores the exact newly committed snapshot in a clean checkout.

The public `/audit.json`, content-addressed explorer resources, monitor pages and all download interfaces remain unchanged. The 52-run live window remains unchanged; every distinct published full snapshot is retained in the archive and can be retrieved by checking out its manifest revision and restoring. Existing Git commits and historical snapshots are preserved (no history rewrite or force-push). The prior large Git objects remain in full-history clones; future automatic snapshot updates add only the manifest, not another full audit blob. The release assets themselves consume separate storage. Avoid deleting archival releases or assets.

If storage is unavailable or a checksum fails, do not run a fresh audit from empty data. Retry the restore, inspect the exact manifest and referenced release, or check out a known historical manifest and restore it to a disposable checkout. A differing local audit is never silently overwritten; save it first or explicitly use `restore --replace`. Do not manually edit the manifest or use `gh release upload --clobber`.

## Deployment and recovery

The [Actions workflow](https://github.com/Xiaolong-6/fab-atlas-au/actions/workflows/audit.yml) uploads only the generated `public/` artifact. Confirm the final **deploy** job and the intended commit SHA. Review the [live guide](https://xiaolong-6.github.io/fab-atlas-au/guide/), one facility permalink and a saved search. A successful scheduled publication may still have sources flagged for manual review.

- **Missing content or module** — Check the browser import path, workflow copy list and static build. Regenerate from a fresh output directory.
- **Missing history** — Use a Git checkout with full history. GitHub Actions uses `fetch-depth: 0`. Changes appear after the dataset edit is committed.
- **Broken shared links** — Restore the original ID, verify the pin key, rebuild, and check the direct profile and query URL.
- **Failed build or browser test** — Inspect the failing step and reproduce it locally. A failed audit job skips deployment. Build and browser validation precede the generated audit commit; deployment failure can still leave the branch ahead of the published site, so compare the deployed SHA with the branch head.
- **Incorrect published change** — Review the offending diff, then revert the specific commit on a branch with `git revert <commit-sha>`. Review tests and merge the correction into `main`. Keep subsequent unrelated changes and verify the new deployment.
- **Hosting path changes** — Update the canonical base in `scripts/build.mjs`, the correction URLs in `src/exports.js`, links in the guide, documentation and any hard-coded repository references. GitHub Pages serves this project beneath `/fab-atlas-au/`.

## V2.5 and earlier release checks

The [Browser matrix workflow](../.github/workflows/census-audit.yml) and [Core PR CI](../.github/workflows/ci.yml) run browser tests at 360, 390, 768, 1120, 1366 and 1440 pixels. Use `FAB_WIDTHS=1366,390` or `FAB_CHROME=/path/to/chrome` for local checks. The production workflow checks desktop and mobile before deployment. Check the live assets separately after a release.

Historical release branches used `[audit]` for candidate collection; the current read-only browser matrix is available for pull requests and manual dispatch. It checks out the selected revision, has no write permission and uploads an audit artifact. The production workflow explicitly checks out main and can publish. Keep these operations separate.

1. Review shared instruments, site attribution and conflicting values. Preserve existing specification IDs. For census work also review `research/v2.5/duplicate-review.json` and regenerate the summary.
2. Run `python3 research/v2.4/generate-baseline.py --verify-baseline` with the original Git objects and tag. Run without the flag to refresh the current registers offline.
3. Check the ZIP against its Actions digest. Confirm the URL set exactly equals the directory sources and inspect errors and unexpected content before importing the audit. Keep manual observations independent and tie them to the matching run timestamp.
4. Run unit tests, build, browser matrix and inspect the source diff. The weekly workflow continues to refresh only the live audit. Research tables are dated release snapshots.

ANFF Queensland instrument archives and subject pages require dedicated validation signals in `monitoring/reader.py`. Add a negative menu-only test and a positive instrument-content test before enabling a new path. Keep the Chromium sandbox enabled for external content.

### Brand review

Use stable `brand` keys, matching `data/brands.json`. When adding a record for an existing operator, reuse its mark. For a new host, register its official homepage and collect only the new keys with `python3 -m scripts.refresh_marks --only KEY1 KEY2`. This preserves previously verified marks; failed downloads leave the existing mark untouched. Review images visually against the operator's official website; reject generic or unrelated favicons. A mark may reflect a documented parent institution (e.g. Coherent), not a dedicated facility logo. If no reliable mark is available, retain the text fallback. Do not invent artwork for an institution. Reviewed official assets that must not be replaced by generic favicons are pinned in `REVIEWED_MARK_URLS` in `scripts/refresh_marks.py`; a failed refresh preserves their cached PNG.

## V2.5.3 auto-maintenance

See [bot policy and commands](../maintenance/README.md). The weekly production job writes a verified maintenance ledger alongside audit.json and deploys a dashboard; the isolated Issue job follows successful deployment. Review candidate links and exact evidence scope before editing source rules or the census.


## V2.6 Fab-first release gate

Validate the active registry (`python3 -B -m census`), discovery state (`python3 -B -m discovery.verify`), monitoring and maintenance ledgers, all unit and browser tests. The candidate branch `v2.6-fab-first` runs the responsive explorer matrix; a commit with `[discovery]` additionally runs a live non-publishing discovery scan. Its artifact is a separate dated snapshot. Production weekly/manual runs perform known-site checks, maintenance and discovery, verify all ledgers, test the site, then publish. Source and candidate counts are independent. Do not edit the pre-V2.6 research archive to add live facilities. The single bot issue includes the discovery queue.


V2.6.1 preserves the Sunday full audit and adds a Wednesday discovery-only rotation. Midweek discovery reuses the most recent validated facility evidence snapshot; no premature source retries or dummy full-audit run. Explorer build places the JavaScript modules and matching data snapshot at one content-addressed release path to avoid stale mixed-release counts.

Funding-specific discovery and numeric pagination remain within the robots-aware crawler; see [V2.6.4 funding review](../research/v2.6.4/README.md). No source-list registration represents a successful automatic read.

V2.6.5: Wednesday and Friday source-recovery scans prioritise pending and due non-denial failures, independently of discovery. The Sunday full audit retains explicit-denial backoff; midweek repair does not retry such denials. See monitoring/README.md and research/v2.6.5/README.md.

### V2.6.6 failover

See [monitoring policy](../monitoring/README.md#v266-automatic-failover) and [49-endpoint review](../research/v2.6.6/README.md). Active source selection and coverage-gap tasks depend on fresh exact matches, not stale readable counts. Supplementary sources retain their own HTTP results; unapproved suggestions remain in the discovery/review queue.

### V2.8 · optional AI search

See [index-first discovery and setup](../discovery/README.md#v27-candidate-index-first-ai-search). The candidate workflow validates offline; a real API smoke test and explicit secret configuration are required before production activation. AI hits remain unverified leads and do not alter the 45-Fab census.

## V2.8 operating limits

Production checks are independent of PR CI. Candidate branches cannot write the Pages site or bot issue. API state is validated and persisted before website rendering, so a failed frontend build does not lose completed quota reservations. A runner forcibly terminated before the persistence step can still lose its local checkpoint; provider-side usage limits remain authoritative. The daily/monthly caps are 36/800. Index-only fallback evidence never changes direct coverage or census.

The full audit is loaded only when Source updates is opened; a small status projection is used at startup. Marks are loaded after the first render. Git retains prior snapshots for auditability and the report keeps a bounded 52-run rolling history; do not rewrite historical Git objects or migrate to an external store without first evaluating retention requirements.

GitHub Pages project paths cannot provide a host-root robots.txt ([RFC 9309 §2.3](https://www.rfc-editor.org/rfc/rfc9309.html#section-2.3)). Do not publish a misleading project-level robots.txt. The build publishes [a host-root example](robots-host-root.example.txt) under a distinct filename; a host administrator must merge its scoped rules into `https://xiaolong-6.github.io/robots.txt`, preserving unrelated rules, or use an independently controlled domain. The custom source-available license remains unchanged; no crawler exclusion is claimed. The [sitemap](https://xiaolong-6.github.io/fab-atlas-au/sitemap.xml) remains public and is linked on the license page; submit that exact URL through a verified Search Console property. A host-root policy can also advertise it. The existing OSM attribution and modest interactive use remain; if traffic grows, evaluate tile-provider policy and costs before deploying an API-key-backed provider.

A marked release push triggers the release job only after production deployment and the bot-owned queue update succeed. It tags the exact deployed snapshot with the version in version.json. Existing tags/releases are not overwritten.

## V2.9 unattended monitoring and operational state

Restore both manifests before testing, building or running any lane:
```sh
python3 -B -m scripts.audit_store restore
python3 -B -m scripts.ops_store restore
python3 -B -m discovery.ai_search --reconcile
```
The operational manifest pins the exact UTF-8 bytes of the direct/AI discovery and maintenance ledgers, the AI backup verification queue, and automation health. An initial pinned Git blob bootstrap preserves V2.8.2 data. Subsequent archives are non-overwritten `ops-<sha256>.json.gz` release assets; restore verifies the complete bundle before writing any file. Explicit `restore --replace` discards local modifications; save those first. Keep archive releases and their assets indefinitely. The audit archive and its 52-run window remain separate.

All live CI Tavily requests must reserve credits first through the dedicated `automation-budget` branch using GitHub blob compare-and-swap. Limits: 60 reserved requests per UTC day across jobs, 36 per production run, and 800 per UTC month. Reservations are conservative, not refunded after failure; the bootstrap includes 48 previously observed requests plus six guard credits on 20 December 2026. A failed reservation makes no API call. This is repository-local budgeting, not a guarantee of other consumers sharing the same provider key. OpenRouter uses only live catalog-confirmed zero-price explicit `:free` models; it is optional during scheduled discovery and its status is reported separately. Configure API secrets in GitHub Actions, never in the repository.

AI-origin backup candidates must refer to an existing counted representative, pass public HTTPS/origin and robots rules, and match the named facility and all anchor groups of an existing facility-level contract in the direct body. Only an explicit human review can add a contract. Per-host denials and request budgets are respected; proposals expire as operating evidence is never inferred from them. Index-only matches expire after 14 days and remain downloadable as historical observations.

The weekly audit, midweek recovery, direct discovery, index, and backup-verification lanes report status independently. A failed command retains its previous validated state; a partial valid index result retains completed observations. The daily watchdog checks scheduled execution and persistent lane degradation. A workflow triggered by a push is not proof of cron execution. The monitor page provides health and proposal JSON; snapshot-derived coverage has its actual as-of time. A successful workflow may publish an explicitly degraded but verified state; a failed validation/build/archive blocks publication.


## V2.9.1 free-model classification (historical release procedure)

The classifier uses OpenRouter's official [model catalog](https://openrouter.ai/docs/api/api-reference/models/list-all-models-and-their-properties) and [provider price ceiling](https://openrouter.ai/docs/guides/routing/provider-selection#max-price). A missing or malformed catalog fails closed. Each selected model must have an explicit `:free` ID, text input/output, chat capability and all advertised prices zero. There is no implicit model router, paid fallback, tool use or custom model URL. All requests use a single explicit model, zero prompt/completion/request/image price caps and disabled fallback routing. Only responses with the selected model and zero reported account cost can produce validated classifications; missing cost or unexpected model triggers a safety hold. Provider reliability and pricing can change, so the catalog is refreshed each session.

Recent validated classifications, elapsed latency, cooldowns and each session's attempts are recorded in the existing archived AI ledger under `routerHealth`. The ranking favors demonstrated classification reliability, then measured latency and catalog order; failed models cool down exponentially. Model output may label a candidate, but cannot add a Fab, approve a source or establish an event. Requests are bounded by a separate GitHub compare-and-swap ledger on `automation-budget`, 40 reservations/day, 400/month, 8/session, and a bounded session deadline; other consumers of the user's key are not covered. The bootstrap includes six conservative reservations for prior free model tests. A quota or authentication failure never falls through to paid inference.

A trusted candidate-branch job and the production release workflow both run `python3 -B -m discovery.model_probe`. It must correctly classify four explicit synthetic test excerpts and return valid zero-cost labels for two real stored search-result titles. The probe batches all six examples in one request where possible, retries unresolved IDs only, and can warm-start cold ranking from a successful ancestor candidate workflow artifact less than 24 hours old. It still refreshes the catalog and independently makes live zero-price requests. Synthetic fixtures and test labels never enter the candidate queue. The production acceptance stores only diagnostic metadata and model health in the existing operational archive. Failure blocks the release before deploying Pages. Regular discovery may safely continue in index-only mode.

## V2.9.2 revalidation (historical release procedure)

The scheduled revalidation lane checks exact reviewed URLs separately from the 45-group monitor and stores its history under `discovery/state.json:reviewWatch`. Search-index observations are separately checkpointed under `discovery/ai-state.json:reviewWatch`. Both are archived by the original operational store. No primary audit denominator, Fab group, event ID or historic observation is updated on the basis of a watch result. The public Discovery page and `revalidation.json` distinguish active anchor-matched alternatives, contextual matches, failures and index-only observations. To adopt a new source, verify it and commit its exact URL/anchors to the watch or appropriate monitoring registry; to retire an alert explicitly add a change ID to the watch's reviewedChanges array. To change the census requires the usual independent physical-operation evidence review.

The release-specific candidate workflow and production marker `[release-v2.9.2]` require actual source consideration and matching evidence before Pages deployment. A 403/robots hold remains a documented limitation, not a failed Fab or permission to bypass it. A regular isolated revalidation lane failure preserves previous data.

## V3.0.0 release acceptance (historical release procedure)
The candidate workflow separately checks real sources and actual free API calls. Shared daily quota exhaustion is not a successful live test; rerun the failed free-api job after UTC reset. A successful scheduled production run on the default branch is required (push runs are not cron). Only merge the actual tested candidate using a merge commit, not a squash; production verifies candidate ancestry, identical code apart from archived state manifests, and the real search report before Pages or release. New reviewed contracts are migrated as pending, not retroactively matched. A previously readable exact endpoint may be checked once for a newly reviewed contract; no denied host is retried.

## Stable releases

A push to `main` runs **Fab Atlas updates**. After tests, the static build, browser checks, Pages deployment and the maintenance issue update succeed, the workflow compares `version.json` with the latest stable GitHub Release. It publishes only a higher numeric version and targets the exact deployed snapshot, including its generated manifests. A later successful push can publish a previously missed version. Existing releases and tags are never overwritten. Scheduled data refreshes skip publishing.

For a new version, update `version.json`, run `python3 -B -m scripts.release_meta` and update the changelog and `docs/RELEASE.md`. The first line of the notes must be `# Fab Atlas Australia VMAJOR.MINOR.PATCH`, followed by nonempty notes. For a manual retry, dispatch **Fab Atlas updates** on `main` in `build` mode with `publish_release` enabled. The same version and tag checks apply.

Historical V3.0.0 and V2.9 release-gate scripts and workflows are retained in tagged revisions; old release-specific workflows no longer run on the current default branch. The browser regression matrix remains read-only on PRs. Workflow write access is limited to jobs needing to persist state, publish or update the bot issue.

Keep historical branches containing unmerged work or automated quota state. Merged branch cleanup should occur only after checking open PRs and tag ancestry.

### Independent agent-checked evidence

A normal-browser inspection or read of an official PDF is a curated evidence review, not a scheduled source check. Keep append-only dated research ledgers (for example, [22 December 2026](../research/v3.0.1/agent_checked-2026-12-22.json) and its [follow-up](../research/v3.0.1/agent_checked-followup-2026-12-22.json)). Record the exact record ID and URL, visit date, method, claim, result, page location, finding and recommendation. Preserve the earlier result when a different reading method later succeeds; label search-index-only and full-PDF retrieval separately from the connected browser. Review dates on curated records do not imply automatic reachability or current equipment operation.

When changing active citations, keep the old reading in supplementary history, and never credit the manual evidence to an automatic source result. An improved anchor set is a new pending contract, not a retroactive rewrite of the old one. A source may be moved out of the primary list only for an evidence-based reason (e.g. observed broken redirect), not to improve the coverage percentage. The registry migration is explicitly a no-request reconciliation. Where location evidence conflicts, remove unconfirmed physical map pins rather than assuming a move or adding a second Fab.
