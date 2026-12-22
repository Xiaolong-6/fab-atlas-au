"""Hydrate a fresh checkout, preserving the manifest-pinned audit for offline tests."""
import subprocess
import sys
from scripts import audit_store, ops_store

PINNED = audit_store.ROOT / 'data/.audit-pinned.json'

def main():
    manifest=audit_store.restore()
    raw=audit_store.check_payload(audit_store.AUDIT.read_bytes(),manifest)
    audit_store.atomic_write(PINNED,raw)
    ops_store.restore()
    for module,args in [('monitoring.contract_sync',[]),('maintenance',['--offline']),
                        ('discovery',['--offline']),('discovery.ai_search',['--reconcile'])]:
        subprocess.run([sys.executable,'-B','-m',module,*args],check=True,cwd=audit_store.ROOT)

if __name__=='__main__':main()
