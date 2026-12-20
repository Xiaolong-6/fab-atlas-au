# Physical Fab registry

The authoritative census is `registry.json`: one persistent group ID per provisionally independent physical fabrication operation, one representative existing facility record, and zero or more shared/possibly overlapping members. Each directory ID has exactly one classification, evidence URLs, rationale, review date and basis. Group IDs are independent of representative IDs; retain them when a representative changes. A group may contain multiple rooms. The default view filters representative records only; selecting All exposes separate member capability claims. Shared/possibly overlapping members are not merged into the representative inventory without evidence.

Update the facility record and this registry together. A merge/split must cite site, equipment and operator evidence; preserve the rationale and record the changed identifiers in a dated research dossier. Projects, test, packaging, process services and unresolved sites never create a Fab group implicitly. An accepted discovery lead must be reviewed against existing groups before adding it.

`python3 -B -m census` validates every classification and computes the counts. `build.mjs` generates group pages and `fab-groups.csv/json`, decision-level `census.csv/json`, and the default explorer view. The historic `research/v2.5*` data is archival, not a live input. See [methodology](../docs/CENSUS.md).
