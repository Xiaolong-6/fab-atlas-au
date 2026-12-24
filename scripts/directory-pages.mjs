import { correction } from '../src/exports.js'
import { completeDatasets } from '../src/insights.js'
import { esc } from '../src/text.js'
import { updateSections } from '../src/updates.js'
import { hubsPage } from './hubs.mjs'
import { report } from './resources.mjs'

const selection = `<p class="needsJS" id="selectionSummary" role="status">Loading explorer results…</p>`

export function buildDirectoryPages({ page, records, runs, versioned }) {
  const script = (name) => `<script type="module" src="../${versioned(name)}"></script>`
  page(
    'hubs/',
    'ANFF hubs',
    'Browse Australian National Fabrication Facility nodes, host institutions and facility records.',
    hubsPage(records)
  )
  const latest = runs[0]
  const changes = Object.values(latest.events).filter((value) => value === 'changed').length
  page(
    'updates/',
    'Source updates',
    'Browse dated checks for changes to source websites.',
    `<h1>Source updates</h1>
     <p>Expand a check to see which source pages changed and which ones need review.</p>
     <div class="totals">
       <div><b>${latest.total}</b>Sources in latest check</div>
       <div><b>${latest.read}</b>Readable</div>
       <div><b>${changes}</b>Changed</div>
       <div><b>${runs.length}</b>Snapshots</div>
     </div>
     <div class="actions">
       <a data-selection href="../monitor/">Facility monitoring →</a>
       <a data-selection href="../sources/">Source review archive →</a>
       <a data-selection href="../maintenance/">Maintenance →</a>
     </div>` +
      report(updateSections(runs)) +
      script('updates.js')
  )
  page(
    'data/',
    'Data & stats',
    'Explore the distribution of selected directory records, review edits and suggest corrections.',
    `<h1>Data &amp; stats</h1>
     ${selection}
     <div class="actions">
       <a data-selection href="../">Edit filters →</a>
       <a data-selection href="../downloads/">Download results →</a>
       <a data-selection href="../census/">Fab census and counting rules →</a>
     </div>` +
      report([
        {
          id: 'overview',
          title: 'Overview',
          body: `<div id="stats"></div><noscript>Enable JavaScript for charts based on your filters.</noscript>`,
        },
        {
          id: 'history',
          title: 'Directory history',
          body: `<p>Edits to these records across the last 100 dataset revisions since permanent IDs were introduced.</p>
            <div class="needsJS" id="revisions">Loading history…</div>
            <div class="actions">
              <a href="https://github.com/Xiaolong-6/fab-atlas-au/commits/main/data/facilities.json" target="_blank" rel="noopener">All dataset commits ↗</a>
              <a data-selection href="../updates/">Source updates →</a>
              <a data-selection href="../sources/">Source review archive →</a>
            </div>`,
        },
        {
          id: 'contribute',
          title: 'Contribute',
          body: `<p class="needsJS" id="correctionHint">Choose a listing to correct or suggest a new facility.</p>
            <p>Include a dated official source. Review your draft before submitting it as a public GitHub issue.</p>
            <select hidden aria-label="Facility to correct" id="fixRecord"></select>
            <div class="actions">
              <a hidden target="_blank" rel="noopener" id="issue">Report an error ↗</a>
              <a target="_blank" rel="noopener" href="${esc(correction())}">Suggest a facility ↗</a>
            </div>`,
        },
      ]) +
      script('insights.js')
  )
  page(
    'downloads/',
    'Downloads',
    'Export filtered facilities and equipment or download the complete Fab Atlas datasets.',
    `<h1>Downloads</h1>
     ${selection}
     <div class="actions">
       <a data-selection href="../">Edit filters →</a>
       <a data-selection href="../data/">Data &amp; stats →</a>
     </div>` +
      report([
        {
          id: 'selection',
          title: 'Current selection',
          body: `<div id="filteredExports"></div><noscript>Enable JavaScript for filtered exports or use the complete datasets below.</noscript>`,
        },
        {
          id: 'datasets',
          title: 'Complete datasets',
          body:
            '<p>These files contain all records, regardless of your filters.</p>' +
            completeDatasets(),
        },
      ]) +
      script('insights.js')
  )
}
