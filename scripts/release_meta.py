"""Generate/check README release block and citation from canonical metadata."""
import argparse,json,re
from pathlib import Path
from census import summary

def generate():
    version=json.loads(Path('version.json').read_text())
    s=summary(json.loads(Path('data/facilities.json').read_text()))
    body=f"""<!-- BEGIN GENERATED COVERAGE -->
| Census category | Count |
| :--- | ---: |
| Semiconductor and general micro/nanofabrication | {s['classes']['Semiconductor/general fab']} |
| Specialised micro/nanodevice fabrication | {s['classes']['Specialised device fab']} |
| **Documented physical fab groups** | **{s['documentedFabGroups']}** |
| Total directory records, including non-fab facilities and projects | {s['directoryRecords']} |

*V{version['version']} · {version['date']} · {version['summary']}.*
<!-- END GENERATED COVERAGE -->"""
    path=Path('README.md');old=path.read_text()
    if '<!-- BEGIN GENERATED COVERAGE -->' not in old:
        old=re.sub(r'\| Census category \| Count \|[\s\S]*?\*V[^\n]+\*',body,old,count=1)
    else:old=re.sub(r'<!-- BEGIN GENERATED COVERAGE -->[\s\S]*?<!-- END GENERATED COVERAGE -->',lambda _:body,old,count=1)
    citation=f"""cff-version: 1.2.0
message: "If you use this project, cite the version and access date."
title: "Fab Atlas Australia"
type: software
authors:
  - family-names: Liu
    given-names: Xiaolong
version: "{version['version']}"
date-released: "{version['date']}"
repository-code: "https://github.com/Xiaolong-6/fab-atlas-au"
url: "https://xiaolong-6.github.io/fab-atlas-au/"
"""
    return {path:old,Path('CITATION.cff'):citation}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');a=p.parse_args()
    for path,text in generate().items():
        if a.check:assert path.exists() and path.read_text()==text,f'{path}: run python3 -m scripts.release_meta'
        else:path.write_text(text)
