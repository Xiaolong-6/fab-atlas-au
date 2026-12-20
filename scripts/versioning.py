"""Release metadata and independent, numeric persisted-state schema versions."""
import json
from pathlib import Path

META = json.loads((Path(__file__).resolve().parents[1] / 'version.json').read_text())

def snapshot_fields(kind):
    return {'version': META['version'], 'schemaVersion': META['schemas'][kind]}

def verify_schema(state, kind):
    # Release versions are provenance, not a compatibility gate.
    assert type(state.get('schemaVersion')) is int and state['schemaVersion'] == META['schemas'][kind], f'Unsupported {kind} schema'
