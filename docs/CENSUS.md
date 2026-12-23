# National fab census methodology

[Data dictionary](DATA.md) · [Maintenance](MAINTENANCE.md) · [Versioned research](../research/README.md)

## Scope and counting unit

The census includes Australian semiconductor and micro/nanodevice fabrication operations with public evidence of local production or processing. A historical inventory may support inclusion even when current operation remains unconfirmed. Each representative has an operation status and note. Check those fields before inferring present capability, access or availability. It also tracks related directory records so users can distinguish a fabricator from a service, shared platform or project. This is a documentary inventory; private, undisclosed, inaccessible and changing facilities can be absent.

A count group represents one identifiable physical fabrication operation or cluster. It is not a legal entity, brand, research group, ANFF membership, equipment item, individual cleanroom or street address. Count a campus twice only if the evidence supports independent local fabrication infrastructure. A shared facility user is not a second fab. Multiple operators at a single address need an explicit independence check.

| Census classification | In documented group total? | Required evidence |
|---|---|---|
| Semiconductor/general fab | Yes | Onshore semiconductor growth/device fabrication or general multiprocess micro/nanofabrication; includes local quantum device operations. |
| Specialised device fab | Yes | Onshore specialised micro/nanodevice fabrication such as PV, photonic microstructures, microfluidics or microsensors. A documented local device-making workflow suffices without a published cleanroom class. |
| Process service | No | Individual tool/process service with no demonstrated broader local device fabrication workflow. |
| Packaging/assembly | No | Local backend, bonding, integration or packaging; report separately. |
| Test/characterisation | No | Local analysis, test, metrology or verification. |
| Materials/related | No | Materials supply, non-device manufacturing or adjacent activity. |
| Shared/possible duplicate | No additional group | Explicit shared equipment or unresolved co-location; link to a counted group. |
| Unresolved | No | Missing proof of physical identity, scope or present operation. |
| Project | No | Announcement, planned, construction or commissioning not yet evidenced as operating. |

A pure IC foundry count is a narrower question than this inventory. Do not equate any census subtotal with the number of silicon CMOS manufacturing plants. Keep the two fab classifications separate when communicating results. A generic cleanroom, contract manufacturer, fabrication of large mechanical components, PCB assembly, or unqualified medical/printed product manufacturer is not sufficient. Record leads for adjacent microstructured products where formation of the device structure onshore is not shown.

## Evidence standard

1. **Identity and location:** operator, local site, and source establishing the operation. Address precision is separate from site proof. Unknown building/room or coordinates must stay unknown.
2. **Fabrication:** operator facility description, equipment listing or a primary publication explicitly identifying the local fabrication location and method. Product marketing, research topics and affiliation alone are inadequate.
3. **Present status:** recent official facility listing, dated production announcement, recent publication plus current site context, or other corroborating current evidence. Flag historical material; a job posting is a lead, not commissioning proof.
4. **Independence:** compare campus, building, room, equipment and operator; shared ownership, ANFF access or address alone is not a definitive merge or split. Conservatively group possible duplicates and explain the open question.
5. **Source access:** record actual retrieval, search-index evidence or failing direct check. A successful HTTP read is not proof of the claim. A 403, timeout or possible 404 is not proof that the source or facility disappeared. Never fill gaps by guessing technical parameters.

Use dated, traceable public URLs and concise paraphrases. No operator was contacted during V2.5's initial documentary passes.

## Data flow

- [facilities.json](../data/facilities.json): permanent directory record IDs and technical/source data.
- [census/registry.json](../census/registry.json): active physical groups and one decision per record; group IDs are independent of representative IDs.
- [discovery/](../discovery/README.md): independent official-source discovery and reviewed dispositions.
- Generated `fab-groups.json/csv` is the group-level dataset; `census.json/csv` is the decision-level dataset. The explorer defaults to Fabs: search all members of each physical group, display one matching member per group (representative wins ties), and keep shared record attributes distinct. Other records and projects are separate.
- [Research archive](../research/README.md): dated evidence, baseline hashes, former reviews and migration rationale. Historic files are not regenerated as the live dataset grows.

## Interpreting citations

The citation checks export joins every decision to each exact URL, including PDF page fragments. It distinguishes a primary source of this record, a primary source of a different record and a supplementary source. The result and last read describe the URL. Contract IDs and recent scopes belong to the individual record. The selected fallback can be outside the decision’s citations. A matching contract supports its own anchors only. A text match does not certify production, a specific tool or site availability.

## Release gate

Confirm the latest group count from the generated summary; check all IDs, classifications, source links, ambiguities and remaining coverage. Run unit tests, static build and hosted responsive browser checks. Record actual automated source-check results and unresolved source failures separately. A release must have a versioned changelog, evidence review and reproducible totals; no release should claim saturation until the coverage ledger supports it.

## V2.5.1 evidence maintenance

The [V2.5.1 dossier](../research/v2.5.1/README.md) preserves the 55 incomplete V2.5 source outcomes. The V2.6 registry migrated the exact `source-migrations.json` and `census-overlay.json` to the archived V2.5 row inputs. No classification or count changes were made. Public source verification separates original automated read status, retrieved body, indexed evidence, corroboration and remaining gaps. Historical sources can remain in the research archive without a stale link in the active directory. For subsequent releases edit the active registry and preserve dated decision evidence.
