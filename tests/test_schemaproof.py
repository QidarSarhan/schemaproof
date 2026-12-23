"""Run with python3 -m unittest discover -s tests. No third party dependencies."""
import copy
import importlib.util
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[1] / 'skills/schemaproof/scripts/schemaproof.py'
SPEC = importlib.util.spec_from_file_location('schemaproof', str(SCRIPT))
ss = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ss)


class InputBoundaryTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.spec = self.root / 'spec.json'
        self.spec.write_bytes(b'{"openapi": "3.0.3", "paths": {}}')
        self.client = self.root / 'client'
        self.client.mkdir()

    def assert_input_error(self, message):
        stderr = io.StringIO()
        stdout = io.StringIO()
        with redirect_stderr(stderr), redirect_stdout(stdout):
            result = ss.main(['diff', str(self.spec), str(self.spec), '--client',
                              str(self.client), '--fail-on', 'never'])
        self.assertEqual(result, 2)
        self.assertIn(message, stderr.getvalue())
        self.assertEqual(stdout.getvalue(), '')

    def test_oversized_spec_exits_with_input_error(self):
        with self.spec.open('ab') as stream:
            stream.truncate(ss.MAX_SPEC_BYTES + 1)
        self.assert_input_error('spec.json: exceeds the 20 MiB size limit')

    def test_oversized_client_exits_with_input_error(self):
        with (self.client / 'model.ts').open('wb') as stream:
            stream.truncate(ss.MAX_CLIENT_BYTES + 1)
        self.assert_input_error('model.ts: exceeds the 1 MiB size limit')

    def test_read_is_bounded_even_when_size_metadata_is_stale(self):
        data = (self.client / 'model.ts')
        data.write_bytes(b'abcd')
        stale = mock.Mock(st_mode=os.stat(data).st_mode, st_size=3,
                          st_ino=os.stat(data).st_ino, st_dev=os.stat(data).st_dev)
        with mock.patch.object(ss.os, 'fstat', return_value=stale):
            with self.assertRaisesRegex(ValueError, 'size limit'):
                ss.read_input(data, 3)
            self.assertEqual(ss.read_input(data, 4), b'abcd')

    def test_client_symlink_outside_scan_root_is_rejected(self):
        outside = self.root / 'outside.ts'
        outside.write_text('interface Order { id: string }', encoding='utf-8')
        try:
            (self.client / 'model.ts').symlink_to(outside)
        except (OSError, NotImplementedError) as error:
            self.skipTest('symlink creation unavailable: {}'.format(error))
        self.assert_input_error('model.ts: resolves outside client directory')

    @unittest.skipUnless(hasattr(os, 'mkfifo'), 'requires FIFO support')
    def test_nonregular_client_file_is_rejected(self):
        os.mkfifo(self.client / 'pipe.ts')
        self.assert_input_error('pipe.ts: expected a regular file')


def document():
    return {'openapi': '3.0.3', 'paths': {'/orders/{id}': {'get': {
        'parameters': [{'in': 'query', 'name': 'limit', 'schema': {'type': 'integer'}}],
        'requestBody': {'content': {'application/json': {'schema': {
            'type': 'object', 'properties': {'status': {'type': 'string', 'enum': ['open', 'cancelled']}}
        }}}},
        'responses': {'200': {'content': {'application/json': {'schema': {
            '$ref': '#/components/schemas/Order'
        }}}}}
    }}}, 'components': {'schemas': {'Order': {
        'type': 'object', 'required': ['id', 'order_id'], 'properties': {
            'id': {'type': 'string'}, 'order_id': {'type': 'string'},
            'address': {'type': 'object', 'properties': {'street': {'type': 'string'}}}
        }
    }}}}


