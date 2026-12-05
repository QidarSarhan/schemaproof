"""Offline Agent Plugins 1.0.0 packaging regression checks (stdlib only)."""
import copy
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))
import build


class AgentPluginsLayoutTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.temp.name) / "package"
        shutil.copytree(REPO, cls.root, ignore=shutil.ignore_patterns(
            "__pycache__", "*.pyc", "dist", ".git"))
        cls.run_build()
        cls.manifest = json.loads((cls.root / "plugin.json").read_text(encoding="utf-8"))
        cls.src = build.load_sources(str(cls.root))

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    @classmethod
    def run_build(cls, *args):
        result = subprocess.run([sys.executable, "-I", str(cls.root / "tools/build.py"), *args],
                                capture_output=True, text=True)
        if result.returncode:
            raise AssertionError(result.stdout + result.stderr)
        return result

    def test_apm_root_manifest_exists_after_build(self):
        self.assertTrue((self.root / "plugin.json").is_file())

    def test_apm_closed_top_level_and_deterministic_order(self):
        allowed = {"$schema", "name", "version", "description", "author", "homepage",
                   "repository", "license", "keywords", "extensions"}
        self.assertLessEqual(set(self.manifest), allowed)
        expected = ["$schema", "name", "version", "description", "license", "keywords"]
        if build.repo_is_real(self.src):
            expected.append("repository")
        self.assertEqual(list(self.manifest), expected)

    def test_apm_schema_uri_is_exact(self):
        self.assertEqual(self.manifest["$schema"],
                         "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json")

    def test_apm_name_matches_skill_directory_rules(self):
        name = self.manifest["name"]
        self.assertRegex(name, r"^[a-z0-9]+(-[a-z0-9]+)*$")
        self.assertLessEqual(len(name), 64)
        self.assertEqual(name, self.src["product"]["name"])
        self.assertEqual([p.name for p in (self.root / "skills").iterdir()], [name])

    def test_apm_version_matches_existing_source_and_changelog(self):
        version = self.manifest["version"]
        self.assertEqual(version, self.src["version"])
        # product.json currently delegates version to SKILL.md metadata.
        if "version" in self.src["product"]:
            self.assertEqual(version, self.src["product"]["version"])
        changelog = (self.root / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertRegex(changelog, r"(?m)^## \[" + re.escape(version) + r"\] - (unreleased|\d{4}-\d{2}-\d{2})$")

    def test_apm_auto_discovered_skill_is_present(self):
        self.assertTrue((self.root / "skills" / self.manifest["name"] / "SKILL.md").is_file())
        self.assertNotIn("skills", self.manifest)

    def test_apm_has_no_mcp_manifest(self):
        self.assertFalse(list(self.root.rglob("mcp.json")))

    def test_apm_two_builds_are_byte_identical(self):
        def snapshot():
            return {p.relative_to(self.root).as_posix(): p.read_bytes()
                    for p in self.root.rglob("*") if p.is_file()
                    and "__pycache__" not in p.parts}
        self.run_build()
        first = snapshot()
        self.run_build()
        self.assertEqual(first, snapshot())

    def test_apm_check_detects_modified_root_manifest(self):
        path = self.root / "plugin.json"
        original = path.read_bytes()
        try:
            path.write_bytes(original + b" \n")
            result = subprocess.run([sys.executable, "-I", str(self.root / "tools/build.py"), "--check"],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn("plugin.json", result.stderr)
        finally:
            path.write_bytes(original)
        self.run_build("--check")

    def test_apm_repository_placeholder_omitted_real_repository_included(self):
        src = copy.deepcopy(self.src)
        src["product"]["repo"] = "<owner>/schemaproof"
        self.assertNotIn("repository", json.loads(build.gen_agent_plugins_manifest(src)))
        src["product"]["repo"] = "example/schemaproof"
        self.assertEqual(json.loads(build.gen_agent_plugins_manifest(src))["repository"],
                         "https://github.com/example/schemaproof")
