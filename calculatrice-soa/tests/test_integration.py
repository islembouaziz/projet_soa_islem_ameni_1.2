"""Real HTTP integration tests. Start the two services before running this file."""
import unittest
import sys
import xml.etree.ElementTree as ET
import httpx

SOAP = 'http://127.0.0.1:7100/CalculatorService'
REST = 'http://127.0.0.1:8100'
NS = 'https://calceo.fr/ws/'
ENVELOPE = 'http://schemas.xmlsoap.org/soap/envelope/'

def soap_call(a=None,b=None,operation=None,method='calculate'):
    envelope=ET.Element(ET.QName(ENVELOPE,'Envelope'))
    body=ET.SubElement(envelope,ET.QName(ENVELOPE,'Body'))
    action=ET.SubElement(body,ET.QName(NS,method))
    for name,value in [('a',a),('b',b),('operation',operation)]:
        if value is not None:
            ET.SubElement(action,name).text=value
    response=httpx.post(SOAP,content=ET.tostring(envelope),headers={'Content-Type':'text/xml; charset=utf-8','SOAPAction':'""'},timeout=8)
    return response,ET.fromstring(response.content)

def field(root,name):
    return next((node.text for node in root.iter() if node.tag.split('}')[-1]==name),None)

class CalculatorIntegration(unittest.TestCase):
    def test_wsdl_and_registry(self):
        self.assertEqual(httpx.get(REST+'/health').json()['status'],'ready')
        entry=httpx.get(REST+'/registry/CalculatorService').json()
        self.assertEqual(entry['wsdl_url'],SOAP+'?wsdl')
        wsdl=httpx.get(entry['wsdl_url'])
        self.assertEqual(wsdl.status_code,200)
        root=ET.fromstring(wsdl.content)
        self.assertEqual(root.get('targetNamespace'),NS)
        operations=[n.attrib['name'] for n in root.findall('.//{http://schemas.xmlsoap.org/wsdl/}portType/{http://schemas.xmlsoap.org/wsdl/}operation')]
        self.assertIn('calculate',operations)
        response,root=soap_call(method='getStatus')
        self.assertEqual(response.status_code,200)
        self.assertEqual(field(root,'status'),'READY')

    def test_same_decimal_results_on_both_protocols(self):
        cases=[('8','7','add','15'),('8','7','subtract','1'),('8','7','multiply','56'),
               ('8','7','divide','1.142857142857'),('0.1','0.2','add','0.3'),
               ('-12','4','divide','-3'),('999999999999','0.1','multiply','99999999999.9'),
               ('1000000000000','0.000000000001','divide','1000000000000000000000000')]
        for a,b,op,expected in cases:
            with self.subTest(a=a,b=b,op=op):
                rest=httpx.post(REST+'/calculate',json=dict(a=a,b=b,operation=op),timeout=8)
                self.assertEqual(rest.status_code,200,rest.text)
                soap,root=soap_call(a,b,op)
                self.assertEqual(soap.status_code,200,soap.text)
                self.assertEqual(rest.json()['value'],expected)
                self.assertEqual(field(root,'value'),expected)
                self.assertEqual(field(root,'rounded'),'true' if rest.json()['rounded'] else 'false')

    def test_division_by_zero_is_a_fault(self):
        rest=httpx.post(REST+'/calculate',json=dict(a='9',b='0',operation='divide'))
        self.assertEqual(rest.status_code,422)
        self.assertEqual(rest.json()['detail']['code'],'DIVISION_BY_ZERO')
        soap,root=soap_call('9','0','divide')
        self.assertEqual(soap.status_code,500)
        self.assertEqual(field(root,'code'),'DIVISION_BY_ZERO')
        self.assertIsNone(field(root,'value'))

    def test_invalid_inputs_do_not_return_results(self):
        for a,b,op in [('NaN','2','add'),('1','2','unknown'),('1000000000001','2','add'),('1','0.0000000000001','add')]:
            with self.subTest(a=a,b=b,op=op):
                rest=httpx.post(REST+'/calculate',json=dict(a=a,b=b,operation=op))
                self.assertEqual(rest.status_code,422)
                soap,root=soap_call(a,b,op)
                self.assertEqual(soap.status_code,500)
                self.assertTrue(any(n.tag.endswith('Fault') for n in root.iter()))
                self.assertIsNone(field(root,'value'))
        response,root=soap_call(b='2',operation='add')
        self.assertEqual(response.status_code,500)
        self.assertEqual(field(root,'code'),'INVALID_INPUT')

    def test_browser_cors_preflight(self):
        response=httpx.options(SOAP,headers={'Origin':REST,'Access-Control-Request-Method':'POST','Access-Control-Request-Headers':'content-type,soapaction'})
        self.assertEqual(response.status_code,204)
        self.assertEqual(response.headers['access-control-allow-origin'],REST)

if __name__=='__main__':
    unittest.main(testRunner=unittest.TextTestRunner(stream=sys.stdout,verbosity=2))
