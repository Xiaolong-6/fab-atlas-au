# Active Fab-first data model (V2.6)

The physical counting unit is [census/registry.json](../census/registry.json), not a directory record. Use [group schema and review workflow](../census/README.md) and [discovery schema](../discovery/README.md). Historical V2.5/V2.5.1 tables below are archival descriptions. The public group-level exports are `fab-groups.csv/json`; the decision-level exports are `census.csv/json`.

# Data dictionary and methodology

[Explorer](https://xiaolong-6.github.io/fab-atlas-au/) · [User guide](https://xiaolong-6.github.io/fab-atlas-au/guide/) · [Maintenance](MAINTENANCE.md)

## Coverage and counting

The directory covers public evidence for Australian semiconductor fabrication, microfluidics, photonics, testing, solar and printed electronics, packaging, materials supply and related manufacturing. A design office, industry partnership or equipment tender alone does not establish an operating cleanroom. Coverage can miss private or undisclosed sites.

The national review of 18 December 2026 identified 22 ANFF institutional memberships. These were grouped into ACT (1), Materials (2), NSW (3), OptoFab (4), QLD (2), SA (2), VIC (7) and WA (1). Membership uses the pair of node and institution. The University of Sydney covers two memberships in one facility record. UQ offers several services at one institutional hub. Individual equipment entries may describe the same physical asset.

The starting references were the [ANFF Casebook](https://anff.org.au/wp-content/uploads/2026/10/ANFF-2026-Casebook.pdf#page=4), [ANFF network](https://anff.org.au/location/) and [national semiconductor infrastructure map](https://www.ansto.gov.au/media/9687/download#page=14). Use each record’s current official sources and review dates for decisions. The dated [research archive](../research/README.md) lists institutions screened in the survey.

V2.5 introduces a separate physical-operation census. The classification and group-counting rules are in [CENSUS.md](CENSUS.md), with the versioned review in [research/v2.5](../research/v2.5/README.md). Directory row counts, ANFF memberships and fab group counts are distinct. Neither the core nor specialised group total claims an exhaustive national survey.

## Which file should I use?

V2.8 separates authoritative JSON from projections. `data/geography.json` contains city-to-state mapping and cited coordinates; `src/locations.js` only exposes the projection. Census, discovery and maintenance exports use separate numeric `schemaVersion` fields and a release `version` derived from [version.json](../version.json). Consumers should check the supported schema and not a specific release string. Census review dates, audit timestamps and version metadata have distinct meanings. Financing events are separately reviewed and do not enter the Fab census.

| Resource | Unit of observation | Key and purpose |
| --- | --- | --- |
| [facilities.json](../data/facilities.json) | One curated service, facility or project | Permanent `id`. Richest form of the curated record, including nested specifications. |
| [geography.json](../data/geography.json) | One mapped record | `places[id]`. Holds city-to-state mapping, coordinates, precision and pin evidence. Unmapped records are absent. |
| [facilities.csv](https://xiaolong-6.github.io/fab-atlas-au/facilities.csv) | One record | Includes coordinates and pin qualifiers from the location lookup. Repeated values use a space-padded vertical bar as the separator. |
| [equipment.json](https://xiaolong-6.github.io/fab-atlas-au/equipment.json) and [CSV](https://xiaolong-6.github.io/fab-atlas-au/equipment.csv) | One inventory entry or one cited specification | Join `facilityId` to `facilities.id`. A single tool may have several entries. |
| [history.json](https://xiaolong-6.github.io/fab-atlas-au/history.json) | One Git revision containing record edits | `sha`, `at`, `subject` and `edits[]` with record ID, name, action and changed field names. |
| [census-review.json](../research/v2.5/census-review.json) | One census decision per facility ID | Classification, count group, count flag, rationale and cited evidence. Historical decisions; current exports use census/registry.json. |
| [audit.json](https://xiaolong-6.github.io/fab-atlas-au/audit.json) | Source readings and recent runs | URL keys. A reading can apply to several records. The tracked [manifest](../data/audit-manifest.json) pins the authenticated-by-hash snapshot; restore locally before building. |

The full facility JSON keeps the curated fields. The explorer’s filtered JSON also adds a derived state or territory code in `region`. Download the facility CSV if you need coordinates without importing the JavaScript lookup. CSV files are UTF-8 with a byte order mark. Treat blanks, absent optional fields and empty capability arrays as unconfirmed or inapplicable. They do not establish that a capability is unavailable.

### Example join

This Python example uses downloaded files in the current directory and prints directly sourced specifications for Brisbane.

```python
import json
from pathlib import Path

def read(name):
    return json.loads(Path(name).read_text(encoding="utf-8"))

facilities = {row["id"]: row for row in read("facilities.json")}
for item in read("equipment.json"):
    host = facilities[item["facilityId"]]
    if host["city"] == "Brisbane" and item.get("specId"):
        print(host["name"], item["instrument"], item["sources"][0])
```

## Facility record

| Field | Meaning |
| --- | --- |
| `id` | Unique lowercase, hyphen-separated permanent key. Used for page paths, record links, pins and joins. Keep it unchanged when the name changes. |
| `name`, `host`, `city` | Display name, operator or campus, and city or region grouping. Consult the address for the suburb. |
| `type`, `category`, `brand` | Institutional labels, technical specialisation and icon lookup key. Multiple type labels use the literal separator ` · `. |
| `hubs[]` | Optional ANFF links with `node` and `host`. |
| `stage`, `overview` | Evidence-backed status and scope. Only the exact value `Existing` enters the existing-facility group. |
| `planned[]`, `highlight`, `milestones[]`, `milestoneReviewDue` | Required for projects. Examples include planning, construction and funded upgrades. Optional milestone review due date triggers a maintenance reminder; never changes stage automatically. Even `Build complete` stays in Projects until operation is confirmed. |
| `fabrication[]` | Documented process names used by capability filters and technique pages. |
| `optical[]`, `electrical[]`, `equipment[]` | Optical and electrical characterisation and other tools. A colon separates the instrument category from model or description. Use the record’s sources to check attribution. |
| `accessModes[]`, `access` | Filter labels and detailed instructions. The note governs eligibility, contact, training and any limits to access. |
| `sources[]`, `reviewed` | Public HTTPS evidence links (operator/official sources preferred) monitored by the audit and date of curated evidence review in YYYY-MM-DD format; not the date of an automated successful read. Per-URL attempts and last successful readings remain in audit.json. |
| `address` | `level` plus optional address text in `address`, evidence URL in `url` and secondary link in `support`. |
| `specs[]` | Optional list of individually sourced technical statements. Each row describes one tool, operation, room or explicitly identified instrument suite. |

### Access

**Trained use** identifies an independent-use route after training. **Training enquiry** means training can be discussed. **Staff service** and **Contract work** describe work performed for the client. **Research partnership**, **Proposal required** and **Booking or access enquiry** indicate the next step. **Access unconfirmed** leaves eligibility open. **Project only** covers planned or developing capacity. A commercial supplier may accept work while keeping its equipment closed to outside operators.

## Technical specifications

A cited specification can identify a tool and its function, a room, an operating condition or a measured range. Coverage counts these entries separately from inventory strings. Neither total is a count of physical instruments. A measurement example does not guarantee a service limit. Read the [V2.4 evidence register](../research/v2.4/README.md) for record-level qualifications.

Each entry includes `label`, `detail`, `reviewed` and `url`. The URL must also be present in the parent record’s `sources`. Optional fields participate in matching only when populated.

| Field | Unit or format | Interpretation |
| --- | --- | --- |
| `material` | Array of display names | Exact membership in any documented role. `materialRole` qualifies substrate, film, mixed, device, ingot, resist or unspecified; this is not a substrate-compatibility guarantee. |
| `materialRoles` | Object keyed by material | Required for mixed roles. Each entry specifies the role of that material on this operation. With a material and role selected, both must match the same entry. Empty filters allow any role. |
| `diameter` | Number, mm | Numerical diameter in mm, interpreted only together with `diameterKind`: `process`, `metrology` (measurement sample), or `chamber` (reactor capacity). Only process diameter matches the wafer-processing filter. Square substrates and ingots remain in text. |
| `feature` | Number, nm | Reported process feature or process resolution (`featureKind`). A ≤ filter uses this number. Read the qualifier for approximate, sub-limit or process-dependent values. Beam spot, overlay and imaging resolution are separate properties. |
| `range` | Two numbers in nm, low to high | The selected wavelength must lie within the inclusive interval. A fixed line can also match separately. A suite-wide range requires a check of the actual instrument. |
| `fixedWavelengths` | Numeric array, nm | Exact lines only. A 1064 nm line does not extend a 205–710 nm tuning interval. |
| `id`, `additionalUrls` | Permanent specification ID, source list | Keep IDs stable when correcting a claim. Every additional link is also included in the facility source list. |
| `evidenceLevel` | Text | A indicates an operator, institution or public agency. Indexed denotes indexed source evidence; Conflicting marks disagreement. `scope` independently distinguishes attributed, shared, partner and site-unconfirmed evidence. Scope does not establish access. Check all cited documents. |
| `reviewNote` (facility) | Text | Scope limits and evidence gaps, including records with published specifications. |
| `cleanroom` | Array of class labels | Original published label. Filter groups nominal equivalents (Class 100/1,000/10,000 ≈ ISO 5/6/7 at 0.5 µm); not an assertion of ISO certification or test conditions. |
| `area` | Number, m² | Stated room area for display. Total building area should remain in context. |

**Match all** and **Match any** apply to selected capabilities at facility level. Technical filters intersect within one specification; combined fabrication checkboxes require explicit `capabilityRefs` on matching specifications for each required fabrication operation. Non-fabrication capability checkboxes remain facility-level. Shared, partner and site-unconfirmed specifications are excluded from technical matches and remain visible in profiles. `attributed` means the cited record attributes the operation, not that access or uptime is confirmed. The keyword search can match text elsewhere in the record. To tie SiC and wafer capacity to a particular process, select the instrument under **Technical parameters** and check its source.

Filtered facility and equipment exports carry `matchedId`, `countGroup` and `representativeId`. In Fabs, count each group once, even when a shared member matched. The census and group exports include `operationStatus` and `operationNote`. A `pinRole` qualifier identifies historical or reference points separately from coordinate precision. The `monitorStatus` field describes the raw snapshot and `effectiveStatus` describes rolling coverage at that snapshot.

In the equipment export, `Facility inventory` entries carry the parent record’s sources and review date. `Cited source`, `Indexed source` and `Conflicting sources` entries carry the individual specification’s links, ID, evidence label and date. The exported `parameters` list contains display strings. Use `facilities.json → specs` for numerical analysis.

## Maps, attribution and citations

The city overview is schematic. In `places[id]`, `coords` is [latitude, longitude] in decimal degrees. `kind` is `site`, `campus`, `contact` or `area`. Read `level` for additional limits, `source` for pin provenance and `zoom` for display scale. Google Maps searches use an optional `query` or the coordinate pair. Address and coordinate evidence can differ. The street map omits records with no supported point.

Keep the pin qualifier with any reused coordinates. Map data includes [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under the ODbL, Mapcarta and cited campus plans. Source material and institutional marks retain their respective rights. Public downloads do not grant blanket permission to reuse third-party material.

For a reproducible citation, include the facility name, permanent URL, access date, official specification link and the dataset commit SHA. A permanent page can change as new evidence appears. For an exact snapshot, use the GitHub file permalink at the relevant commit.

### V2.5.1 source repair data

[Source review](../research/v2.5.1/README.md) is not an HTTP reachability table. `source-review.json` keeps original baseline results, source evidence mode/snapshot age, scope, alternatives, active replacement links and affected IDs. `source-migrations.json` maps exact old URLs to one or more active URLs; `census-overlay.json` amends rationale and appends corroboration without changing counts. `facility-review.json` provides the ID-level impact and `baseline.json` freezes the V2.5 run. The generated public `source-review.csv` and `source-review.json` explain this independent review. An indexed or cached document is not a current HTTP success; current machine status still requires facility confirmation.
