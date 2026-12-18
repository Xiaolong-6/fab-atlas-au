# Fab Atlas Australia

[Explore the directory](https://xiaolong-6.github.io/fab-atlas-au/) · [Weekly checks](https://github.com/Xiaolong-6/fab-atlas-au/actions/workflows/audit.yml)

Run locally with `python3 -m http.server 8000` and open http://localhost:8000. Test with `python3 -B -m unittest`.

- facilities.json contains curated records and manual review dates. Update reviewed only after checking the relevant sources. Empty fields mean unknown.
- check.py checks unique official HTML sources every Sunday at 22:17 UTC (Monday morning in Australia). Run manually from Actions → Fab Atlas updates → Run workflow on main.
- audit.json stores the last successful text fingerprints, selected keywords and up to 52 reports. Initial readings establish a baseline. No third-party page text is republished. Text changes and term differences require review, including changes to unrelated content. The checker cannot read JavaScript-only pages reliably, PDFs or protected pages.
- A failed request preserves the previous fingerprint. If no pages are readable the check fails without publishing. See Actions for failures. A 404 or 410 flags a missing link, not a closed facility.
- index.html, data.js and app.js render the directory and reports. The workflow publishes these files and the two JSON files using GitHub Pages. Pushes to main publish without fetching sites. Scheduled and manual runs also commit the report. No API key required.

### Dynamic sources

The hosted audit uses Playwright with the runner's installed Chrome and a fresh context per host. Targeted records must contain matching page-specific phrases. Access errors stay unconfirmed. Separate supporting documents for CSIRO, QUT and BluGlass have their own results and never count as a successful primary check. PDF comparisons cover the first ten pages using pdftotext. They are historical context only.

To rerun on a checker change include `[audit]` in the commit message, or use Run workflow. To reproduce locally use Chrome, Playwright 1.56.0 and poppler-utils.

### Projects

Existing records describe documented facilities. Projects use separate stage, highlight, milestones and planned fields. Do not copy planned processes into fabrication or equipment without evidence of commissioning. The weekly audit monitors source text and flags differences. Review dated project sources before changing stages. The QSi AIP plan is read with pdftotext and checked for the project and location.

### National survey · 18 December 2026

The directory covers six states, the ACT and NT. Use **ANFF hubs** to trace the 22 institutional memberships to operator records and official node pages. The eight nodes are ACT (1), Materials (2), NSW (3), OptoFab (4), QLD (2), SA (2), VIC (7) and WA (1). Memberships are keyed by node and institution. The University of Sydney covers two memberships in a single directory record. UQ offers several services at one institutional hub. Shared platforms are not additive tool inventories.

The About panel describes the screening scope. The eight specialisations distinguish direct fabrication from supporting capabilities. Public evidence varies. The weekly checker flags source changes and does not discover new records or decide project status automatically. The source list is broader than the semiconductor fabrication subset. Select a specialisation or node to narrow the results.

References include the [2026 ANFF Casebook](https://anff.org.au/wp-content/uploads/2026/10/ANFF-2026-Casebook.pdf#page=4), [ANFF network](https://anff.org.au/location/) and [national semiconductor infrastructure map](https://www.ansto.gov.au/media/9687/download#page=14). Each record has operator or government references.
