# Australian Fab census — V2.5 candidate

As of 19 December 2026. V2.4 is pinned at commit `c5950840d6e3ad7e5d1a6b63d76538b1dae0820d`. This is a first documentary census pass, not an assertion of exhaustive coverage. The purpose is to inventory physical semiconductor and micro/nanodevice fabrication infrastructure in Australia, including non-ANFF, privately operated and specialised facilities. No operator was contacted.

## Counting rules

Count documented existing fabrication facility **groups**. One group is an identifiable local fabrication operation or cluster where the surviving evidence does not justify splitting the physical laboratories. A campus can have multiple genuinely separate processing facilities. An ANFF affiliation, research team, shared service, contract or machine count does not itself constitute another facility.

- Semiconductor/general fab: onshore semiconductor growth or device/multiprocess micro/nanofabrication facility.
- Specialised device fab: onshore PV, microfluidic, optical microstructure, sensor or similar device fabrication infrastructure.
- Process services: individual patterning, coating, irradiation or implantation capabilities remain visible separately.
- Packaging/assembly, testing/characterisation and upstream materials are separate categories. Projects, historical closures and unresolved identities or operation are excluded from the operating fab subtotal.
- Where physical overlap is uncertain, use the surviving documented group provisionally and flag the possible duplicate. The number of groups is not an exact count of rooms, machines, companies or semiconductor foundries. Some grouped operations contain multiple cleanrooms.

The 2026 [National Semiconductor Roadmap](https://www.ansto.gov.au/media/9687/download?inline=#page=14), figure 3.2, is a cross-check. Its core infrastructure labels are already represented in V2.4 (including projects and support services); it also notes the late-2024 Bosch Melbourne closure. The directory uses a broader fabrication scope, but does not expand into the general semiconductor supply chain.

## Checkpoint files

- [Review](census-review.json): a decision with rationale, group ID and source URLs for each of the 83 candidate records. The 78 existing baseline decisions are based on the V2.4 evidence review with targeted follow-up. Some sources in those rows establish only the original scope. New evidence is separately registered.
- [New records](new-records.json): five previously unlisted existing manufacturing/device lab listings or services. CSIRO Lindfield is retained in the follow-up register because its continuing physical cleanroom operation is not confirmed. Modular Photonics is an existing operator, co-located with OptoFab Macquarie, with independent physical infrastructure unresolved. Hendon is classified as backend/hybrid manufacturing pending front-end evidence.
- [Follow-up](follow-up.json): excluded and unresolved leads, historical closure, possible same-site identities, evidence and follow-up question.
- [Discovery log](discovery-log.json): institution-targeted and commercial search query/result URLs, including limited/irrelevant results. A search with no match is not proof of no fab. Search results may be indexed rather than live page text.
- [Summary](summary.json): derived counts. Run `python3 research/v2.5/summarise.py` and `python3 -B -m unittest`.

Current candidate totals are 83 directory rows, 11 project rows and 72 non-project records. There are 37 provisionally counted fab groups (17 semiconductor/general and 20 specialised), four aliases or possible duplicates, and seven unresolved non-project records. This is a conservative classification in the existing directory, not a census of every Australian fab. Dedicated process-only facilities are reported separately (12). Do not use any of these figures as an estimate of all operating fabs in Australia.

## Remaining work

Complete a systematic institution-by-institution and state-by-state verification beyond this first search pass. Resolve overlap using operator-specific room/building or dedicated equipment evidence and confirm historical listings. Check new official source links in the hosted audit, qualify any indexed-only evidence, and add geographic pins only when reliable coordinates are identified. The new source URLs are awaiting automatic checks; the V2.4 audit snapshot is preserved. The production branch remains V2.4 until this candidate passes checks and evidence ambiguities are bounded.
