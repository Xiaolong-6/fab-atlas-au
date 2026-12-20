import json
from pathlib import Path
from .model import summary
print(json.dumps(summary(json.loads((Path(__file__).resolve().parents[1]/'data/facilities.json').read_text())),indent=2))
