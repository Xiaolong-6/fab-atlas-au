# Fab Atlas Australia

Find Australian semiconductor cleanrooms, micro/nanofabrication facilities, characterisation equipment and planned projects. Compare documented capabilities and follow the evidence back to operators, universities, government agencies and the Australian National Fabrication Facility (ANFF).

**[Explore the directory](https://xiaolong-6.github.io/fab-atlas-au/)** · [User guide](https://xiaolong-6.github.io/fab-atlas-au/guide/) · [Equipment](https://xiaolong-6.github.io/fab-atlas-au/equipment/) · [Downloads](https://xiaolong-6.github.io/fab-atlas-au/?panel=data&tab=Downloads)

## License

[MIT + NO CLAUDE License (MITNC-1.0)](LICENSE) · SPDX: `LicenseRef-MITNC-1.0`. Applies only to project-owned original code, documentation and original database compilation, to the extent rights are held by the copyright holder. See [Third-party notices](THIRD_PARTY_NOTICES.md) and the [published license](https://xiaolong-6.github.io/fab-atlas-au/license/). This is a source-available custom license, not an OSI-approved open-source license. Third-party material and factual source citations retain their respective status. The license text is adapted from [the-shop/mitnc](https://github.com/the-shop/mitnc), with only the copyright holder changed.

## V2.5.3

[Automated maintenance dashboard](https://xiaolong-6.github.io/fab-atlas-au/maintenance/) · [Bot methodology](maintenance/README.md) · [Release dossier](research/v2.5.3/README.md). Every incomplete primary URL and facility evidence gap has a persistent, prioritised repair queue. Bounded robots-aware link/sitemap discovery produces reviewable proposals, not automatic evidence promotions. An isolated GitHub Actions job synchronises one bot-owned tracking issue after validated deployment. No GPT API or paid AI credentials are required. Verified release: 204 contracts, 89/89 records with matching evidence, 36/44 counted representatives with facility-specific evidence. 58 unresolved primary endpoints remain tracked.

## V2.5.2

[Automated facility monitoring](https://xiaolong-6.github.io/fab-atlas-au/monitor/) · [Monitoring methodology](monitoring/README.md) · [Release dossier](research/v2.5.2/README.md). All 89 records have 182 explicit source evidence rules; the verified release matched public evidence for 86/89 (52 facility, 11 project, 23 documentary-only; 3 unverified). Primary URL readings: 165/223; supplementary: 28/42. Current facility evidence, project evidence, documentary-only and unverified records are reported separately. Weekly checks track source failures, changes and review tasks without automatically modifying the census.

## V2.5.1

[Source repair dossier](research/v2.5.1/README.md) · [Source verification page](https://xiaolong-6.github.io/fab-atlas-au/sources/). All 55 incomplete V2.5 checks were individually reviewed; nine original links were replaced or migrated. The release re-check read 170/223 primary URLs (53 incomplete), compared with 164/219 in V2.5. Automated results remain separate from indexed or manually retrieved evidence. The physical fab group tally is unchanged. Current source evidence is overlaid on the archived V2.5 census.

## V2.5

The [national fab census](research/v2.5/README.md) classifies every directory row by physical fabrication scope, documents shared or unresolved sites and tracks newly discovered facilities. The release contains 89 directory rows and 44 provisionally documented fab groups (19 semiconductor/general, 25 specialised). Use the [census page](https://xiaolong-6.github.io/fab-atlas-au/census/) to distinguish counted physical operations from shared facilities, services and projects. The tally is not a claim of exhaustive national coverage.

## V2.4

Use **Ctrl + scroll** or **⌘ + scroll** on the overview or street map. Expand the map to zoom with the wheel alone. The wavelength selector matches both continuous bands and discrete laser lines. The [December 2026 review](research/v2.4/README.md) records the source evidence, unresolved questions and V2.3 comparison.

## Start with a question

| Question | Open a working example |
| --- | --- |
| Which Brisbane records list both ALD and photolithography? | [Match both capabilities](https://xiaolong-6.github.io/fab-atlas-au/?city=Brisbane&cap=fabrication.ald&cap=fabrication.photolithography) |
| What does the operator document for SiC at a nominal 300 mm capacity? | [Check the cited operation](https://xiaolong-6.github.io/fab-atlas-au/?material=SiC&wafer=%E2%89%A5+300+mm) |
| Where are Adelaide facilities located? | [Street map](https://xiaolong-6.github.io/fab-atlas-au/?city=Adelaide&view=map&map=street) |
| Which Perth records can I download? | [Filtered exports](https://xiaolong-6.github.io/fab-atlas-au/?city=Perth&panel=data&tab=Downloads) |

**Read the scope of each match.** Capability checkboxes apply to a facility record. All selected technical parameters must occur on one cited specification. A facility may use different tools for different steps. Unknown means the evidence reviewed did not confirm a capability. Confirm process compatibility, access, cost and availability with the operator.

## Documentation

- [Using Fab Atlas](https://xiaolong-6.github.io/fab-atlas-au/guide/) covers search, map precision, access routes, comparison and sharing.
- [Census methodology](docs/CENSUS.md) covers physical operations, group counting, exclusions and evidence quality.
- [Research archive](research/README.md) indexes versioned evidence, decisions and verification.
- [Changelog](docs/CHANGELOG.md) tracks releases and candidate checkpoints.
- [Data dictionary and methodology](docs/DATA.md) covers field names, units, evidence, coverage and export joins.
- [Maintenance and deployment](docs/MAINTENANCE.md) covers the architecture, a reproducible local build, data changes, automated source checks, tests and rollback.
- [Report an error or suggest a facility](https://xiaolong-6.github.io/fab-atlas-au/?panel=data&tab=Contribute) opens a draft for review. Submit only public information with a verifiable source.

## Data and coverage

The national survey spans all six states and both mainland territories. It includes supporting services and related manufacturing. Select a specialisation to narrow the scope. One institution may have several records or ANFF memberships, and multiple services may share one instrument. Counts therefore describe directory records.

| Dataset | Spreadsheet | Structured data |
| --- | --- | --- |
| Facilities and projects | [CSV](https://xiaolong-6.github.io/fab-atlas-au/facilities.csv) | [JSON](https://xiaolong-6.github.io/fab-atlas-au/facilities.json) |
| V2.5.2 automated monitoring | [CSV](https://xiaolong-6.github.io/fab-atlas-au/monitor.csv) | [JSON](https://xiaolong-6.github.io/fab-atlas-au/monitor.json) |
| V2.5.1 source verification | [CSV](https://xiaolong-6.github.io/fab-atlas-au/source-review.csv) | [JSON](https://xiaolong-6.github.io/fab-atlas-au/source-review.json) |
| Fab census decisions and groups | [CSV](https://xiaolong-6.github.io/fab-atlas-au/census.csv) | [JSON](https://xiaolong-6.github.io/fab-atlas-au/census.json) |
| Equipment and specifications | [CSV](https://xiaolong-6.github.io/fab-atlas-au/equipment.csv) | [JSON](https://xiaolong-6.github.io/fab-atlas-au/equipment.json) |

[Published record changes](https://xiaolong-6.github.io/fab-atlas-au/?panel=data&tab=History) come from Git. **Source updates** in the explorer reports automated readings of external pages. The [weekly workflow](https://github.com/Xiaolong-6/fab-atlas-au/actions/workflows/audit.yml) flags changes for review. A person reviews evidence before adding a facility or changing a capability or project stage.

## Development

The public site runs on GitHub Pages with native JavaScript modules, static HTML and locally bundled Leaflet. No application server or API key is required. From a checkout with Node.js 24 and Python 3, run the fast tests.

```sh
python3 -B -m unittest
node --test explorer.test.mjs
```

For the complete site, [build and serve the generated public directory](docs/MAINTENANCE.md#build-and-preview). Serving the repository root alone omits the generated facility, city, technique, equipment and guide pages.
