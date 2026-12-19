#!/usr/bin/env python3
"""Generate the V2.4 audit register from the current curated datasets."""

from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def git_value(*args):
    return subprocess.check_output(
        ["git", *args], cwd=ROOT, text=True, stderr=subprocess.DEVNULL
    ).strip()


def write_json(name, data):
    (OUT / name).write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def main():
    facilities = read_json(ROOT / "facilities.json")
    audit = read_json(ROOT / "audit.json")
    existing_facility_review = {}
    if (OUT / "facility-review.json").exists():
        existing_facility_review = {
            row["facilityId"]: row
            for row in read_json(OUT / "facility-review.json")
        }
    existing_hub_review = {}
    if (OUT / "hub-review.json").exists():
        existing_hub_review = {
            f'{row["node"]}:{row["institutionalHub"]}': row
            for row in read_json(OUT / "hub-review.json")
        }
    project_review = {}
    if (OUT / "project-review.json").exists():
        project_review = {
            row["facilityId"]: row
            for row in read_json(OUT / "project-review.json").get("projects", [])
        }
    places_text = (ROOT / "locations.js").read_text(encoding="utf-8")
    places_json = places_text.partition("export const places=")[2]
    places_json = places_json.rstrip().removesuffix(";")
    places = json.loads(places_json)
    existing = [row for row in facilities if row.get("stage") == "Existing"]
    projects = [row for row in facilities if row.get("stage") != "Existing"]
    direct_specs = [
        {"facilityId": row["id"], **spec}
        for row in facilities
        for spec in row.get("specs", [])
    ]

    refs_by_url = defaultdict(list)
    for row in facilities:
        for url in row.get("sources", []):
            refs_by_url[url].append(row["id"])
    for spec in direct_specs:
        refs_by_url[spec["url"]]
    source_register = []
    for url in sorted(refs_by_url):
        state = audit.get("sources", {}).get(url)
        source_register.append({
            "url": url,
            "facilityIds": sorted(set(refs_by_url[url])),
            "auditCoverage": "Monitored" if state else "Not monitored",
            "lastAudit": state,
            "specifications": [
                {
                    "facilityId": spec["facilityId"],
                    "label": spec["label"],
                    "reviewed": spec["reviewed"],
                }
                for spec in direct_specs if spec["url"] == url
            ],
        })

    hubs = defaultdict(set)
    for row in facilities:
        for hub in row.get("hubs", []):
            hubs[(hub["node"], hub["host"])].add(row["id"])
    hub_review = [
        {
            "node": node,
            "institutionalHub": host,
            "facilityIds": sorted(ids),
            "status": existing_hub_review.get(
                f"{node}:{host}", {}
            ).get("status", "Pending"),
        }
        for (node, host), ids in sorted(hubs.items())
    ]

    facility_review = [
        {
            "facilityId": row["id"],
            "name": row["name"],
            "city": row["city"],
            "recordType": "Existing" if row in existing else "Project",
            "currentStage": row["stage"],
            "specificationCount": len(row.get("specs", [])),
            "inventoryEntryCount": sum(
                len(row.get(key, []))
                for key in ("equipment", "optical", "electrical")
            ),
            "hubIds": [
                f'{hub["node"]}:{hub["host"]}' for hub in row.get("hubs", [])
            ],
            "sourceCount": len(row.get("sources", [])),
            "reviewStatus": (
                project_review[row["id"]]["status"]
                if row["id"] in project_review
                else existing_facility_review.get(
                    row["id"], {}
                ).get("reviewStatus", "Pending")
            ),
        }
        for row in facilities
    ]

    source_states = Counter(
        state.get("result", "Unknown")
        for state in audit.get("sources", {}).values()
    )
    latest_run = audit.get("runs", [])[-1] if audit.get("runs") else None
    location_counts = Counter(place.get("kind", "Unknown") for place in places.values())
    reviewed_dates = [
        row["reviewed"] for row in facilities if row.get("reviewed")
    ]
    spec_reviewed_dates = [
        spec["reviewed"]
        for row in facilities
        for spec in row.get("specs", [])
        if spec.get("reviewed")
    ]
    latest_facility_review = max(reviewed_dates) if reviewed_dates else None
    latest_spec_review = max(spec_reviewed_dates) if spec_reviewed_dates else None
    baseline_sha = git_value("rev-parse", "v2.3-baseline")
    baseline_sha = subprocess.check_output(
        ["git", "rev-parse", "--verify", "v2.3-baseline^{}"],
        cwd=ROOT,
        text=True,
    ).strip()
    main_sha = baseline_sha
    remote_sha = subprocess.check_output(
        ["git", "ls-remote", "origin", "refs/heads/main"],
        cwd=ROOT,
        text=True,
    ).split()[0]

    baseline = {
        "schemaVersion": 1,
        "generatedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "branch": git_value("branch", "--show-current"),
        "baselineCommit": main_sha,
        "baselineCommitDate": git_value("show", "-s", "--format=%cI", baseline_sha),
        "remoteMainCommit": remote_sha,
        "remoteMainMatchesBaseline": remote_sha == main_sha,
        "latestFacilityReviewDate": latest_facility_review,
        "latestSpecificationReviewDate": latest_spec_review,
        "counts": {
            "records": len(facilities),
            "existingFacilities": len(existing),
            "projects": len(projects),
            "projectStages": dict(sorted(Counter(
                row["stage"] for row in projects
            ).items())),
            "cities": len({row["city"] for row in facilities}),
            "anffInstitutionalHubs": len(hubs),
            "equipmentInventoryEntries": sum(
                sum(len(row.get(key, [])) for key in (
                    "equipment", "optical", "electrical"
                ))
                for row in existing
            ),
            "technicalSpecificationEntries": len(direct_specs),
            "existingFacilitiesWithSpecifications": sum(
                bool(row.get("specs")) for row in existing
            ),
            "existingFacilitiesWithoutSpecifications": sum(
                not row.get("specs") for row in existing
            ),
            "existingFacilitySpecificationCoveragePercent": round(
                100 * sum(bool(row.get("specs")) for row in existing) / len(existing),
                1,
            ),
            "mappedRecords": len(places),
            "unmappedRecords": len(facilities) - len(places),
            "mapPrecision": dict(sorted(location_counts.items())),
            "uniqueOfficialSourceUrls": len(refs_by_url),
            "sourceUrlsInAudit": len(audit.get("sources", {})),
            "sourceUrlsNotInAudit": sum(
                1 for url in refs_by_url if url not in audit.get("sources", {})
            ),
        },
        "sourceAudit": {
            "latestRecordedRun": latest_run,
            "currentSourceResultCounts": dict(sorted(source_states.items())),
        },
        "notes": [
            "All V2.4 facility, project and hub reviews start as Pending; "
            "V2.3 evidence is not counted as a V2.4 review.",
            "Inventory entries count existing-record equipment, optical and "
            "electrical lists. Technical specifications are counted separately.",
            "Source audit readings describe automated page retrieval, not "
            "manual confirmation that a capability remains current.",
        ],
    }

    failed_sources = [
        {
            "url": item["url"],
            "result": item["lastAudit"].get("result", "Unknown"),
            "checked": item["lastAudit"].get("checked"),
            "facilityIds": item["facilityIds"],
        }
        for item in source_register
        if item["lastAudit"] and item["lastAudit"].get("result") != "ok"
    ]
    not_monitored = [
        {
            "url": item["url"],
            "facilityIds": item["facilityIds"],
        }
        for item in source_register if item["auditCoverage"] == "Not monitored"
    ]
    unresolved = {
        "schemaVersion": 1,
        "generatedAt": baseline["generatedAt"],
        "status": "Baseline only; V2.4 research not yet started",
        "items": [
            {
                "type": "Existing facility review",
                "count": len(existing),
                "status": "Pending",
                "facilityIds": [row["id"] for row in existing],
            },
            {
                "type": "Existing facilities without technical specifications",
                "count": baseline["counts"]["existingFacilitiesWithoutSpecifications"],
                "status": "Pending",
                "facilityIds": [
                    row["id"] for row in existing if not row.get("specs")
                ],
            },
            {
                "type": "Existing facilities with specifications requiring re-audit",
                "count": baseline["counts"]["existingFacilitiesWithSpecifications"],
                "status": "Pending",
                "facilityIds": [
                    row["id"] for row in existing if row.get("specs")
                ],
            },
            {
                "type": "Project status review",
                "count": len(projects),
                "status": "Pending",
                "facilityIds": [row["id"] for row in projects],
            },
            {
                "type": "ANFF institutional hub review",
                "count": len(hubs),
                "status": "Pending",
                "hubIds": [f"{node}:{host}" for node, host in sorted(hubs)],
            },
            {
                "type": "Official source audit failures",
                "count": len(failed_sources),
                "status": "Needs review",
                "sources": failed_sources,
            },
            {
                "type": "Official sources not included in automated audit",
                "count": len(not_monitored),
                "status": "Needs review",
                "sources": not_monitored,
            },
        ],
    }
    if (OUT / "unresolved.json").exists():
        unresolved = read_json(OUT / "unresolved.json")
        unresolved["generatedAt"] = baseline["generatedAt"]
        unresolved["items"][0]["count"] = len(existing)
        unresolved["items"][0]["facilityIds"] = [row["id"] for row in existing]
        unresolved["items"][1]["count"] = baseline["counts"]["existingFacilitiesWithoutSpecifications"]
        unresolved["items"][1]["facilityIds"] = [
            row["id"] for row in existing if not row.get("specs")
        ]
        unresolved["items"][2]["count"] = baseline["counts"]["existingFacilitiesWithSpecifications"]
        unresolved["items"][2]["facilityIds"] = [
            row["id"] for row in existing if row.get("specs")
        ]
        unresolved["items"][3]["count"] = len(projects)
        unresolved["items"][3]["facilityIds"] = [row["id"] for row in projects]
        unresolved["items"][4]["count"] = len(hubs)
        unresolved["items"][4]["hubIds"] = [
            f"{node}:{host}" for node, host in sorted(hubs)
        ]

    change_summary = {
        "schemaVersion": 1,
        "generatedAt": baseline["generatedAt"],
        "baselineCommit": main_sha,
        "implementationStatus": "Baseline and investigation registers only",
        "dataClaimsAdded": 0,
        "recordsResearched": 0,
        "changes": [
            "Captured the current facilities, specifications, inventory, hub, "
            "location and source-audit counts.",
            "Created Pending review registers for all facilities, projects "
            "and ANFF institutional hubs.",
        ],
    }
    if (OUT / "change-summary.json").exists():
        change_summary = read_json(OUT / "change-summary.json")
        change_summary["generatedAt"] = baseline["generatedAt"]
        change_summary["baselineCommit"] = main_sha

    write_json("baseline.json", baseline)
    write_json("facility-review.json", facility_review)
    write_json("hub-review.json", hub_review)
    write_json("source-register.json", source_register)
    write_json("unresolved.json", unresolved)
    write_json("change-summary.json", change_summary)


if __name__ == "__main__":
    main()
