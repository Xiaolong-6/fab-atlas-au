# V2.5.2 — Automated monitoring

Base: V2.5.1 commit `bda335e834b9ab6503c5e3e86bc4fe7e72d1d91b`. [Frozen baseline](baseline.json) records the exact 223 primary source outcomes (170 readable, 53 incomplete). The existing 89 directory records (78 existing, 11 project) and 44 provisionally documented fab groups remain unchanged.

## Objectives

- All permanent IDs have named, independently evaluated evidence contracts.
- Source accessibility, facility-specific public evidence, documentary evidence and real-world availability are kept distinct.
- Supplementary routes are separately audited; shared documents cannot inherit another facility's successful match.
- Bounded transient network retries, PDF OCR fallback, respectful backoff, persistent failure state.
- Machine-readable review queue and public facility monitoring report with traceable sources.
- Candidate network and browser verification before deployment.

Methodology and registry: [monitoring/README.md](../../monitoring/README.md), [contracts.json](../../monitoring/contracts.json). The baseline is immutable; the generated audit/report is the latest run. A matching dated announcement does not verify operations; no status/capability changes are made by this release. New facilities or material changes require review.
