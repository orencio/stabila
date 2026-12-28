"""Conservative cleanup of explicitly owned, sealed disposable workspaces.

This POSIX-only utility uses directory-relative operations and cooperative
advisory locks. It cannot infer whether arbitrary files are safe to delete.
See ``owned_workspace`` for opt-in producer integration.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
from typing import Iterator

try:
    import fcntl
except ImportError:  # Windows: fail closed, rather than weakening the checks.
    fcntl = None

ROOT = Path(__file__).resolve().parents[1]
MARKER = ".cleanup-owned.json"
MAX_MANIFEST = 8 * 1024 * 1024
CATEGORIES = {
    "temporary": ("tmp",),
    "build": ("target",),
    "debug": ("tmp", "debug"),
    "distribution": ("target", "dist"),
}
RESERVED = {"tmp": {"debug"}, "target": {"debug", "dist"}}


class UnsafeWorkspace(Exception):
    """The workspace cannot be proven eligible for deletion."""


def _check_platform() -> None:
    if fcntl is None or not hasattr(os, "O_NOFOLLOW") or not hasattr(os, "O_DIRECTORY"):
        raise UnsafeWorkspace("safe cleanup requires POSIX directory descriptors and flock")


def _directory_flags() -> int:
    return os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


def _check_directory(fd: int, device: int) -> None:
    info = os.fstat(fd)
    if not stat.S_ISDIR(info.st_mode) or info.st_dev != device or info.st_uid != os.getuid():
        raise UnsafeWorkspace("directory has unexpected ownership or filesystem")


def _root_fd(root: Path) -> int:
    # The root is fixed by the CLI. API consumers supply a real project root.
    if root.absolute() != root.resolve(strict=True):
        raise UnsafeWorkspace("repository root must not contain symlink or traversal components")
    fd = os.open(root, _directory_flags())
    try:
        _check_directory(fd, os.fstat(fd).st_dev)
    except BaseException:
        os.close(fd)
        raise
    return fd


@contextlib.contextmanager
def _open_directory(parent: int, name: str, device: int) -> Iterator[int]:
    fd = os.open(name, _directory_flags(), dir_fd=parent)
    try:
        _check_directory(fd, device)
        yield fd
    finally:
        os.close(fd)


def _same_entry(parent: int, name: str, fd: int) -> None:
    a = os.stat(name, dir_fd=parent, follow_symlinks=False)
    b = os.fstat(fd)
    if (a.st_dev, a.st_ino) != (b.st_dev, b.st_ino):
        raise UnsafeWorkspace("directory or marker was replaced")


def _fingerprint(info: os.stat_result, device: int) -> list[int]:
    if info.st_dev != device or info.st_uid != os.getuid():
        raise UnsafeWorkspace("entry has unexpected ownership or filesystem")
    if stat.S_ISREG(info.st_mode):
        if info.st_nlink != 1:
            raise UnsafeWorkspace("hard-linked file")
    elif not stat.S_ISDIR(info.st_mode):
        raise UnsafeWorkspace("symlink or non-regular filesystem entry")
    return [info.st_dev, info.st_ino, info.st_mode, info.st_nlink,
            info.st_size, info.st_mtime_ns, info.st_ctime_ns]


def _snapshot(fd: int, device: int, prefix: str = "") -> dict[str, list[int]]:
    entries: dict[str, list[int]] = {}
    for name in sorted(os.listdir(fd)):
        if not prefix and name == MARKER:
            continue
        if name in {".git", MARKER}:
            raise UnsafeWorkspace("nested Git metadata or ownership marker")
        relative = f"{prefix}{name}"
        info = os.stat(name, dir_fd=fd, follow_symlinks=False)
        entries[relative] = _fingerprint(info, device)
        if stat.S_ISDIR(info.st_mode):
            with _open_directory(fd, name, device) as child:
                _same_entry(fd, name, child)
                if _fingerprint(os.fstat(child), device) != entries[relative]:
                    raise UnsafeWorkspace("directory changed during inventory")
                entries.update(_snapshot(child, device, relative + "/"))
    return entries


def _identity(fd: int) -> list[int]:
    info = os.fstat(fd)
    return [info.st_dev, info.st_ino]


def _marker_check(fd: int, device: int) -> None:
    info = os.fstat(fd)
    _fingerprint(info, device)
    if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_MANIFEST:
        raise UnsafeWorkspace("invalid ownership marker")


def _git_marker(path: Path) -> bool:
    """Treat only a demonstrably empty ancestor metadata directory as absent."""
    marker = path / ".git"
    try:
        info = marker.lstat()
    except FileNotFoundError:
        return False
    if stat.S_ISDIR(info.st_mode):
        with os.scandir(marker) as entries:
            return next(entries, None) is not None
    return True  # Non-directory markers, including Git worktree files, need verification.


def _tracked(root: Path, relative: str) -> bool:
    # Nested worktrees enclosing a candidate are uncertain and are preserved;
    # repositories inside the candidate are rejected by the inventory.
    if any(os.path.lexists(p / ".git") for p in (root / relative).parents
           if p != root and root in p.parents):
        raise UnsafeWorkspace("candidate is inside a nested Git worktree")
    # Without a .git at or above the root, there is no enclosing worktree.
    if not any(_git_marker(p) for p in (root, *root.parents)):
        return False
    try:
        result = subprocess.run(
            ["git", "--literal-pathspecs", "-C", str(root), "ls-files", "--cached", "-z", "--", relative],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10,
            env={key: value for key, value in os.environ.items() if not key.startswith("GIT_")},
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise UnsafeWorkspace("could not verify tracked-file status using Git") from exc
    return bool(result.stdout)


@contextlib.contextmanager
def owned_workspace(root: Path, category: str, name: str, *,
                    debug_target: bool = False) -> Iterator[Path]:
    """Create and lock a new task-owned workspace; seal it on successful exit.

    This is an opt-in producer contract, not an adopter of existing files.
    Write exclusively in the yielded new directory, close all resources before
    exiting, and never write or reopen the directory after sealing. An aborted
    producer leaves an unsealed directory that cleanup will preserve. A debug
    producer uses tmp/debug by default, or target/debug with debug_target=True.
    """
    _check_platform()
    root = Path(root).absolute()
    if category not in CATEGORIES or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", name):
        raise ValueError("invalid category or workspace name")
    if debug_target and category != "debug":
        raise ValueError("debug_target is only valid for debug workspaces")
    parts = ("target", "debug") if debug_target else CATEGORIES[category]
    if len(parts) == 1 and name in RESERVED[parts[0]]:
        raise ValueError("reserved workspace name")
    relative = "/".join((*parts, name))
    if _tracked(root, relative):
        raise UnsafeWorkspace("workspace overlaps tracked files")
    root_fd = _root_fd(root)
    with contextlib.ExitStack() as stack:
        stack.callback(os.close, root_fd)
        device = os.fstat(root_fd).st_dev
        parent = root_fd
        for part in parts:
            try:
                os.mkdir(part, mode=0o700, dir_fd=parent)
            except FileExistsError:
                pass
            parent = stack.enter_context(_open_directory(parent, part, device))
        os.mkdir(name, mode=0o700, dir_fd=parent)  # Existing workspace: refuse.
        fd = stack.enter_context(_open_directory(parent, name, device))
        marker = os.open(MARKER, os.O_CREAT | os.O_EXCL | os.O_RDWR | os.O_NOFOLLOW,
                         0o600, dir_fd=fd)
        stack.callback(os.close, marker)
        fcntl.flock(marker, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield root / relative
        _same_entry(parent, name, fd)
        _same_entry(fd, MARKER, marker)
        # Some filesystems snapshot directory listings when the handle opens.
        # Reopen the pinned directory after production, keeping the marker locked.
        with _open_directory(fd, ".", device) as inventory_fd:
            entries = _snapshot(inventory_fd, device)
        manifest = json.dumps({"format": 1, "identity": _identity(fd),
                               "entries": entries}, sort_keys=True).encode("utf-8")
        if len(manifest) > MAX_MANIFEST:
            raise UnsafeWorkspace("ownership manifest exceeds size limit; workspace remains unsealed")
        with os.fdopen(os.dup(marker), "wb") as stream:
            stream.write(manifest)
            stream.flush()
            os.fsync(stream.fileno())


def _load_manifest(fd: int, marker: int, device: int) -> dict[str, list[int]]:
    _marker_check(marker, device)
    with os.fdopen(os.dup(marker), "rb") as stream:
        raw = stream.read(MAX_MANIFEST + 1)
    if len(raw) > MAX_MANIFEST:
        raise UnsafeWorkspace("ownership manifest exceeds size limit")
    try:
        payload = json.loads(raw)
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise UnsafeWorkspace("unsealed or invalid ownership manifest") from exc
    if not isinstance(payload, dict) or payload.get("format") != 1 or payload.get("identity") != _identity(fd):
        raise UnsafeWorkspace("ownership manifest has unexpected format or directory identity")
    snapshot = _snapshot(fd, device)
    if payload.get("entries") != snapshot:
        raise UnsafeWorkspace("workspace contents changed after sealing; preserved")
    return snapshot  # Only names obtained by live directory enumeration are used.


def _delete_entries(fd: int, device: int, snapshot: dict[str, list[int]],
                    relative: str, report, prefix: str = "") -> None:
    for name in sorted(os.listdir(fd)):
        if not prefix and name == MARKER:
            continue
        rel = prefix + name
        info = os.stat(name, dir_fd=fd, follow_symlinks=False)
        if snapshot.get(rel) != _fingerprint(info, device):
            raise UnsafeWorkspace(f"entry changed during cleanup: {rel!r}")
        if stat.S_ISDIR(info.st_mode):
            with _open_directory(fd, name, device) as child:
                if _fingerprint(os.fstat(child), device) != snapshot[rel]:
                    raise UnsafeWorkspace(f"directory changed during cleanup: {rel!r}")
                _same_entry(fd, name, child)
                _delete_entries(child, device, snapshot, relative, report, rel + "/")
                _same_entry(fd, name, child)
                os.rmdir(name, dir_fd=fd)
        else:
            # Recheck just before unlink; cooperation is required against races
            # from arbitrary uncooperative same-user processes.
            if _fingerprint(os.stat(name, dir_fd=fd, follow_symlinks=False), device) != snapshot[rel]:
                raise UnsafeWorkspace(f"file changed during cleanup: {rel!r}")
            os.unlink(name, dir_fd=fd)
        report("removed", f"{relative}/{rel}", "")


def cleanup(root: Path, *, scope: str = "all", include_dist: bool = False,
            apply: bool = False) -> list[tuple[str, str, str]]:
    """Return (status, repository-relative path, detail) reports.

    Unmarked, active, changed, tracked or otherwise uncertain resources are
    skipped. Deletion failures (including interrupted partial deletion) are
    reported, and no broad recursive deletion operation is used.
    """
    _check_platform()
    if scope not in {"all", *CATEGORIES}:
        raise ValueError("unknown cleanup scope")
    if scope == "distribution" and not include_dist:
        raise ValueError("distribution cleanup also requires include_dist=True")
    if include_dist and scope not in {"all", "distribution"}:
        raise ValueError("include_dist requires scope all or distribution")
    root = Path(root).absolute()
    reports: list[tuple[str, str, str]] = []

    def report(status: str, path: str, detail: str = "") -> None:
        reports.append((status, path, detail))

    def candidate(parent: int, name: str, relative: str, device: int) -> None:
        deleting = False
        try:
            with _open_directory(parent, name, device) as fd:
                _same_entry(parent, name, fd)
                try:
                    marker = os.open(MARKER, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
                except FileNotFoundError as exc:
                    raise UnsafeWorkspace("unregistered workspace (no ownership marker)") from exc
                try:
                    _marker_check(marker, device)
                    try:
                        fcntl.flock(marker, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    except BlockingIOError as exc:
                        raise UnsafeWorkspace("workspace is active or already being cleaned") from exc
                    _same_entry(fd, MARKER, marker)
                    if _tracked(root, relative):
                        raise UnsafeWorkspace("workspace contains tracked files")
                    snapshot = _load_manifest(fd, marker, device)
                    _same_entry(parent, name, fd)
                    if not apply:
                        for entry in sorted(snapshot, key=lambda p: (-p.count("/"), p)):
                            report("would remove", relative + "/" + entry)
                        report("would remove", relative + "/" + MARKER)
                        report("would remove", relative)
                        return
                    deleting = True
                    _delete_entries(fd, device, snapshot, relative, report)
                    _same_entry(fd, MARKER, marker)
                    _same_entry(parent, name, fd)
                    os.unlink(MARKER, dir_fd=fd)
                    report("removed", relative + "/" + MARKER)
                    os.rmdir(name, dir_fd=parent)
                    report("removed", relative)
                finally:
                    os.close(marker)
        except (UnsafeWorkspace, OSError, RecursionError) as exc:
            report("failed" if deleting else "skipped", relative, str(exc))

    def scan_bucket(parent: int, name: str, relative: str, device: int) -> None:
        try:
            with _open_directory(parent, name, device) as bucket:
                _same_entry(parent, name, bucket)
                for child in sorted(os.listdir(bucket)):
                    candidate(bucket, child, f"{relative}/{child}", device)
        except (UnsafeWorkspace, OSError) as exc:
            report("skipped", relative, str(exc))

    root_fd = _root_fd(root)
    try:
        device = os.fstat(root_fd).st_dev
        for base, primary in (("tmp", "temporary"), ("target", "build")):
            try:
                with _open_directory(root_fd, base, device) as parent:
                    _same_entry(root_fd, base, parent)
                    for name in sorted(os.listdir(parent)):
                        relative = f"{base}/{name}"
                        if name == "debug":
                            if scope in {"all", "debug"}:
                                scan_bucket(parent, name, relative, device)
                        elif base == "target" and name == "dist":
                            if include_dist and scope in {"all", "distribution"}:
                                scan_bucket(parent, name, relative, device)
                            else:
                                report("skipped", relative, "distribution preserved; explicit inclusion required")
                        elif scope in {"all", primary}:
                            candidate(parent, name, relative, device)
            except FileNotFoundError:
                continue
            except (UnsafeWorkspace, OSError) as exc:
                report("skipped", base, str(exc))
    finally:
        os.close(root_fd)
    return reports


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
        epilog="Explicitly owned, sealed workspaces only; unregistered files and active resources are preserved. "
               "The project root is derived from this script, not the current directory.")
    parser.add_argument("--scope", choices=("all", *CATEGORIES), default="all",
                        help="select temporary, build, debug, distribution, or all eligible workspaces (default: all)")
    parser.add_argument("--include-dist", action="store_true", help="explicitly include target/dist; still requires ownership")
    parser.add_argument("--apply", action="store_true", help="delete eligible workspaces; default is a read-only dry run")
    args = parser.parse_args(argv)
    if args.scope == "distribution" and not args.include_dist:
        parser.error("--scope distribution requires --include-dist")
    if args.include_dist and args.scope not in {"distribution", "all"}:
        parser.error("--include-dist requires --scope all or distribution")
    print("APPLY" if args.apply else "DRY RUN (no deletion)")
    try:
        reports = cleanup(ROOT, scope=args.scope, include_dist=args.include_dist, apply=args.apply)
    except (UnsafeWorkspace, OSError, ValueError) as exc:
        print(f"failed: {exc}", file=sys.stderr)
        return 1
    for status, path, detail in reports:
        print(f"{status}: {path!r}" + (f" ({detail})" if detail else ""))
    if not reports:
        print("No selected resources found.")
    return int(any(status == "failed" for status, _, _ in reports))


if __name__ == "__main__":
    raise SystemExit(main())
