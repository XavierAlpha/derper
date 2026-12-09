"""Exercise change detection with small local Git histories, without networking."""

import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("derper_changes", ROOT / "scripts/derper-changes.py")
changes = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(changes)


class ChangeTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.repo = Path(temporary.name)
        self.git("init", "--quiet")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        self.old = self.commit({
            "cmd/derper/depaware.txt": "tailscale.com/cmd/derper dependencies:\n"
                " tailscale.com/derp/derpserver from tailscale.com/cmd/derper\n"
                " tailscale.com/net/stun from tailscale.com/derp/derpserver\n",
            "cmd/derper/derper.go": "package main\n",
            "derp/derpserver/server.go": "package derpserver\n",
            "net/stun/stun.go": "package stun\n",
            "go.mod": "module tailscale.com\n",
            "go.sum": "dependency v1 checksum\n",
            "VERSION.txt": "1.106.4\n",
        })

    def git(self, *args):
        return subprocess.run(
            ["git", "-C", str(self.repo), *args], check=True,
            capture_output=True, text=True,
        ).stdout.strip()

    def commit(self, files):
        for name, content in files.items():
            path = self.repo / name
            if content is None:
                path.unlink()
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content)
        self.git("add", ".")
        self.git("commit", "--quiet", "-m", "Fixture change")
        return self.git("rev-parse", "HEAD")

    def test_identical_revisions(self):
        self.assertEqual(changes.relevant_changes(self.repo, self.old, self.old), [])

    def test_unrelated_code_docs_and_tests_are_ignored(self):
        new = self.commit({
            "cmd/k8s-nameserver/main.go": "package main\n",
            "cmd/derper/README.md": "Documentation update\n",
            "derp/derpserver/server_test.go": "package derpserver\n",
            "derp/derpserver/testdata/packet.json": "{}\n",
            "Makefile": "unrelated:\n",
        })
        self.assertEqual(changes.relevant_changes(self.repo, self.old, new), [])

    def test_direct_transitive_and_asset_changes(self):
        files = {
            "cmd/derper/derper.go": "package main // updated\n",
            "net/stun/stun.go": "package stun // updated\n",
            "derp/derpserver/assets/home.html": "new homepage\n",
        }
        new = self.commit(files)
        self.assertEqual(set(changes.relevant_changes(self.repo, self.old, new)), set(files))

    def test_dependency_removed_from_manifest_still_triggers(self):
        new = self.commit({
            "cmd/derper/depaware.txt": "tailscale.com/cmd/derper dependencies:\n",
            "net/stun/stun.go": None,
        })
        self.assertIn("net/stun/stun.go", changes.relevant_changes(self.repo, self.old, new))

    def test_new_dependency_is_detected_from_new_manifest(self):
        manifest = (self.repo / "cmd/derper/depaware.txt").read_text()
        new = self.commit({
            "cmd/derper/depaware.txt": manifest + " tailscale.com/newdep from tailscale.com/cmd/derper\n",
            "newdep/input.go": "package newdep\n",
        })
        self.assertIn("newdep/input.go", changes.relevant_changes(self.repo, self.old, new))

    def test_build_and_module_inputs(self):
        files = {
            "go.mod": "module tailscale.com\ngo 1.27.5\n",
            "go.sum": "dependency v2 checksum\n",
            "build_dist.sh": "go build\n",
            "cmd/mkversion/main.go": "package main\n",
            "version/mkversion/version.go": "package mkversion\n",
            "version-embed.go": "package tailscaleroot\n",
        }
        new = self.commit(files)
        self.assertEqual(set(changes.relevant_changes(self.repo, self.old, new)), set(files))

    def test_stable_release_version_change(self):
        new = self.commit({"VERSION.txt": "1.106.5\n"})
        self.assertEqual(changes.relevant_changes(self.repo, self.old, new), ["VERSION.txt"])

    def test_missing_manifest_uses_conservative_detection(self):
        old = self.commit({"cmd/derper/depaware.txt": None})
        new = self.commit({"some/newdependency/main.go": "package newdependency\n"})
        self.assertEqual(changes.relevant_changes(self.repo, old, new), ["some/newdependency/main.go"])

    def test_invalid_revision_is_an_error(self):
        with self.assertRaises(subprocess.CalledProcessError):
            changes.relevant_changes(self.repo, self.old, "missing-revision")


if __name__ == "__main__":
    unittest.main()