class SchemaProofTests(unittest.TestCase):
    def setUp(self):
        self.old = document()
        self.new = copy.deepcopy(self.old)

    def operation(self, doc):
        return doc['paths']['/orders/{id}']['get']

    def model(self, doc):
        return doc['components']['schemas']['Order']

    def rules(self):
        return [f['rule'] for f in ss.compare(self.old, self.new)['findings']]

    def test_catalog_and_unchanged_negative_for_all_rules(self):
        self.assertEqual(set(ss.RULES), set(ss.FIXES))
        self.assertEqual(set(ss.RULES), set(ss.DOCS))
        self.assertEqual(ss.compare(self.old, self.new), {'findings': [], 'additions': []})
        for rule in ss.RULES:
            self.assertNotIn(rule, self.rules())

    def test_operation_removal_and_addition(self):
        self.new['paths']['/customers'] = self.new['paths'].pop('/orders/{id}')
        report = ss.compare(self.old, self.new)
        self.assertEqual(report['findings'][0]['rule'], 'SS-01')
        self.assertEqual(report['additions'][0]['rule'], 'SS-12')
        self.assertIn('INFO SS-12', ss.render(report, 'text'))
        self.assertIn('1 info', ss.render(report, 'text'))
        self.assertIn('## additions', ss.render(report, 'markdown'))

    def test_removed_nested_property(self):
        del self.model(self.new)['properties']['address']['properties']['street']
        self.assertIn('SS-02', self.rules())

    def test_type_and_format(self):
        self.model(self.new)['properties']['id']['type'] = 'integer'
        self.assertIn('SS-03', self.rules())
        self.new = copy.deepcopy(self.old)
        self.model(self.new)['properties']['id']['format'] = 'uuid'
        self.assertIn('SS-03', self.rules())

    def test_required_parameter_and_request_properties(self):
        op = self.operation(self.new)
        op['parameters'][0]['required'] = True
        op['parameters'].append({'in': 'query', 'name': 'customer', 'required': True, 'schema': {'type': 'string'}})
        schema = op['requestBody']['content']['application/json']['schema']
        schema['required'] = ['status', 'invoice']
        schema['properties']['invoice'] = {'type': 'string'}
        self.assertEqual(self.rules().count('SS-04'), 4)

    def test_enum_narrowing_and_expansion(self):
        schema = self.operation(self.new)['requestBody']['content']['application/json']['schema']
        schema['properties']['status']['enum'] = ['open']
        self.assertIn('SS-05', self.rules())
        self.model(self.old)['properties']['id']['enum'] = ['a']
        self.model(self.new)['properties']['id']['enum'] = ['a', 'b']
        self.assertIn('SS-08', self.rules())

    def test_parameter_enum_and_type(self):
        self.operation(self.old)['parameters'][0]['schema']['enum'] = [1, 2]
        self.operation(self.new)['parameters'][0]['schema'] = {'type': 'string', 'enum': [1]}
        self.assertIn('SS-03', self.rules())
        self.assertIn('SS-05', self.rules())

    def test_response_presence_nullable(self):
        self.model(self.new)['required'].remove('id')
        self.model(self.new)['properties']['order_id']['type'] = ['string', 'null']
        self.assertEqual(self.rules().count('SS-06'), 2)

    def test_nullable_equivalence(self):
        self.model(self.old)['properties']['id']['nullable'] = True
        self.model(self.new)['properties']['id']['type'] = ['null', 'string']
        self.assertEqual(self.rules(), [])

    def test_status_removed(self):
        responses = self.operation(self.new)['responses']
        responses['201'] = responses.pop('200')
        self.assertIn('SS-07', self.rules())

    def test_union_opaque(self):
        for doc in (self.old, self.new):
            self.model(doc)['properties']['id'] = {'oneOf': [{'type': 'string'}]}
        self.model(self.new)['properties']['id']['oneOf'].append({'type': 'integer'})
        self.assertEqual(self.rules(), ['SS-08'])

    def test_rename(self):
        props = self.model(self.new)['properties']
        props['orderId'] = props.pop('order_id')
        report = ss.compare(self.old, self.new)
        rename = next(f for f in report['findings'] if f['rule'] == 'SS-09')
        self.assertEqual(rename['severity'], 'error')
        self.assertNotIn('SS-02', self.rules())
        self.assertEqual(rename['schema_name'], 'Order')

    def test_media_removed_both_sides(self):
        self.operation(self.new)['requestBody']['content'] = {}
        self.operation(self.new)['responses']['200']['content'] = {}
        self.assertEqual(self.rules().count('SS-10'), 2)

    def test_deprecations_and_optional_addition(self):
        self.operation(self.new)['deprecated'] = True
        self.model(self.new)['properties']['id']['deprecated'] = True
        self.model(self.new)['properties']['customer'] = {'type': 'string'}
        self.assertEqual(self.rules().count('SS-11'), 2)
        self.assertEqual(len(ss.compare(self.old, self.new)['additions']), 1)

    def test_external_reference(self):
        self.model(self.new)['properties']['id'] = {'$ref': 'other.json#/Invoice'}
        self.assertIn('SS-90', self.rules())
        self.assertNotIn('SS-03', self.rules())

    def test_opaque_boundary_does_not_remove_children(self):
        self.model(self.new)['properties']['address'] = {'$ref': 'address.json'}
        self.assertNotIn('SS-02', self.rules())

    def test_rules_explain_and_bad_input(self):
        for args in (['rules'], ['explain', 'SS-09']):
            with redirect_stdout(io.StringIO()):
                self.assertEqual(ss.main(args), 0)
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(ss.main(['diff', 'missing-old.json', 'missing-new.json']), 2)

    def test_extension_detection(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for suffix, contents in (('.json', json.dumps(self.old)), ('.data', json.dumps(self.old)),
                                     ('.yml', 'openapi: 3.0.3\npaths: {}\n'),
                                     ('.yaml', 'openapi: 3.1.0\npaths: {}\n')):
                path = root / ('api' + suffix)
                path.write_text(contents, encoding='utf-8')
                self.assertTrue(ss.load_document(str(path))['openapi'].startswith('3.'))

    def test_allof_cycle_pointer_and_arrays(self):
        self.old['components']['schemas']['A/B~C'] = {'type': 'string'}
        model = self.model(self.old)
        model['allOf'] = [{'properties': {'invoice': {'$ref': '#/components/schemas/A~1B~0C'}}, 'required': ['invoice']}]
        model['properties']['next'] = {'$ref': '#/components/schemas/Order'}
        model['properties']['items'] = {'type': 'array', 'items': {'type': 'object', 'properties': {'id': {'type': 'integer'}}}}
        resolver = ss.Resolver(self.old, lambda ref: None)
        flat = ss.flatten({'$ref': '#/components/schemas/Order'}, resolver)
        self.assertTrue(flat['invoice']['required'])
        self.assertEqual(flat['next']['type'], '__recursive__')
        self.assertIn('items[].id', flat)

    def test_path_parameter_rename(self):
        self.new['paths']['/orders/{orderId}'] = self.new['paths'].pop('/orders/{id}')
        self.assertEqual(self.rules(), [])

    def test_yaml_happy(self):
        value = ss.load_yaml('''---
openapi: '3.1.0'
paths: {}
list:
  - name: "customer" # comment
    required: true
    values: [1, 2.5, null, ~, false, 'a,b']
  - name: invoice
text: |
  hello # literal
  world
fold: >
  one
  two
flow: {key: value, quoted: 'it''s fine'}
''')
        self.assertEqual(value['list'][0]['values'], [1, 2.5, None, None, False, 'a,b'])
        self.assertEqual(value['text'], 'hello # literal\nworld\n')
        self.assertEqual(value['fold'], 'one two\n')
        self.assertEqual(value['flow']['quoted'], "it's fine")
        self.assertEqual(ss.load_yaml('a:\n    b: 1\n')['a']['b'], 1)

    def test_yaml_rejections(self):
        cases = ['a: &anchor value', 'a: *alias', 'a: !tag value', 'a: 1\n---\nb: 2',
                 'a:\n\tb: 1', '<<: {a: b}', 'a: {<<: value}', '%YAML 1.2', 'a: [one,\n two]']
        for source in cases:
            with self.subTest(source=source):
                with self.assertRaisesRegex(ValueError, 'unsupported YAML construct at line .*convert with a YAML to JSON tool'):
                    ss.load_yaml(source)

    def test_cli_and_utf8(self):
        self.model(self.old)['properties']['الاسم'] = {'type': 'string'}
        with tempfile.TemporaryDirectory() as directory:
            old = Path(directory) / 'old.json'
            new = Path(directory) / 'new.json'
            old.write_text(json.dumps(self.old, ensure_ascii=False), encoding='utf-8')
            new.write_text(json.dumps(self.new), encoding='utf-8')
            def run(extra):
                output = io.StringIO()
                with redirect_stdout(output), redirect_stderr(io.StringIO()):
                    code = ss.main(['diff', str(old), str(new)] + extra)
                return code, output.getvalue()
            code, output = run(['--format', 'json'])
            self.assertEqual(code, 1)
            self.assertIn('الاسم', output)
            self.assertEqual(json.loads(output)['findings'][0]['rule'], 'SS-02')
            self.assertEqual(run(['--fail-on', 'never'])[0], 0)
            self.assertEqual(run(['--ignore', 'SS-02'])[0], 0)
            new.write_text('{', encoding='utf-8')
            self.assertEqual(run([])[0], 2)
            new.write_text(json.dumps(self.old), encoding='utf-8')
            self.assertEqual(run([])[0], 0)
            self.model(self.old)['properties']['id']['nullable'] = True
            new.write_text(json.dumps(self.old), encoding='utf-8')
            self.assertEqual(run([])[0], 1)  # a response that may now be null breaks null-safe clients
            self.assertEqual(run(['--fail-on', 'never'])[0], 0)

    def test_client_trace_high_low_and_comments(self):
        del self.model(self.new)['properties']['order_id']
        report = ss.compare(self.old, self.new)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'order.dart').write_text("class OrderModel {\n final String order_id;\n x = json['order_id'];\n x.order_id; // comment\n // json['order_id']\n}\n", encoding='utf-8')
            (root / 'other.ts').write_text("const x = {'order_id': 'x'};\nx.order_id;\n", encoding='utf-8')
            (root / 'node_modules').mkdir()
            (root / 'node_modules' / 'skip.js').write_text("'order_id'", encoding='utf-8')
            ss.trace_clients(report, [directory])
        hits = report['findings'][0]['clients']
        self.assertEqual(sum(h['confidence'] == 'high' for h in hits), 3)
        self.assertEqual(sum(h['confidence'] == 'low' for h in hits), 1)

    def test_trace_cap(self):
        del self.model(self.new)['properties']['order_id']
        report = ss.compare(self.old, self.new)
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory) / 'uses.ts').write_text("'order_id'\n" * 55, encoding='utf-8')
            ss.trace_clients(report, [directory])
        self.assertEqual(len(report['findings'][0]['clients']), 50)
        self.assertEqual(report['findings'][0]['clients_more'], 5)



