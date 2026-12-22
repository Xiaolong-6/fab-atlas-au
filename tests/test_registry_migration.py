import copy,json
from pathlib import Path
from unittest import TestCase
from monitoring import contract_sync

class RegistryMigrationTests(TestCase):
    def test_new_source_does_not_invent_observation(self):
        data=json.loads(Path('data/audit.json').read_text())
        facilities=json.loads(Path('data/facilities.json').read_text())
        old=copy.deepcopy(data)
        url='https://example.org/new-evidence'
        facilities[0]['sources'].append(url)
        result=contract_sync.sync(data,facilities,data['monitor']['at'])
        self.assertEqual(data,old)
        self.assertEqual(result['sources'][url]['result'],'not yet checked')
        self.assertIsNone(result['sources'][url]['checked'])
        self.assertEqual(result['runs'][0]['events'][url],'not yet checked')
        self.assertEqual(result['runs'][0]['read'],old['runs'][0]['read'])
        self.assertEqual(result['runs'][1:],old['runs'][:51])
        self.assertFalse(result['runs'][0]['recovery']['attempted'])
