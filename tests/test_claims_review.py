"""Guard the source claims addressed by the independent review."""
import copy
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'skills' / 'schemaproof' / 'scripts'))
import schemaproof


class ClaimsReviewTest(unittest.TestCase):
    def test_version_claims_are_unverified_in_sources(self):
        skill = (ROOT / 'skills/schemaproof/SKILL.md').read_text(encoding='utf-8')
        en = (ROOT / 'docs/README.en.md.in').read_text(encoding='utf-8')
        ar = (ROOT / 'docs/README.ar.md.in').read_text(encoding='utf-8')
        self.assertIn('compatibility with Python 3.8, 3.11, 3.12 and 3.13 and with Windows/macOS is unverified', skill)
        self.assertIn('compatibility with 3.11, 3.12 and 3.13 and with Windows/macOS is also unverified', en)
        self.assertIn('والتوافق مع 3.11 و3.12 و3.13 ومع Windows/macOS غير متحقق منه', ar)
        self.assertNotIn('records tests on', skill)
        self.assertNotIn('records testing on', en)
        self.assertNotIn('الاختبار على', ar)

    def test_exit_contract_has_product_evidence(self):
        product = json.loads((ROOT / 'product.json').read_text(encoding='utf-8'))
        evidence = product['evidence']['cli_exit_contract']
        for term in ('--fail-on breaking', 'errors only', 'Exit 0', 'Exit 1', 'Exit 2'):
            self.assertIn(term, evidence['claim'])
        for path in evidence['sources']:
            self.assertTrue((ROOT / path).is_file(), path)
        self.assertIn('skills/schemaproof/scripts/schemaproof.py', evidence['sources'])

    def test_cli_thresholds_and_exit_codes(self):
        old = {'openapi': '3.0.0', 'info': {'title': 'Test', 'version': '1'}, 'paths': {}}
        with tempfile.TemporaryDirectory() as directory:
            old_path = Path(directory) / 'old.json'
            new_path = Path(directory) / 'new.json'
            old_path.write_text(json.dumps(old), encoding='utf-8')

            def run(new, flags=()):
                new_path.write_text(json.dumps(new), encoding='utf-8')
                with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                    return schemaproof.main(['diff', str(old_path), str(new_path)] + list(flags))

            self.assertEqual(run(old), 0)
            warning = copy.deepcopy(old)
            warning['webhooks'] = {'event': {}}
            self.assertEqual(run(warning), 0)
            self.assertEqual(run(warning, ('--fail-on', 'warn')), 1)
            self.assertEqual(run(warning, ('--fail-on', 'never')), 0)
            old['paths'] = {'/orders': {'get': {'responses': {'200': {'description': 'OK'}}}}}
            old_path.write_text(json.dumps(old), encoding='utf-8')
            removed = copy.deepcopy(old)
            removed['paths'] = {}
            self.assertEqual(run(removed), 1)
            self.assertEqual(run(removed, ('--fail-on', 'never')), 0)
            new_path.write_text('{', encoding='utf-8')
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(schemaproof.main(['diff', str(old_path), str(new_path)]), 2)
                with self.assertRaises(SystemExit) as error:
                    schemaproof.main(['diff'])
                self.assertEqual(error.exception.code, 2)


if __name__ == '__main__':
    unittest.main()
