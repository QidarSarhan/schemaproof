"""Every number in product.json `facts` must be true, and the demo output must be real."""
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(REPO, "tools"))
sys.path.insert(0, os.path.join(REPO, "skills", "schemaproof", "scripts"))
import build  # noqa: E402
import schemaproof  # noqa: E402

SCRIPT = os.path.join("skills", "schemaproof", "scripts", "schemaproof.py")
DEMO = ["diff", "examples/v1/openapi.json", "examples/v2/openapi.json", "--client", "examples/client"]


def _rd(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


class Facts(unittest.TestCase):
    def test_numbers(self):
        facts = build.load_sources(REPO)["product"]["facts"]
        scripts = [f for f in os.listdir(os.path.join(REPO, "skills", "schemaproof", "scripts")) if f.endswith(".py")]
        self.assertEqual(facts["scripts"]["value"], len(scripts))
        self.assertEqual(facts["rules"]["value"], len(schemaproof.RULES))
        self.assertEqual(facts["dependencies"]["value"], 0)

    def test_every_rule_is_documented(self):
        self.assertEqual(set(schemaproof.RULES), set(schemaproof.DOCS))
        self.assertEqual(set(schemaproof.RULES), set(schemaproof.FIXES))

    def test_demo_output_is_real(self):
        out = subprocess.run([sys.executable, "-I", SCRIPT] + DEMO, cwd=REPO, capture_output=True,
                             text=True, encoding="utf-8").stdout
        saved = _rd(os.path.join(REPO, "docs", "demo", "schemaproof-output.txt"))
        self.assertEqual(out.replace("\r\n", "\n"), saved)
        for readme in ("README.md", "README.ar.md"):
            block = _rd(os.path.join(REPO, readme)).split("```text\n")[1].split("```")[0]
            self.assertEqual(block.rstrip("\n"), saved.rstrip("\n"))

    def test_output_is_utf8_even_when_the_pipe_defaults_to_cp1252(self):
        code = ("import io, runpy, sys\n"
                "sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='cp1252')\n"
                "sys.argv = %r\n"
                "try:\n    runpy.run_path(%r, run_name='__main__')\nexcept SystemExit:\n    pass\n"
                "sys.stdout.flush()\n")
        script = os.path.join(REPO, SCRIPT)
        out = subprocess.run([sys.executable, "-I", "-c", code % ([script] + DEMO, script)], cwd=REPO,
                             capture_output=True).stdout.decode("utf-8")
        self.assertIn("SS-09", out)


if __name__ == "__main__":
    unittest.main()
