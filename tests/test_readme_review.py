"""Regression checks for the SchemaProof README review (render source, not stale outputs)."""
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import build


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as stream:
        return stream.read()


class ReadmeReviewTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = build.load_sources(ROOT)
        cls.pages = {
            lang: build.render_readme(cls.src, read("docs/README.%s.md.in" % lang), lang)
            for lang in ("en", "ar")
        }

    def test_validation_limits_in_both_languages(self):
        self.assertIn(self.src["product"]["limits"][0], self.pages["en"])
        for term in ("OpenAPI 3.x", "JSON", "YAML", "غير مدعومة", "ليس تحققًا كاملًا"):
            self.assertIn(term, self.pages["ar"])

    def test_release_links_and_bundled_usage_in_both_languages(self):
        release = "/releases/tag/v" + self.src["version"]
        example = ("diff examples/v1/openapi.json examples/v2/openapi.json "
                   "--client examples/client/lib examples/client/src")
        for page in self.pages.values():
            self.assertIn(release, page)
            self.assertIn(example, page)
        for path in ("examples/v1/openapi.json", "examples/v2/openapi.json",
                     "examples/client/lib", "examples/client/src"):
            self.assertTrue(os.path.exists(os.path.join(ROOT, path)), path)

    def test_launch_kit_uses_current_repository(self):
        kit = build.gen_launch_md(self.src)
        self.assertIn("These drafts link to `%s`." % self.src["product"]["repo"], kit)
        self.assertNotIn("Use after the repository is public", kit)
        self.assertNotIn("with the real repository", kit)

    def test_package_layout_and_discovery_check_in_both_languages(self):
        self.assertIn("To check client discovery", self.pages["en"])
        self.assertNotIn("auto-discovered skill", self.pages["en"])
        self.assertIn("للتحقق من اكتشاف المهارة", self.pages["ar"])
        self.assertNotIn("اكتشاف المهارة تلقائيًا", self.pages["ar"])

    def test_security_policy_limits_source_and_release_claims(self):
        policy = read("SECURITY.md")
        self.assertIn("statically checks for known imports and calls", policy)
        self.assertNotIn("fails the build if that changes", policy)
        self.assertIn("release workflow builds and uploads the bundles", policy)
        workflow = read(".github/workflows/release.yml")
        self.assertIn("tools/build.py --dist", workflow)
        self.assertIn("gh release create", workflow)

    def test_false_positive_limits_in_both_languages(self):
        self.assertIn(self.src["product"]["limits"][2], self.pages["en"])
        for term in ("readOnly/writeOnly", "charset", "إنذارات كاذبة", "على أنها حذف"):
            self.assertIn(term, self.pages["ar"])

    def test_comparison_drops_unsupported_external_claims(self):
        for page in self.pages.values():
            for claim in ("oasdiff", "opticdev/optic", "2026-11", "نوفمبر 2026"):
                self.assertNotIn(claim, page)

    def test_info_claim_is_limited_to_additions(self):
        self.assertIn("Additions are reported as info.", self.pages["en"])
        self.assertIn("الإضافات تظهر كمعلومات فقط.", self.pages["ar"])
        for page in self.pages.values():
            self.assertNotIn("deprecat", page.lower())

    def test_python_target_and_configured_coverage(self):
        for page in self.pages.values():
            for term in ("3.8", "3.10", "3.12", "3.13", "actions/workflows/ci.yml"):
                self.assertIn(term, page)
        self.assertIn("From the repository root with Python 3.8 or newer", self.pages["en"])
        self.assertIn("باستخدام Python 3.8 أو أحدث", self.pages["ar"])

    def test_arabic_severity_translation(self):
        self.assertIn("درجات شدّة القواعد", self.pages["ar"])
        self.assertNotIn("شدات القواعد", self.pages["ar"])

    def test_fix_wording_matches_engine_and_snapshot(self):
        fix = "Keep inputs optional and no stricter than before until clients are ready."
        self.assertIn(fix, read("skills/schemaproof/scripts/schemaproof.py"))
        snapshot = read("docs/demo/schemaproof-output.txt.in")
        for page in self.pages.values():
            self.assertEqual(page.split("```text\n")[1].split("```")[0], snapshot)
            self.assertIn(fix, page)

    def test_value_precedes_status_under_launch(self):
        for lang, heading, status in (("en", "## Launch information", "See [limits]"),
                                      ("ar", "## معلومات الإطلاق", "راجع [الحدود]")):
            page = self.pages[lang]
            self.assertTrue(page.split("\n\n")[1].startswith("**"))
            self.assertGreater(page.index(status), page.index(heading))

    def test_install_navigation_and_structural_parity(self):
        en, ar = self.pages["en"], self.pages["ar"]
        self.assertIn("[المساهمة](CONTRIBUTING.md)", ar)
        block = build.gen_install_block(self.src, "ar")
        self.assertIn("لكل أداة مجلد جاهز للنسخ", block)
        self.assertIn('<div dir="ltr">', block)
        self.assertIn("</div>", block)
        # Commands, paths, numbers and link targets must survive translation.
        self.assertEqual(re.findall(r"`([^`]+)`", build.gen_install_block(self.src)),
                         re.findall(r"`([^`]+)`", block))
        def targets(page):
            return [target.replace("README.ar.md", "README.md").replace("story.ar.svg", "story.svg")
                    for target in re.findall(r"\]\(([^)]+)\)", page)]
        self.assertEqual(targets(en), targets(ar))
        self.assertEqual(len(re.findall(r"^##+ ", en, re.M)),
                         len(re.findall(r"^##+ ", ar, re.M)))

    def test_build_uses_source_templates(self):
        outputs = build.generated(self.src)
        for lang, path in (("en", "README.md"), ("ar", "README.ar.md")):
            self.assertEqual(outputs[path].decode("utf-8"), self.pages[lang])


if __name__ == "__main__":
    unittest.main()
