"""Validated sources of truth for the enterprise skill catalog."""
from dataclasses import dataclass
import json
from pathlib import Path
from . import industries
from .specialties import ROUTING, TRAINING, title
import re

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "spec"
ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
ORIGIN = re.compile(r"https://github\.com/[\w.-]+/[\w.-]+/blob/[0-9a-f]{40}/(?:[\w.%+-]+/)*SKILL\.md")
SENSITIVE = {
    "GTM - Sales", "GTM - RevOps", "Customer Support", "DevOps & SRE", "Cloud Platforms",
    "FinOps & Governance", "Infrastructure as Code", "Compliance & Privacy", "Finance & Accounting",
    "Legal", "HR & Recruiting", "Security & Identity", "Payments & Billing", "Workplace Productivity",
    "Databases & Data Engineering", "AI & Machine Learning", "AI Agents & Skills",
}
LOCAL = {
    "word-document-editor", "presentation-builder", "spreadsheet-model-builder",
    "pdf-extraction", "webapp-testing", "incremental-implementation", "tdd-worktree-builder",
    "canvas-design", "slack-gif-creator", "voiceover-draft", "audio-transcription",
    "image-generation", "remotion-captions", "remotion-maps", "remotion-render",
    "data-visualization", "build-dashboard", "json-canvas", "wiki-builder", "lesson-generator",
    "obsidian-bases", "figma-generate-design", "figma-add-prototyping", "skill-creator",
}
WORKFLOWS = SPEC / "workflows"


def slug(name):
    return re.sub("[^a-z0-9]+", "-", name.lower()).strip("-")


@dataclass(frozen=True)
class Skill:
    row: dict
    evidence: str
    guidance: str
    inputs: str
    method: str
    verification: str
    fields: tuple
    example: str
    signal: str
    rationale: str

    @property
    def name(self):
        return self.row["id"]

    @property
    def department(self):
        return slug(self.row["category"])

    @property
    def path(self):
        return Path("skills") / self.department / self.name

    @property
    def industry(self):
        return "checker" in self.row

    @property
    def ownership(self):
        return self.row.get("owner", self.row["category"] + " team")

    @property
    def risk(self):
        if self.industry:
            return self.row["risk"]
        if self.row["category"] in SENSITIVE or self.name in {
            "appsec-diff-review", "tdd-worktree-builder", "audio-transcription", "voiceover-draft",
            "form-responses", "recipe-collect-form-responses", "user-research", "skill-scanner"
        }:
            return "High"
        if self.row["category"] in {"Education & Training", "Design & UX", "Content & Editorial"} and self.name not in LOCAL:
            return "Low"
        return "Medium"

    @property
    def local(self):
        return self.name in LOCAL or self.name in TRAINING

    @property
    def access(self):
        return "Read-only + isolated local output" if self.local else "Read-only"

    @property
    def description(self):
        purpose = ROUTING.get(self.name, self.row["purpose"])
        return title(self.name) + ". " + purpose + " Use with " + self.inputs.rstrip(".") + "."

    @property
    def helper(self):
        return self.row.get("helper")

    def command(self, root="."):
        if not self.helper:
            raise ValueError("No numerical helper")
        flags = "-I" if self.helper == "symbolic" else "-I -S"
        script = Path(root) / "scripts" / (self.helper + ".py")
        return f"python3 {flags} {script} {self.row['cli']}"

    @property
    def calculators(self):
        return self.row["category"] in {
            "FinOps & Governance", "Finance & Accounting", "GTM - RevOps", "Advertising & Measurement",
            "Data & Analytics", "E-commerce & Retail", "Operations & Procurement", "Payments & Billing",
            "Partnerships", "HR & Recruiting", "Marketing", "GTM - Sales", "Customer Support",
            "User Research", "Product Management", "Workplace Productivity", "Documents & Presentations",
            "Cloud Platforms", "DevOps & SRE", "AI & Machine Learning", "Infrastructure as Code",
        }


def numerical():
    columns = "id category helper purpose gate cli key answer".split()
    for i, line in enumerate((SPEC / "numerical.psv").read_text(encoding="utf-8").splitlines(), 1):
        values = line.split("|")
        if len(values) != len(columns) or not all(v.strip() == v and v for v in values):
            raise ValueError(f"numerical.psv:{i} expected {len(columns)} fields")
        row = dict(zip(columns, values))
        if row["helper"] not in {"arithmetic", "statistics_calc", "science", "symbolic"}:
            raise ValueError(f"numerical.psv:{i} unknown calculator")
        if not re.fullmatch(r"[A-Za-z0-9_ +*/.,=()'-]+", row["cli"]):
            raise ValueError(f"numerical.psv:{i} invalid example")
        yield row


def registry():
    domains = {}
    for line in (SPEC / "domains.psv").read_text(encoding="utf-8").splitlines():
        key, evidence, guidance = line.split("|")
        if key in domains or not evidence.strip() or not guidance.strip():
            raise ValueError(f"Invalid department rubric {key}")
        domains[key] = evidence, guidance
    records = {}
    for file in sorted(WORKFLOWS.glob("*.psv")):
        for i, line in enumerate(file.read_text(encoding="utf-8").splitlines(), 1):
            values = [part.strip() for part in line.split("|")]
            if len(values) != 8 or not all(values) or values[0] in records:
                raise ValueError(f"{file.name}:{i} expected unique ID and seven nonempty fields")
            name, inputs, method, check, labels, example, signal, rationale = values
            fields = tuple(item.strip() for item in labels.split(","))
            if not 3 <= len(fields) <= 5 or len(set(fields)) != len(fields) or not all(fields):
                raise ValueError(f"{name} needs 3-5 distinct result fields")
            if signal.casefold() not in rationale.casefold():
                raise ValueError(f"{name} gold explanation does not include required signal")
            records[name] = inputs, method, check, fields, example, signal, rationale
    source = json.loads((SPEC / "shortlist.json").read_text(encoding="utf-8"))
    if any(not r.get("source") or {"helper", "checker", "inspiration"} & r.keys() for r in source):
        raise ValueError("Every shortlisted workflow needs a pinned source")
    skills = []
    for row in [*source, *numerical(), *industries.records(SPEC / "industries.json")]:
        name = row["id"]
        if not ID.fullmatch(name) or len(name) > 64 or name not in records:
            raise ValueError(f"Invalid, duplicate or missing workflow for {name}")
        for key in ("source", "related"):
            if key in row and (not ORIGIN.fullmatch(row[key]) or "/../" in row[key]):
                raise ValueError(f"{name} has unpinned or invalid origin")
        skill = Skill(row, *domains[slug(row["category"])], *records.pop(name))
        if not ID.fullmatch(skill.department) or len(skill.description) > 1024 or re.search(r"[<>\n]", skill.description):
            raise ValueError(f"{name} metadata invalid")
        skills.append(skill)
    if set(domains) != {s.department for s in skills}:
        raise ValueError("Unused department guidance")
    if records:
        raise ValueError(f"Unknown workflows {list(records)}")
    for attr in ("description", "method", "verification", "example"):
        if len(set(getattr(s, attr) for s in skills)) != len(skills):
            raise ValueError(f"Duplicate {attr} in skill definitions")
    industries.groups(skills)
    return skills

MEDD_ROOT = Path("skills/gtm-sales/discovery-call-meddpicc")
