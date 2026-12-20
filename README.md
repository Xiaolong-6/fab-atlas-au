# Fab Atlas Australia

A source-linked national census and interactive directory of Australia's semiconductor and micro/nanofabrication facilities.

Fab Atlas focuses on **where physical fabrication takes place** — in companies, universities and government research institutions — rather than cataloguing every organisation in the semiconductor supply chain.

**[Explore Fab Atlas](https://xiaolong-6.github.io/fab-atlas-au/)** · [National census](https://xiaolong-6.github.io/fab-atlas-au/census/) · [Facility monitoring](https://xiaolong-6.github.io/fab-atlas-au/monitor/)

## National coverage

<!-- BEGIN GENERATED COVERAGE -->
| Census category | Count |
| :--- | ---: |
| Semiconductor and general micro/nanofabrication | 19 |
| Specialised micro/nanodevice fabrication | 26 |
| **Documented physical fab groups** | **45** |
| Total directory records, including non-fab facilities and projects | 95 |

*V2.9.1 · 2026-12-20 · Strict zero-price OpenRouter discovery, health-ranked failover and live classification gate.*
<!-- END GENERATED COVERAGE -->

The census groups shared infrastructure and possible duplicates conservatively. Standalone testing, packaging, process services and planned facilities are tracked separately and do not inflate the fab count. The totals are provisional, not a count of CMOS foundries or a guarantee of current operation. See the [counting methodology](docs/CENSUS.md).

[Reviewed financing events](https://xiaolong-6.github.io/fab-atlas-au/discovery/) are separate from physical fabrication counts.

The optional [AI-assisted discovery pipeline](discovery/README.md) searches indexed public information for fabrication and financing leads while keeping verified facility evidence separate.

## Explore the directory

- **Facility map:** locate fabrication infrastructure across Australia.
- **Capability search:** filter by process, material, equipment specifications and access options.
- **Facility evidence:** inspect each physical group, location, capabilities and source citations.
- **Data exports:** download the census, facility records, equipment inventory and monitoring reports.

[User guide](https://xiaolong-6.github.io/fab-atlas-au/guide/) · [Equipment directory](https://xiaolong-6.github.io/fab-atlas-au/equipment/) · [Downloads](https://xiaolong-6.github.io/fab-atlas-au/?panel=data&tab=Downloads)

## Evidence and maintenance

Records cite public sources from facility operators, universities, government agencies and ANFF. Missing specifications remain unknown. Evidence for a facility's existence is distinguished from evidence for its present operation.

GitHub Actions runs weekly source checks, proposes alternate sources and independently scans public official sources for new Fabs three times a week. New facilities, technical claims and changes to census groupings require explicit review. [Roadmap evidence review](research/v2.6.3/README.md) · [Funding evidence review](research/v2.6.4/README.md).

[Monitoring report](https://xiaolong-6.github.io/fab-atlas-au/monitor/) · [Discovery queue](https://xiaolong-6.github.io/fab-atlas-au/discovery/) · [Maintenance dashboard](https://xiaolong-6.github.io/fab-atlas-au/maintenance/) · [Bot review queue](https://github.com/Xiaolong-6/fab-atlas-au/issues/1)

## Data downloads

| Dataset | CSV | JSON |
| :--- | :---: | :---: |
| Facilities and projects | [CSV](https://xiaolong-6.github.io/fab-atlas-au/facilities.csv) | [JSON](https://xiaolong-6.github.io/fab-atlas-au/facilities.json) |
| Physical Fab groups | [CSV](https://xiaolong-6.github.io/fab-atlas-au/fab-groups.csv) | [JSON](https://xiaolong-6.github.io/fab-atlas-au/fab-groups.json) |
| Fab census decisions | [CSV](https://xiaolong-6.github.io/fab-atlas-au/census.csv) | [JSON](https://xiaolong-6.github.io/fab-atlas-au/census.json) |
| Equipment and specifications | [CSV](https://xiaolong-6.github.io/fab-atlas-au/equipment.csv) | [JSON](https://xiaolong-6.github.io/fab-atlas-au/equipment.json) |
| Source monitoring | [CSV](https://xiaolong-6.github.io/fab-atlas-au/monitor.csv) | [JSON](https://xiaolong-6.github.io/fab-atlas-au/monitor.json) |

Original material is distributed under a custom source-available license with exclusions; third-party facts, marks and sources retain their respective rights. See [license](LICENSE) and [third-party notices](THIRD_PARTY_NOTICES.md).

## Contributing

Know of a missing fab, a duplicate, a relocated facility or an inaccurate capability? [Suggest a correction](https://xiaolong-6.github.io/fab-atlas-au/?panel=data&tab=Contribute) with the facility name, location and a verifiable public source.

## Documentation and development

- [Census methodology](docs/CENSUS.md) and [data dictionary](docs/DATA.md)
- [Physical Fab registry](census/README.md) · [Discovery](discovery/README.md) · [Monitoring](monitoring/README.md) · [Maintenance](maintenance/README.md)
- [Development and deployment](docs/MAINTENANCE.md) · [Research archive](research/README.md) · [Changelog](docs/CHANGELOG.md)

Built with native JavaScript, bundled Leaflet and Python; hosted on GitHub Pages. No account or API key is required to use the directory. Run the tests from a repository checkout:

```sh
python3 -B -m scripts.audit_store restore
python3 -B -m scripts.ops_store restore
python3 -B -m unittest
npm test
```

Cite using [CITATION.cff](CITATION.cff). See the [build and preview instructions](docs/MAINTENANCE.md#build-and-preview) for the full local site.

## License

[MITNC-1.0 custom source-available license](LICENSE) applies to project-owned original material. This is a custom source-available license. [Third-party notices](THIRD_PARTY_NOTICES.md) preserve the rights of external content owners and bundled dependencies.
