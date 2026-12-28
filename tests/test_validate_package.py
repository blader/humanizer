import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFESTS = (
    ".claude-plugin/plugin.json",
    ".claude-plugin/marketplace.json",
    ".codex-plugin/plugin.json",
    ".cursor-plugin/plugin.json",
)


class ValidatePackageTests(unittest.TestCase):
    def test_rejects_empty_plugin_descriptions(self):
        with tempfile.TemporaryDirectory() as tmp:
            package = Path(tmp) / "humanizer"
            shutil.copytree(ROOT, package, ignore=shutil.ignore_patterns(
                ".git", "__pycache__", ".pytest_cache"
            ))

            for relative_path in MANIFESTS:
                path = package / relative_path
                data = json.loads(path.read_text(encoding="utf-8"))
                if relative_path.endswith("marketplace.json"):
                    for plugin in data["plugins"]:
                        plugin["description"] = ""
                else:
                    data["description"] = ""
                path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

            result = subprocess.run(
                [sys.executable, str(package / "scripts" / "validate-package.py")],
                cwd=package,
                capture_output=True,
                text=True,
            )

            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertIn(
                "Use the first sentence of the SKILL.md description in every plugin manifest",
                result.stderr,
            )


if __name__ == "__main__":
    unittest.main()