def small(schema, request=False, components=None, version='3.1.0'):
    """A one-operation document holding `schema` as the request or response body."""
    body = {'content': {'application/json': {'schema': schema}}}
    operation = {'requestBody': body, 'responses': {'200': {'description': 'ok'}}} if request else {'responses': {'200': dict(body, description='ok')}}
    document = {'openapi': version, 'paths': {'/x': {'post' if request else 'get': operation}}}
    if components:
        document['components'] = {'schemas': components}
    return document


def rules_of(old, new, ignore=()):
    return [f['rule'] for f in ss.compare(old, new, ignore)['findings']]


class ReviewRegressions(unittest.TestCase):
    """Regression cases for specification comparisons and client tracing."""

    def test_allof_branches_combine_enum_constraints(self):
        old = {'allOf': [{'properties': {'x': {'enum': ['a', 'b']}}}, {'properties': {'x': {'type': 'string'}}}]}
        new = {'allOf': [{'properties': {'x': {'enum': ['a']}}}, {'properties': {'x': {'type': 'string'}}}]}
        self.assertEqual(rules_of(small(old, True), small(new, True)), ['SS-05'])

    def test_changes_behind_union_references_are_seen(self):
        union = {'oneOf': [{'$ref': '#/components/schemas/A'}]}
        a = {'A': {'type': 'object', 'properties': {'id': {'type': 'string'}}}}
        b = {'A': {'type': 'object', 'properties': {}}}
        self.assertEqual(rules_of(small(union, components=a), small(union, components=b)), ['SS-08'])

    def test_removing_an_accepted_union_alternative_is_an_error(self):
        old = {'oneOf': [{'type': 'string'}, {'type': 'integer'}]}
        new = {'oneOf': [{'type': 'string'}]}
        self.assertEqual(rules_of(small(old, True), small(new, True)), ['SS-05'])

    def test_reordering_union_alternatives_is_quiet(self):
        old = {'oneOf': [{'type': 'string'}, {'type': 'integer'}]}
        new = {'oneOf': [{'type': 'integer'}, {'type': 'string'}]}
        self.assertEqual(rules_of(small(old, True), small(new, True)), [])

    def test_stricter_request_constraints_are_errors(self):
        base = {'type': 'array', 'items': {'type': 'string'}}
        self.assertEqual(rules_of(small(base, True), small(dict(base, maxItems=0), True)), ['SS-04'])
        self.assertEqual(rules_of(small({'type': 'object', 'additionalProperties': True}, True),
                                  small({'type': 'object', 'additionalProperties': False}, True)), ['SS-04'])
        self.assertEqual(rules_of(small({'type': 'string', 'maxLength': 10}, True),
                                  small({'type': 'string', 'maxLength': 20}, True)), [])

    def test_required_name_without_a_definition_counts(self):
        old = {'type': 'object', 'properties': {'profile': {'type': 'object'}}}
        new = {'type': 'object', 'properties': {'profile': {'type': 'object', 'required': ['token']}}}
        self.assertEqual(rules_of(small(old, True), small(new, True)), ['SS-04'])

    def test_safe_request_widening_is_not_an_error(self):
        self.assertEqual(rules_of(small({'type': 'string'}, True), small({'type': ['string', 'integer']}, True)), [])
        self.assertEqual(rules_of(small({'type': 'integer'}, True), small({'type': 'number'}, True)), [])
        self.assertEqual(rules_of(small({'type': 'string', 'format': 'uuid'}, True), small({'type': 'string'}, True)), [])
        self.assertEqual(rules_of(small({'type': 'string'}, True), small({'type': 'integer'}, True)), ['SS-03'])

    def test_optional_additions_are_not_breaking(self):
        old = {'type': 'object'}
        nested = {'type': 'object', 'properties': {'profile': {'type': 'object', 'properties': {'id': {'type': 'string'}}, 'required': ['id']}}}
        tags = {'type': 'object', 'properties': {'tags': {'type': 'array', 'items': {'type': 'string'}}}}
        self.assertEqual(rules_of(small(old, True), small(nested, True)), [])
        self.assertEqual(rules_of(small(old, True), small(tags, True)), [])
        report = ss.compare(small(old, True), small(tags, True))
        self.assertEqual([a['field'] for a in report['additions']], ['tags'])

    def test_response_wildcard_still_covers_the_status(self):
        old, new = small({'type': 'string'}), small({'type': 'string'})
        new['paths']['/x']['get']['responses'] = {'2XX': new['paths']['/x']['get']['responses']['200']}
        self.assertEqual(rules_of(old, new), [])
        new['paths']['/x']['get']['responses'] = {'404': {'description': 'gone'}}
        self.assertEqual(rules_of(old, new), ['SS-07'])

    def test_nullable_is_ignored_in_openapi_31(self):
        old, new = small({'type': 'string'}), small({'type': 'string', 'nullable': True})
        self.assertEqual(rules_of(old, new), [])
        old30, new30 = small({'type': 'string'}, version='3.0.3'), small({'type': 'string', 'nullable': True}, version='3.0.3')
        self.assertEqual(rules_of(old30, new30), ['SS-06'])

    def test_map_value_type_changes_are_seen(self):
        old = {'type': 'object', 'additionalProperties': {'type': 'string'}}
        new = {'type': 'object', 'additionalProperties': {'type': 'integer'}}
        self.assertEqual(rules_of(small(old), small(new)), ['SS-03'])

    def test_shared_reference_explosion_stops_with_an_error(self):
        schemas = {'A0': {'type': 'string'}}
        for i in range(1, 30):
            ref = {'$ref': '#/components/schemas/A%d' % (i - 1)}
            schemas['A%d' % i] = {'allOf': [ref, ref]}
        document = small({'$ref': '#/components/schemas/A29'}, components=schemas)
        with self.assertRaises(ValueError):
            ss.compare(document, document)

    def test_duplicate_keys_are_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'a.yaml'
            path.write_text('openapi: 3.0.3\npaths: {}\npaths: {}\n', encoding='utf-8')
            with self.assertRaises(ValueError):
                ss.load_document(str(path))
            path = Path(folder) / 'b.json'
            path.write_text('{"openapi": "3.0.3", "paths": {}, "paths": {}}', encoding='utf-8')
            with self.assertRaises(ValueError):
                ss.load_document(str(path))

    def test_yaml_null_and_bool_keys_must_be_quoted(self):
        with self.assertRaises(ValueError):
            ss.load_yaml('openapi: 3.0.3\ncomponents:\n  schemas:\n    A:\n      properties:\n        null: {type: string}\n')

    def test_yaml_quoted_scalar_errors_name_the_line(self):
        with self.assertRaises(ValueError) as caught:
            ss.load_yaml('openapi: 3.0.3\npaths: {}\nx: "\\q"\n')
        self.assertIn('line 3', str(caught.exception))


