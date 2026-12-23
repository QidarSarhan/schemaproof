"""Unsupported comparisons must produce visible warnings without a compatibility verdict."""
import copy
import unittest

from test_schemaproof import document, ss


class EngineOmissionWarnings(unittest.TestCase):
    def setUp(self):
        self.old = document()
        self.new = copy.deepcopy(self.old)

    def operation(self, doc):
        return doc['paths']['/orders/{id}']['get']

    def warnings(self):
        report = ss.compare(self.old, self.new)
        self.assertEqual(report['additions'], [])
        self.assertTrue(report['findings'])
        for finding in report['findings']:
            self.assertEqual((finding['rule'], finding['severity']), ('SS-90', 'warn'))
            self.assertIn('construct not compared', finding['message'])
        return report['findings']

    def test_omission_query_deletion_and_relocation(self):
        for replacement in ([], [{'in': 'header', 'name': 'limit', 'schema': {'type': 'integer'}}]):
            with self.subTest(replacement=replacement):
                self.operation(self.new)['parameters'] = replacement
                self.assertEqual([f['location'] for f in self.warnings()], ['parameter query limit'])

    def test_omission_path_parameters_and_overrides_stay_quiet(self):
        self.old['paths']['/orders/{id}']['parameters'] = copy.deepcopy(self.operation(self.old)['parameters'])
        self.new = copy.deepcopy(self.old)
        self.operation(self.new)['parameters'] = []
        self.assertEqual(ss.compare(self.old, self.new)['findings'], [])

    def test_omission_response_header_deletion_and_wildcard(self):
        self.operation(self.old)['responses']['200']['headers'] = {'X-Token': {'schema': {'type': 'string'}}}
        self.assertEqual(self.warnings()[0]['location'], 'response 200 headers')
        self.operation(self.new)['responses']['2XX'] = self.operation(self.new)['responses'].pop('200')
        self.assertEqual(self.warnings()[0]['location'], 'response 200 headers')

    def test_omission_referenced_response_headers(self):
        response = self.operation(self.old)['responses']['200']
        response['headers'] = {'X-Token': {'schema': {'type': 'string'}}}
        self.old['components']['responses'] = {'Ok': response}
        self.operation(self.old)['responses']['200'] = {'$ref': '#/components/responses/Ok'}
        self.assertEqual(self.warnings()[0]['location'], 'response 200 headers')

    def test_omission_security_addition_removal_and_inheritance(self):
        for before, after in (([], [{'auth': []}]), ([{'auth': []}], [])):
            with self.subTest(before=before):
                self.old['security'], self.new['security'] = before, after
                self.assertEqual(self.warnings()[0]['location'], 'security')
        self.operation(self.old)['security'] = []
        self.operation(self.new)['security'] = []
        self.assertEqual(ss.compare(self.old, self.new)['findings'], [])

    def test_omission_security_override_removed(self):
        self.old['security'] = self.new['security'] = [{'auth': []}]
        self.operation(self.old)['security'] = []
        self.assertEqual(self.warnings()[0]['location'], 'security')

    def test_omission_callback_payload_change(self):
        self.operation(self.old)['callbacks'] = {'done': {'{$request.body#/url}': {'post': {'responses': {'200': {'description': 'ok'}}}}}}
        self.new = copy.deepcopy(self.old)
        self.operation(self.new)['callbacks']['done']['{$request.body#/url}']['post']['requestBody'] = {'required': True}
        self.assertEqual(self.warnings()[0]['location'], 'callbacks')

    def test_omission_webhook_without_paths(self):
        self.old = {'openapi': '3.1.0', 'webhooks': {'event': {'post': {'responses': {}}}}}
        self.new = {'openapi': '3.1.0'}
        self.assertEqual(self.warnings()[0]['op'], 'webhooks')

    def test_omission_unchanged_constructs_and_ignore(self):
        self.old['security'] = [{'auth': []}]
        self.operation(self.old)['callbacks'] = {'done': {}}
        self.operation(self.old)['responses']['200']['headers'] = {'X-Token': {}}
        self.old['webhooks'] = {'event': {}}
        self.new = copy.deepcopy(self.old)
        self.assertEqual(ss.compare(self.old, self.new), {'findings': [], 'additions': []})
        self.new['webhooks'] = {}
        self.assertEqual(ss.compare(self.old, self.new, ['SS-90']), {'findings': [], 'additions': []})


if __name__ == '__main__':
    unittest.main()
