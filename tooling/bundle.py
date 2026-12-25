"""Export selected portable packages to a new, flat directory without installing them."""
import argparse
from pathlib import Path
import shutil
import sys
from .build import synchronize
from .industries import groups
from .registry import ROOT, registry, MEDD_ROOT
from .render import package


def export(destination, *, names=(), departments=(), industries=(), everything=False):
    synchronize()
    entries = registry()
    destination = destination.resolve()
    if destination.is_relative_to(ROOT) and not destination.is_relative_to(ROOT / "dist"):
        raise ValueError("Choose a fresh directory under dist/ or outside this repository")
    if set(names) - {s.name for s in entries} or set(departments) - {s.department for s in entries}:
        raise ValueError("Unknown skill ID or department slug")
    sectors = groups(entries)
    if set(industries) - sectors.keys():
        raise ValueError("Unknown industry. Check INDUSTRIES.md for export keys")
    selected = set(names).union(*(sectors[key] for key in industries))
    chosen = [s for s in entries if everything or s.name in selected or s.department in departments]
    if not chosen or (everything and (selected or departments)):
        raise ValueError("Select --all or one or more --skill, --industry or --department values")
    destination.mkdir(exist_ok=False, parents=True)
    for s in chosen:
        paths = [p for p, _ in package(s) if p.is_relative_to(s.path)]
        if s.path == MEDD_ROOT:
            paths.extend([s.path / "assets/deal-review-memo-template.md", s.path / "references/meddpicc-rubric.md"])
        for p in paths:
            target = destination / s.name / p.relative_to(s.path)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / p, target)
    return len(chosen)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("destination", type=Path)
    cli.add_argument("--skill", action="append", default=[])
    cli.add_argument("--department", action="append", default=[])
    cli.add_argument("--industry", action="append", default=[], help="specialist and supporting skills")
    cli.add_argument("--all", action="store_true")
    args = cli.parse_args()
    try:
        print("Packages exported:", export(args.destination, names=args.skill,
                                          departments=args.department, industries=args.industry,
                                          everything=args.all))
    except (ValueError, OSError) as exc:
        sys.exit(str(exc))