class ClientTraceRegressions(unittest.TestCase):
    def trace(self, files, rule_old=None, rule_new=None):
        old = small({'$ref': '#/components/schemas/Order'}, components={'Order': {'type': 'object', 'properties': {'order_id': {'type': 'string'}}}})
        new = small({'$ref': '#/components/schemas/Order'}, components={'Order': {'type': 'object', 'properties': {}}})
        report = ss.compare(old, new)
        with tempfile.TemporaryDirectory() as folder:
            for name, text in files.items():
                (Path(folder) / name).write_text(text, encoding='utf-8')
            ss.trace_clients(report, [folder])
        return report['findings'][0]['clients']

    def test_block_comments_and_line_numbers(self):
        hits = self.trace({'a.ts': "/* json['order_id'] \n second line */\nconst x = json['order_id'];\n"})
        self.assertEqual([(h['line']) for h in hits], [3])

    def test_confidence_is_per_class_not_per_file(self):
        hits = self.trace({'a.ts': 'class Order {}\nclass Unrelated { order_id: string; }\n'})
        self.assertEqual({h['line']: h['confidence'] for h in hits}, {2: 'low'})
        hits = self.trace({'a.ts': 'class Order { order_id: string; }\n'})
        self.assertEqual(hits[0]['confidence'], 'high')

    def test_request_enum_narrowing_traces_senders(self):
        old = small({'type': 'object', 'properties': {'status': {'enum': ['open', 'cancelled']}}}, True)
        new = small({'type': 'object', 'properties': {'status': {'enum': ['open']}}}, True)
        report = ss.compare(old, new)
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / 'a.dart').write_text("final body = {'status': 'cancelled'};\n", encoding='utf-8')
            ss.trace_clients(report, [folder])
        self.assertEqual(report['findings'][0]['clients'][0]['line'], 1)


