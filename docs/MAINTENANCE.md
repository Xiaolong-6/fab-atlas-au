# Maintaining Fab Atlas Australia

[Directory](https://xiaolong-6.github.io/fab-atlas-au/) · [Data dictionary](DATA.md) · [Workflow](../.github/workflows/audit.yml) · [Run history](https://github.com/Xiaolong-6/fab-atlas-au/actions/workflows/audit.yml)

## Repository layout

Keep the lightweight static site modules and build entry points at the repository root to preserve existing import paths and deployment. Use `docs/` for durable end-user/developer methodology and changelog, `research/<version>/` for dated decisions, coverage and checks, `assets/` for static assets, `.github/workflows/` for CI, `monitoring/` for the evidence contract registry, monitoring policy, report verification and rendering, and generated `public/` for build output only. The [research index](../research/README.md) explains the versioned structure. Do not commit generated site output, scratch files, or downloaded source archives.

## Architecture

The explorer and the generated pages consume the same curated records. The weekly checker has a separate output so that a page edit cannot silently rewrite technical claims.

| Task | Source of truth or entry point |
| --- | --- |
| Change a facility, project, access note, technical parameter or citation | `facilities.json` |
| Change a census classification or duplicate grouping | `census/registry.json`; follow [the census rules](CENSUS.md), validate with `python3 -B -m census`. Record additions must have a permanent ID, explicit decision and, if counted, a physical group. Document changed evidence; historical decisions remain immutable. |
| Change a pin or city overview | `locations.js` for coordinate evidence, `map.js` for the schematic and Leaflet, `data.js` for state codes |
| Change a process alias or matching rule | `search.js` for keywords and capabilities, `catalog.js` for specification filters and inventory |
| Change the UI or a shared URL | `index.html`, `atlas.css`, `app.js`, `state.js`, `ui.js` and `records.js` |
| Change statistics, exports or correction links | `insights.js`, `exports.js` and `inventory.js` |
| Change crawlable pages or documentation | `build.mjs`, `docs/guide.html` and `atlas.css` |
| Change source monitoring | `check.py`, [monitoring/](../monitoring/README.md), `test_check.py` and `test_monitoring.py`. The explorer reads `audit.json` and optional dated evidence from `independent.json` in `data.js`. |
| Inspect published data edits | `history.mjs` compares successive Git snapshots of `facilities.json` with permanent IDs. |
| Update institution icons | `brands.json`, `refresh_marks.py`, `marks.json` and the exceptions in `records.js`; reuse existing brand keys across records. |
| Repair incomplete citations | Versioned [source-review ledger](../research/v2.5.1/README.md), migrations and census overlay. Preserve original audit outcomes separately. |

## Build and preview

Use a full Git checkout, Node.js 24 and Python 3. Run commands from the repository root in a POSIX shell. The static build uses Node’s standard library. Chrome and Playwright are needed for the browser checks. The workflow adds the social preview image using Chrome.

```sh
git clone https://github.com/Xiaolong-6/fab-atlas-au.git
cd fab-atlas-au
python3 -B -m unittest
node --test explorer.test.mjs
```

Build into a fresh output directory so that old generated profiles cannot survive a rename. The following subshell stops if a previous build already occupies `public/`. Move an old build aside before rerunning.

```sh
(
  set -eu
  mkdir public
  cp index.html exports.js insights.js catalog.js inventory.js atlas.css search.js ui.js state.js records.js map.js locations.js app.js data.js facilities.json audit.json marks.json independent.json public/
  cp -r assets public/
  node build.mjs
  node history.mjs
)
python3 -m http.server 8760 --bind 127.0.0.1 --directory public
```

Open [the local explorer](http://127.0.0.1:8760/) and [guide](http://127.0.0.1:8760/guide/). The local build leaves `public/social.html` as a preview. The hosted workflow renders it to a 1200 × 630 PNG and removes the temporary HTML. Do not commit `public/`. When adding a browser module, add it to the workflow copy list and update the command above.

### Browser regression checks

Keep the server running. In another terminal at the repository root, use a temporary dependency directory and an installed Google Chrome. The test selects Chrome by channel.

```sh
deps=$(mktemp -d)
npm install --prefix "$deps" --no-save --ignore-scripts playwright@1.56.0
NODE_PATH="$deps/node_modules" node map_smoke.cjs
```

The test uses 1366 px and 390 px viewports. It blocks third-party map tiles while checking controls and marker behaviour. Check live tile rendering separately after a map change. Test the narrowest card, a project, an unmapped record, a filtered download and a permanent record link. Verify supported filters survive reload and obsolete comparison parameters are discarded. No comparison controls should render.

## Edit a record

1. Check the operator’s current page or dated official document. Search existing names, host, city, project aliases and ANFF memberships before adding a row. A new source or model can belong to an existing record.
2. Keep the existing `id` on edits. For new entries choose a unique, stable, lowercase hyphenated ID. Maintain existing public URLs. Reordering records changes default list order.
3. Populate the fields in the [data dictionary](DATA.md). Use plain text and trusted public HTTPS links. Review any submitted content before inclusion. Keep all four capability arrays present even when empty. Use an existing `accessModes` label and explain eligibility in `access`.
4. Record the review date for the evidence actually checked. Keep each specification’s date and source separate. Add each specification URL to the facility’s `sources` array so the checker can see it. Resolve redirects to an official page that still supports the claim.
5. For a project, maintain `planned`, `highlight` and `milestones`. Keep `fabrication`, `optical`, `electrical` and `equipment` empty. Do not add operational parameters for planned instruments. On documented commissioning, update stage and access, move only confirmed capabilities into operational fields, and remove obsolete planning fields. The static renderer checks for `planned` when choosing its layout.
6. Update `locations.js` only with supporting location evidence. Use the same ID as the record. Check the pin source, address and site qualifier separately. Omit an unsupported point. For a new city also update `loc` in `data.js`, `cityPoints` in `map.js` and any count-based checks.
7. For census changes, update the active registry, corresponding facility records and monitoring contracts; document the evidence in a dated research batch. Run `python3 -B -m census`. Keep past versions immutable.
8. Register independently reviewed evidence contracts for every added or changed facility ID in `monitoring/contracts.json`. Validate scope and anchors. Run tests and inspect the generated full page, card, map and exports. Review the diff before committing. A legitimate change to node memberships or coverage may require updating an explicit survey invariant in the tests or About panel.

### Example of a single specification

This example illustrates the existing Griffith reactor entry. Keep the equipment context with the diameter. Do not apply a reactor capacity to the whole cleanroom.

```json
{
  "label": "SPT EpiFlx · SiC epitaxy",
  "detail": "Reactor capacity up to 300 mm. Typical SiC thickness 20 nm–1 µm. Confirm the substrate and batch with QMF.",
  "url": "https://anff-qld.org.au/facilities/deposition/",
  "reviewed": "2026-12-19",
  "diameter": 300,
  "material": ["Silicon", "SiC", "AlN"]
}
```

## Candidate verification

On `v2.6.4-funding` and the earlier named release branches, [census-audit.yml](../.github/workflows/census-audit.yml) runs browser checks at 1440, 1366, 1120, 768, 390 and 360 px, builds the full static site, and verifies the generated summary matches Git. A push with `[audit]` also collects external sources and uploads a read-only candidate audit artifact; no Pages or production audit write. A completed workflow can contain incomplete source reads, so inspect the artifact and retain a compact pinned result under `research/v2.5/verification/`. This is separate from the production audit.

## Source monitoring

The schedule in [audit.yml](../.github/workflows/audit.yml) is Sunday at **22:17 UTC** for source monitoring and discovery, and Wednesday at **22:17 UTC** for discovery only. To trigger a check, choose **Actions → Fab Atlas updates → Run workflow → main**. A manual run also builds and publishes the site on success.

| Event | Behaviour |
| --- | --- |
| Push to `main` | Tests, static build, browser checks, then Pages deployment. Ordinary pushes skip external source collection. |
| Scheduled or manual run | Checks eligible official sources, verifies the report, builds the site and runs browser tests before saving and deployment. |
| Push with `[audit]` in the head commit message | Includes external collection. |
| Access restrictions | Do not retry an explicit denial via a different runner or client. Defer according to the retry policy; review independently registered evidence routes. |
| Push with `[marks]` | Refreshes the institution icon file. Review the generated asset changes and fallback initials. |

The checker deduplicates URLs from `sources`, groups by hostname and uses HTML retrieval, selected Chrome rendering and PDF text extraction. The contract registry and legacy supporting URLs are also monitored, separately from primary counts. Standalone address and map links are outside this list unless explicitly included. A separate supporting document can provide context while the primary source remains unreadable.

For a local network audit use a disposable checkout, Chrome, curl, Poppler (`pdftotext`, `pdftoppm`) and Tesseract. This command can update the checkout’s `audit.json`.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install playwright==1.56.0
.venv/bin/python check.py
python3 -B -m monitoring.verify
git diff --stat -- audit.json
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

If no source is readable the checker raises an error and keeps the previous audit. Partial success can still publish. `audit.json` retains up to 52 runs and successful fingerprints. **History** uses up to 100 revisions of `facilities.json` with a stable-ID baseline. Code-only changes, standalone pin edits and source observations are separate. Use the Git log for the full repository history.

## Deployment and recovery

The [Actions workflow](https://github.com/Xiaolong-6/fab-atlas-au/actions/workflows/audit.yml) uploads only the generated `public/` artifact. Confirm the final **deploy** job and the intended commit SHA. Review the [live guide](https://xiaolong-6.github.io/fab-atlas-au/guide/), one facility permalink and a saved search. A successful scheduled publication may still have sources flagged for manual review.

- **Missing content or module** — Check the browser import path, workflow copy list and static build. Regenerate from a fresh output directory.
- **Missing history** — Use a Git checkout with full history. GitHub Actions uses `fetch-depth: 0`. Changes appear after the dataset edit is committed.
- **Broken shared links** — Restore the original ID, verify the pin key, rebuild, and check the direct profile and query URL.
- **Failed build or browser test** — Inspect the failing step and reproduce it locally. A failed audit job skips deployment. Build and browser validation precede the generated audit commit; deployment failure can still leave the branch ahead of the published site, so compare the deployed SHA with the branch head.
- **Incorrect published change** — Review the offending diff, then revert the specific commit on a branch with `git revert <commit-sha>`. Review tests and merge the correction into `main`. Keep subsequent unrelated changes and verify the new deployment.
- **Hosting path changes** — Update the canonical base in `build.mjs`, the correction URLs in `exports.js`, links in the guide, documentation and any hard-coded repository references. GitHub Pages serves this project beneath `/fab-atlas-au/`.

## V2.5 and earlier release checks

The [V2.5 candidate workflow](../.github/workflows/census-audit.yml) and [earlier V2.4 workflow](../.github/workflows/research-audit.yml) run browser tests at 360, 390, 768, 1120, 1366 and 1440 pixels. Use `FAB_WIDTHS=1366,390` or `FAB_CHROME=/path/to/chrome` for local checks. The production workflow checks desktop and mobile before deployment. Check the live assets separately after a release.

Push a commit containing `[audit]` to the research branch or dispatch the candidate workflow for a full read-only check. It checks out the selected revision, has no write permission and uploads an audit artifact. The production workflow explicitly checks out main and can publish. Keep these operations separate.

1. Review shared instruments, site attribution and conflicting values. Preserve existing specification IDs. For census work also review `research/v2.5/duplicate-review.json` and regenerate the summary.
2. Run `python3 research/v2.4/generate-baseline.py --verify-baseline` with the original Git objects and tag. Run without the flag to refresh the current registers offline.
3. Check the ZIP against its Actions digest. Confirm the URL set exactly equals the directory sources and inspect errors and unexpected content before importing the audit. Keep manual observations independent and tie them to the matching run timestamp.
4. Run unit tests, build, browser matrix and inspect the source diff. The weekly workflow continues to refresh only the live audit. Research tables are dated release snapshots.

ANFF Queensland instrument archives and subject pages require dedicated validation signals in `check.py`. Add a negative menu-only test and a positive instrument-content test before enabling a new path. Keep the Chromium sandbox enabled for external content.

### Brand review

Use stable `brand` keys, matching `brands.json`. When adding a record for an existing operator, reuse its mark. For a new host, register its official homepage and collect only the new keys with `python3 refresh_marks.py --only KEY1 KEY2`. This preserves previously verified marks; failed downloads leave the existing mark untouched. Review images visually against the operator's official website; reject generic or unrelated favicons. A mark may reflect a documented parent institution (e.g. Coherent), not a dedicated facility logo. If no reliable mark is available, retain the text fallback. Do not invent artwork for an institution. Reviewed official assets that must not be replaced by generic favicons are pinned in `REVIEWED_MARK_URLS` in `refresh_marks.py`; a failed refresh preserves their cached PNG.

## V2.5.3 auto-maintenance

See [bot policy and commands](../maintenance/README.md). The weekly production job writes a verified maintenance ledger alongside audit.json and deploys a dashboard; the isolated Issue job follows successful deployment. Review candidate links and exact evidence scope before editing source rules or the census.


## V2.6 Fab-first release gate

Validate the active registry (`python3 -B -m census`), discovery state (`python3 -B -m discovery.verify`), monitoring and maintenance ledgers, all unit and browser tests. The candidate branch `v2.6-fab-first` runs the responsive explorer matrix; a commit with `[discovery]` additionally runs a live non-publishing discovery scan. Its artifact is a separate dated snapshot. Production weekly/manual runs perform known-site checks, maintenance and discovery, verify all ledgers, test the site, then publish. Source and candidate counts are independent. Do not edit the pre-V2.6 research archive to add live facilities. The single bot issue includes the discovery queue.


V2.6.1 preserves the Sunday full audit and adds a Wednesday discovery-only rotation. Midweek discovery reuses the most recent validated facility evidence snapshot; no premature source retries or dummy full-audit run. Explorer build places the JavaScript modules and matching data snapshot at one content-addressed release path to avoid stale mixed-release counts.

Funding-specific discovery and numeric pagination remain within the robots-aware crawler; see [V2.6.4 funding review](../research/v2.6.4/README.md). No source-list registration represents a successful automatic read.

V2.6.5: Wednesday and Friday source-recovery scans prioritise pending and due non-denial failures, independently of discovery. The Sunday full audit retains explicit-denial backoff; midweek repair does not retry such denials. See monitoring/README.md and research/v2.6.5/README.md.

### V2.6.6 failover

See [monitoring policy](../monitoring/README.md#v266-automatic-failover) and [49-endpoint review](../research/v2.6.6/README.md). Active source selection and coverage-gap tasks depend on fresh exact matches, not stale readable counts. Supplementary sources retain their own HTTP results; unapproved suggestions remain in the discovery/review queue.

### V2.7 candidate · optional AI search

See [index-first discovery and setup](../discovery/README.md#v27-candidate-index-first-ai-search). The candidate workflow validates offline; a real API smoke test and explicit secret configuration are required before production activation. AI hits remain unverified leads and do not alter the 45-Fab census.
