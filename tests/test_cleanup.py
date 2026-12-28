"""Guarded cleanup tests use only disposable, isolated fixtures."""

import contextlib
import io
import json
import os
import shutil
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock

from util import cleanup as cleaner


@unittest.skipIf(cleaner.fcntl is None, "safe cleanup requires POSIX flock")
class CleanupTests(unittest.TestCase):
    def setUp(self):
        fixture_base = cleaner.ROOT / "tmp" / "tests"
        for directory in (fixture_base.parent, fixture_base):
            if directory.is_symlink():
                self.fail(f"test fixture directory must not be a symlink: {directory}")
            directory.mkdir(exist_ok=True)
        fixture = tempfile.TemporaryDirectory(prefix="cleanup-", dir=fixture_base)
        self.addCleanup(fixture.cleanup)
        self.root = Path(fixture.name).resolve() / "project"
        self.root.mkdir()
        self.external = self.root.parent / "outside"
        self.external.mkdir()
        (self.external / "keep.txt").write_text("important", encoding="utf-8")

    def workspace(self, category="temporary", name="run", **kwargs):
        with cleaner.owned_workspace(self.root, category, name, **kwargs) as path:
            (path / "nested").mkdir()
            (path / "nested" / "payload.txt").write_text("disposable", encoding="utf-8")
            (path / "payload.txt").write_text("disposable", encoding="utf-8")
        return path

    def paths(self, reports, status):
        return {path for observed, path, _ in reports if observed == status}

    def test_manifest_includes_files_created_during_production(self):
        path = self.workspace()
        manifest = json.loads((path / cleaner.MARKER).read_bytes())
        self.assertEqual(set(manifest["entries"]), {"nested", "nested/payload.txt", "payload.txt"})

    def test_dry_run_and_explicit_apply(self):
        path = self.workspace()
        source = self.root / "examples"
        source.mkdir()
        (source / "example.csv").write_text("reference", encoding="utf-8")
        (self.root / "bin").mkdir()
        (self.root / "source.py").write_text("# source", encoding="utf-8")
        marker = path / cleaner.MARKER
        before = marker.read_bytes()
        report = cleaner.cleanup(self.root)
        self.assertIn("tmp/run/nested/payload.txt", self.paths(report, "would remove"))
        self.assertEqual(marker.read_bytes(), before)
        self.assertEqual(self.paths(report, "removed"), set())
        self.assertTrue(path.exists())
        report = cleaner.cleanup(self.root, apply=True)
        self.assertIn("tmp/run", self.paths(report, "removed"))
        self.assertFalse(path.exists())
        self.assertTrue((source / "example.csv").is_file())
        self.assertTrue((self.root / "bin").is_dir())
        self.assertTrue((self.root / "source.py").is_file())
        self.assertTrue((self.root / "tmp").is_dir())

    def test_selective_scopes_and_dist_preservation(self):
        temp = self.workspace()
        build = self.workspace("build")
        debug = self.workspace("debug")
        debug_target = self.workspace("debug", debug_target=True)
        dist = self.workspace("distribution")
        report = cleaner.cleanup(self.root, scope="debug", apply=True)
        self.assertIn("tmp/debug/run", self.paths(report, "removed"))
        self.assertIn("target/debug/run", self.paths(report, "removed"))
        for path in (debug, debug_target):
            self.assertFalse(path.exists())
        for path in (temp, build, dist):
            self.assertTrue(path.exists())
        cleaner.cleanup(self.root, scope="build", apply=True)
        self.assertFalse(build.exists())
        self.assertTrue(temp.exists())
        report = cleaner.cleanup(self.root, apply=True)
        self.assertIn("target/dist", self.paths(report, "skipped"))
        self.assertTrue(dist.exists())
        self.assertFalse(temp.exists())
        with self.assertRaises(ValueError):
            cleaner.cleanup(self.root, scope="distribution", apply=True)
        report = cleaner.cleanup(self.root, scope="distribution", include_dist=True, apply=True)
        self.assertIn("target/dist/run", self.paths(report, "removed"))
        self.assertFalse(dist.exists())
        self.assertTrue((self.root / "target" / "dist").is_dir())

    def test_unmarked_and_changed_resources_are_preserved(self):
        changed = self.workspace(name="changed")
        (changed / "user-file.txt").write_text("keep", encoding="utf-8")
        unmarked = self.root / "tmp" / "unmarked"
        unmarked.mkdir()
        (unmarked / "file").touch()
        direct_file = self.root / "tmp" / "file"
        direct_file.touch()
        report = cleaner.cleanup(self.root, apply=True)
        self.assertEqual(self.paths(report, "skipped"), {"tmp/changed", "tmp/unmarked", "tmp/file"})
        self.assertFalse(self.paths(report, "removed"))
        for path in (changed / "user-file.txt", unmarked / "file", direct_file):
            self.assertTrue(path.is_file())

    def test_modification_after_sealing_is_preserved(self):
        path = self.workspace()
        (path / "payload.txt").write_text("new content", encoding="utf-8")
        self.assertIn("tmp/run", self.paths(cleaner.cleanup(self.root, apply=True), "skipped"))
        self.assertEqual((path / "payload.txt").read_text(encoding="utf-8"), "new content")

    def test_active_workspace_and_aborted_producer_are_preserved(self):
        with cleaner.owned_workspace(self.root, "temporary", "busy") as busy:
            (busy / "active").touch()
            report = cleaner.cleanup(self.root, apply=True)
            self.assertIn("tmp/busy", self.paths(report, "skipped"))
            self.assertTrue(any("active" in detail for _, _, detail in report))
            self.assertTrue((busy / "active").exists())
        with self.assertRaisesRegex(RuntimeError, "aborted"):
            with cleaner.owned_workspace(self.root, "temporary", "aborted") as aborted:
                (aborted / "unfinished").touch()
                raise RuntimeError("aborted")
        report = cleaner.cleanup(self.root, apply=True)
        self.assertIn("tmp/aborted", self.paths(report, "skipped"))
        self.assertIn("tmp/busy", self.paths(report, "removed"))
        self.assertTrue((aborted / "unfinished").exists())

    def test_symlink_at_base_or_candidate_is_never_followed(self):
        (self.root / "tmp").symlink_to(self.external, target_is_directory=True)
        report = cleaner.cleanup(self.root, apply=True)
        self.assertIn("tmp", self.paths(report, "skipped"))
        target = self.root / "target"
        target.mkdir()
        (target / "link").symlink_to(self.external, target_is_directory=True)
        report = cleaner.cleanup(self.root, apply=True)
        self.assertIn("target/link", self.paths(report, "skipped"))
        self.assertTrue((self.external / "keep.txt").is_file())

    def test_nested_link_and_hard_link_are_preserved(self):
        symbolic = self.workspace(name="symbolic")
        (symbolic / "link").symlink_to(self.external, target_is_directory=True)
        hard = self.workspace(name="hard")
        (hard / "link").hardlink_to(self.external / "keep.txt")
        report = cleaner.cleanup(self.root, apply=True)
        self.assertEqual(self.paths(report, "skipped"), {"tmp/symbolic", "tmp/hard"})
        self.assertTrue((symbolic / "link").is_symlink())
        self.assertEqual((hard / "link").read_text(encoding="utf-8"), "important")
        self.assertEqual((self.external / "keep.txt").read_text(encoding="utf-8"), "important")

    def test_marker_symlink_and_manifest_traversal_are_rejected(self):
        path = self.workspace()
        marker = path / cleaner.MARKER
        payload = json.loads(marker.read_text(encoding="utf-8"))
        payload["entries"]["../../outside/keep.txt"] = [1]
        marker.write_text(json.dumps(payload), encoding="utf-8")
        report = cleaner.cleanup(self.root, apply=True)
        self.assertIn("tmp/run", self.paths(report, "skipped"))
        marker.unlink()  # Fixture only.
        marker.symlink_to(self.external / "keep.txt")
        report = cleaner.cleanup(self.root, apply=True)
        self.assertIn("tmp/run", self.paths(report, "skipped"))
        self.assertEqual((self.external / "keep.txt").read_text(encoding="utf-8"), "important")

    def test_traversal_and_preexisting_workspace_rejected(self):
        for name in ("..", "../outside", "/tmp/outside", "tmp/run", ".git", "debug"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                with cleaner.owned_workspace(self.root, "temporary", name):
                    self.fail("invalid workspace created")
        path = self.workspace()
        with self.assertRaises(FileExistsError):
            with cleaner.owned_workspace(self.root, "temporary", "run"):
                self.fail("existing workspace adopted")
        self.assertTrue(path.exists())
        linked_root = self.root.parent / "linked-root"
        linked_root.symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(cleaner.UnsafeWorkspace):
            cleaner.cleanup(linked_root, apply=True)

    def test_tracked_and_unverifiable_git_resources_are_preserved(self):
        path = self.workspace()
        with mock.patch.object(cleaner, "_tracked", return_value=True):
            report = cleaner.cleanup(self.root, apply=True)
        self.assertIn("tmp/run", self.paths(report, "skipped"))
        self.assertTrue(path.is_dir())
        (self.root / ".git").touch()
        with mock.patch.object(cleaner.subprocess, "run", side_effect=subprocess.TimeoutExpired("git", 10)):
            report = cleaner.cleanup(self.root, apply=True)
        self.assertTrue(any("could not verify" in detail for _, _, detail in report))
        self.assertTrue(path.is_dir())

    def test_nested_git_worktree_is_preserved(self):
        path = self.workspace()
        (self.root / "tmp" / ".git").touch()
        report = cleaner.cleanup(self.root, apply=True)
        self.assertIn("tmp/run", self.paths(report, "skipped"))
        self.assertTrue(any("nested Git" in detail for _, _, detail in report))
        self.assertTrue(path.is_dir())

    @unittest.skipUnless(shutil.which("git"), "Git unavailable")
    def test_tracked_file_in_real_isolated_git_index(self):
        path = self.workspace()
        template = self.root.parent / "empty-git-template"
        template.mkdir()
        git_env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        git_env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull, GIT_ATTR_NOSYSTEM="1")
        subprocess.run(["git", "init", "-q", f"--template={template}", str(self.root)],
                       check=True, capture_output=True, env=git_env)
        subprocess.run(["git", "-C", str(self.root), "-c", f"core.hooksPath={template}",
                        "-c", f"core.attributesFile={os.devnull}", "add", "-f", "tmp/run/payload.txt"],
                       check=True, capture_output=True, env=git_env)
        report = cleaner.cleanup(self.root, apply=True)
        self.assertIn("tmp/run", self.paths(report, "skipped"))
        self.assertTrue(any("tracked files" in detail for _, _, detail in report))
        self.assertTrue(path.is_dir())

    def test_failure_is_reported(self):
        path = self.workspace()
        with mock.patch.object(cleaner, "_delete_entries", side_effect=OSError("fixture failure")):
            report = cleaner.cleanup(self.root, apply=True)
        self.assertIn("tmp/run", self.paths(report, "failed"))
        self.assertTrue(path.exists())

    def test_main_defaults_to_dry_run(self):
        path = self.workspace()
        out = io.StringIO()
        with mock.patch.object(cleaner, "ROOT", self.root), contextlib.redirect_stdout(out):
            self.assertEqual(cleaner.main([]), 0)
        self.assertIn("DRY RUN", out.getvalue())
        self.assertIn("would remove", out.getvalue())
        self.assertTrue(path.exists())
        with mock.patch.object(cleaner, "ROOT", self.root), contextlib.redirect_stdout(out):
            self.assertEqual(cleaner.main(["--apply"]), 0)
        self.assertIn("removed", out.getvalue())
        self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()
