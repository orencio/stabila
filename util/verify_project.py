"""Check project documentation links, identifiers, version and governance invariants."""

from __future__ import annotations

from pathlib import Path
import re
import sys
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    failures: list[str] = []
    def require(condition: bool, message: str) -> None:
        if not condition:
            failures.append(message)

    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    require(bool(re.fullmatch(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\+m(?:0|[1-9][0-9]*)", version)), "Invalid VERSION")
    ignores = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    for item in ("/bin/", "/tmp/", "/target/"):
        require(item in ignores, f"Missing ignore rule: {item}")
    require((ROOT / "lib" / "__init__.py").is_file(), "Missing lib package initializer")
    require((ROOT / "lib" / "historical_sources.py").is_file(), "Missing historical source module in lib/")
    require(not (ROOT / "historical_sources.py").exists(), "Historical source module must not be duplicated at project root")
    require((ROOT / "CLAUDE.md").read_text(encoding="utf-8").strip() == "@AGENTS.md", "CLAUDE.md must delegate to AGENTS.md")

    required = {"REQ": "REQUIREMENTS.md", "TSK": "ROADMAP.md", "DEB": "TECHNICAL_DEBT.md", "HAM": "HANDOUT.md"}
    for prefix, filename in required.items():
        raw = (ROOT / "docs" / filename).read_text(encoding="utf-8")
        regex = rf"(?m)^\|\s*({prefix}-\d{{3,}})\s*\|" if prefix != "HAM" else r"(?m)^##\s+(HAM-\d{3,})\b"
        ids = re.findall(regex, raw)
        require(bool(ids) and len(ids) == len(set(ids)), f"Missing or duplicate {prefix} records: {filename}")

    record_files = sorted((ROOT / "docs" / "decisions").glob("DEC-*/*.md"))
    records = {}
    for path in record_files:
        identity = path.stem
        require(path.parent.name == identity and bool(re.fullmatch(r"DEC-\d{3,}", identity)), f"Decision path mismatch: {path.name}")
        require(identity not in records, f"Duplicate decision: {identity}")
        raw = path.read_text(encoding="utf-8")
        match = re.search(r"(?m)^- \*\*Status:\*\* (accepted|proposed|rejected|superseded|obsolete)$", raw)
        require(match is not None, f"Missing decision status: {identity}")
        records[identity] = match.group(1) if match else None
    index = (ROOT / "docs" / "DECISIONS.md").read_text(encoding="utf-8")
    indexed = {}
    for line in index.splitlines():
        if not line.startswith("- "):
            continue
        match = re.fullmatch(r"- (accepted|proposed|rejected|superseded|obsolete) (DEC-\d{3,}) .+ \[?\(\[\2\.md\]\(decisions/\2/\2\.md\)\)\]?", line)
        require(bool(match), f"Invalid decision index entry: {line}")
        if match:
            status, identity = match.groups()
            require(identity not in indexed, f"Duplicate indexed decision: {identity}")
            indexed[identity] = status
    require(records == indexed, "Decision records and index do not match")

    # Inspect only current project documents, not immutable source evidence or secret paths.
    paths = [ROOT / "README.md", ROOT / "examples" / "reference" / "README.md", ROOT / "examples" / "historical_reference" / "README.md", *(ROOT / "docs").glob("*.md"), *record_files]
    for path in paths:
        for target in re.findall(r"\]\(([^\s)]+)\)", path.read_text(encoding="utf-8")):
            if re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", target) or target.startswith("#"):
                continue
            relative = unquote(target.split("#", 1)[0])
            dest = (path.parent / relative).resolve()
            require(dest.is_relative_to(ROOT) and dest.exists(), f"Broken/outside local link: {path.relative_to(ROOT)} -> {target}")
    if failures:
        print("\n".join(failures), file=sys.stderr)
        return 1
    print(f"PASS: version {version}, ignore rules, {len(records)} decision records, local links in {len(paths)} current documents")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
