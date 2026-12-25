"""Rebuild or check the catalog, skill packages and synthetic evaluation cases."""
import argparse
from collections import defaultdict
from pathlib import Path
import sys

from .registry import MEDD_ROOT, ROOT, registry
from .render import dump, package
from .numerical import guide
from . import industries


def catalog(skills):
    grouped = defaultdict(list)
    for skill in skills:
        grouped[skill.department].append(skill)
    lines = [
        "# Enterprise agent skills", "",
        f"{len(skills)} packages across {len(grouped)} departments and specialties. "
        "All are candidates for evaluation. Owner roles and risk tiers are provisional.",
        "", "[Browse by industry](INDUSTRIES.md) · [Math and science](MATH.md)", "",
        "Every upstream link is pinned to a Git commit. A source link is not an installation instruction.",
        "", " | ".join(f"[{group[0].row['category']} ({len(group)})](#{slug})"
                        for slug, group in sorted(grouped.items())), ""
    ]
    for dept, entries in sorted(grouped.items()):
        lines.extend([f"## {dept}", "",
                      "| Skill | Outcome | Proposed owner | Risk | Access | Evidence |",
                      "| --- | --- | --- | --- | --- | --- |"])
        for s in sorted(entries, key=lambda x: x.name):
            reference = (f"[Local calculator]({s.path}/scripts/{s.helper}.py)" if s.helper
                         else f"[Sector reference]({s.row['inspiration']})" if s.industry
                         else f"[Source]({s.row['source']})")
            lines.append(f"| [{s.name}]({s.path}/SKILL.md) | {s.row['purpose']} | {s.ownership} | "
                         f"{s.risk} | {s.access} | {reference} · "
                         f"[Case](evals/{dept}/{s.name}.json) |")
        lines.append("")
    return "\n".join(lines)


def catalog_entry(s):
    item = dict(name=s.name, description=s.description, path=str(s.path), category=s.row["category"],
                proposed_owner=s.ownership, risk=s.risk, access=s.access, status="evaluation",
                origin="local" if s.helper else "shortlist", source=s.row.get("source"))
    if s.industry:
        item.update(origin="industry", industry=s.department, inspiration=s.row["inspiration"],
                    companions=s.row["companions"])
    return item


def outputs(skills):
    yield Path("CATALOG.md"), catalog(skills)
    yield Path("MATH.md"), guide(skills)
    yield Path("INDUSTRIES.md"), industries.guide(skills)
    yield Path("catalog.json"), dump([catalog_entry(s) for s in skills])
    for skill in skills:
        yield from package(skill)


def synchronize(write=False):
    skills = registry()
    expected = {MEDD_ROOT / "assets/deal-review-memo-template.md",
                MEDD_ROOT / "references/meddpicc-rubric.md"}
    problems = []
    updated = 0
    for prefix in ("skills", "evals"):
        paths = [ROOT / prefix, *(ROOT / prefix).rglob("*")]
        if any(path.is_symlink() for path in paths):
            raise ValueError(f"Symlink under {prefix}")
    for path, content in outputs(skills):
        if path in expected:
            raise ValueError(f"Duplicate output {path}")
        expected.add(path)
        destination = ROOT / path
        if destination.is_symlink():
            raise ValueError(f"Refusing symlink {path}")
        if destination.is_file() and destination.read_bytes() == content.encode():
            continue
        if write:
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(content.encode())
            updated += 1
        else:
            problems.append(f"Missing or out of date: {path}")
    for prefix in ("skills", "evals"):
        for item in (ROOT / prefix).rglob("*"):
            if not item.is_file() or item.name in (".DS_Store", ".gitkeep") or "__pycache__" in item.parts:
                continue
            if item.relative_to(ROOT) not in expected:
                problems.append(f"Unmanaged file: {item.relative_to(ROOT)}")
    for path in expected:
        if not (ROOT / path).is_file():
            problems.append(f"Missing file: {path}")
    if problems:
        raise ValueError("\n".join(problems[:12]) + f"\n{len(problems)} discrepancies")
    print(f"{len(skills)} skills, {len({s.department for s in skills})} categories, "
          f"{len(expected)} files checked, {updated} updated")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="regenerate managed outputs")
    try:
        synchronize(parser.parse_args().write)
    except (ValueError, OSError) as error:
        sys.exit(str(error))