class SecondReviewRegressions(unittest.TestCase):
    def test_nullability_weakened_is_an_error(self):
        base = {'type': 'object', 'required': ['id'], 'properties': {'id': {'type': 'string'}}}
        weaker = {'type': 'object', 'required': ['id'], 'properties': {'id': {'type': ['string', 'null']}}}
        self.assertEqual(ss.RULES['SS-06'][0], 'error')
        self.assertEqual(rules_of(small(base), small(weaker)), ['SS-06'])

    def test_renaming_a_path_parameter_is_not_a_change(self):
        def doc(path, name):
            return {'openapi': '3.0.0', 'paths': {path: {'get': {
                'parameters': [{'name': name, 'in': 'path', 'required': True, 'schema': {'type': 'string'}}],
                'responses': {'200': {'description': 'ok'}}}}}}
        self.assertEqual(rules_of(doc('/orders/{id}', 'id'), doc('/orders/{orderId}', 'orderId')), [])

    def test_a_rename_is_reported_once(self):
        old = {'type': 'object', 'properties': {'order_id': {'type': 'string'}}}
        new = {'type': 'object', 'properties': {'orderId': {'type': 'string'}}}
        report = ss.compare(small(old), small(new))
        self.assertEqual([f['rule'] for f in report['findings']], ['SS-09'])
        self.assertEqual(report['additions'], [])

    def test_null_type_spellings_are_equal(self):
        self.assertEqual(rules_of(small({'type': ['null']}), small({'type': 'null'})), [])

    def test_external_path_item_references_warn(self):
        document = {'openapi': '3.0.0', 'paths': {'/x': {'$ref': 'api.yaml#/paths/~1x'}}}
        self.assertEqual(rules_of(document, document), ['SS-90'])

    def test_yaml_plain_text_with_ampersand_and_block_chomping(self):
        loaded = ss.load_yaml('openapi: 3.0.3\ninfo:\n  description: Orders & invoices\n  summary: |-\n    one\n    two\npaths: {}\nx: [1, 2,]\n')
        self.assertEqual(loaded['info']['description'], 'Orders & invoices')
        self.assertEqual(loaded['info']['summary'], 'one\ntwo')
        self.assertEqual(loaded['x'], [1, 2])

    def test_camel_case_clients_are_traced(self):
        old = small({'$ref': '#/components/schemas/Order'}, components={'Order': {'type': 'object', 'properties': {'order_id': {'type': 'string'}}}})
        new = small({'$ref': '#/components/schemas/Order'}, components={'Order': {'type': 'object', 'properties': {}}})
        report = ss.compare(old, new)
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / 'order.dart').write_text("class OrderModel {\n  late final String orderId;\n  String show() => orderId;\n}\nvoid f(OrderModel m) { print(m.orderId); }\n", encoding='utf-8')
            ss.trace_clients(report, [folder])
        lines = [h['line'] for h in report['findings'][0]['clients']]
        self.assertIn(2, lines)

    def test_generated_files_come_last_and_are_marked(self):
        old = small({'$ref': '#/components/schemas/Order'}, components={'Order': {'type': 'object', 'properties': {'order_id': {'type': 'string'}}}})
        new = small({'$ref': '#/components/schemas/Order'}, components={'Order': {'type': 'object', 'properties': {}}})
        report = ss.compare(old, new)
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / 'a.g.dart').write_text("json['order_id'];\n" * 60, encoding='utf-8')
            (Path(folder) / 'z.dart').write_text("final x = json['order_id'];\n", encoding='utf-8')
            ss.trace_clients(report, [folder])
        clients = report['findings'][0]['clients']
        self.assertEqual(clients[0]['path'], 'z.dart')
        self.assertIn('generated file', clients[1]['message'])
        self.assertEqual(len(clients), 50)


if __name__ == '__main__':
    unittest.main()
