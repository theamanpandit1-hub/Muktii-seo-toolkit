import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from seo_audit import audit, load_source, MAX_BYTES


class AuditTests(unittest.TestCase):
    def test_healthy_page(self):
        report = audit('<html lang="en"><head><title>Good page</title>'
                       '<meta name="description" content="A useful page.">'
                       '<link rel="canonical" href="https://example.com/">'
                       '</head><body><h1>Welcome <em>home</em></h1>'
                       '<img src="photo.jpg" alt="A photo"><img src="decor.jpg" alt="">'
                       '<a href="/about">About</a></body></html>')
        self.assertEqual(report["signals"]["title"], "Good page")
        self.assertEqual(report["signals"]["headings"][0]["text"], "Welcome home")
        self.assertEqual(report["signals"]["images_without_alt"], [])
        self.assertEqual(report["signals"]["links_count"], 1)

    def test_missing_and_noindex(self):
        report = audit('<meta name="ROBOTS" content="nofollow, NOINDEX"><img src="a.jpg">')
        checks = {r["name"]: r["status"] for r in report["checks"]}
        self.assertEqual(checks["robots"], "warning")
        self.assertEqual(checks["title"], "warning")
        self.assertEqual(checks["description"], "warning")
        self.assertEqual(report["signals"]["images_without_alt"], ["a.jpg"])

    def test_multiple_titles(self):
        report = audit("<title>One</title><title>Two</title>")
        self.assertIn("title_duplicates", [x["name"] for x in report["checks"]])

    def test_cli_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "page.html"
            path.write_text("<title>Local page</title>", encoding="utf-8")
            run = subprocess.run([sys.executable, "seo_audit.py", str(path), "--json"],
                                 capture_output=True, text=True, check=True)
            self.assertEqual(json.loads(run.stdout)["signals"]["title"], "Local page")

    def test_input_limit(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "big.html"
            path.write_bytes(b"x" * (MAX_BYTES + 1))
            with self.assertRaises(ValueError):
                load_source(str(path))


if __name__ == "__main__":
    unittest.main()
