import unittest
from check import parse,compare

class AuditTest(unittest.TestCase):
    def test_changes(self):
        sample='<main>'+'Optical instruments for research. '*8
        a=parse(sample+'Raman</main>')
        b=parse(sample+'ALD</main>')
        first,kind=compare({},a,'1')
        self.assertEqual(kind,'baseline')
        self.assertEqual(compare(first,parse(sample+'Raman</main><script>noise</script>'),'2')[1],'unchanged')
        changed,kind=compare(first,b,'3')
        self.assertEqual((kind,changed['added'],changed['removed']),('changed',['ALD'],['Raman']))
        missing,kind=compare(changed,{'result':'HTTP 404','http':404},'4')
        self.assertEqual((kind,missing['read']),('missing','3'))
        self.assertEqual(compare(missing,b,'5')[1],'restored')
        self.assertEqual(compare(first,{'result':'HTTP 403','http':403},'6')[1],'unconfirmed')
        self.assertEqual(parse('Just a moment...')['result'],'access check')
        self.assertEqual(parse('<body><script>init()</script></body>')['result'],'unreadable')

    def test_require_correct_facility(self):
        from check import validate
        url='https://anff.org.au/locations/wa-node/'
        intro='<main>WA Node '+'Research services and analysis. '*10
        self.assertNotEqual(validate(url,intro+'</main>')['result'],'ok')
        self.assertEqual(validate(url,intro+'microelectronic device fabrication</main>')['result'],'ok')
        self.assertNotEqual(validate(url,'Access denied '+intro+'microelectronic</main>')['result'],'ok')
