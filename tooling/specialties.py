"""Narrow routing hints and tool-specific execution limits for selected workflows."""
TERMS = {
    "api": "API", "apis": "APIs", "ai": "AI", "seo": "SEO", "geo": "GEO", "soc2": "SOC 2",
    "qa": "QA", "ci": "CI", "iam": "IAM", "aws": "AWS", "gcp": "GCP", "gke": "GKE", "cro": "CRO",
    "tdd": "TDD", "gtm": "GTM", "revops": "RevOps", "meddpicc": "MEDDPICC", "crm": "CRM",
    "finops": "FinOps", "iac": "IaC", "k8s": "Kubernetes", "appsec": "AppSec", "sre": "SRE",
    "pr": "PR", "prd": "PRD", "hr": "HR", "qbr": "QBR", "ebr": "EBR", "ssl": "SSL",
    "ux": "UX", "ui": "UI", "gdpr": "GDPR", "ccpa": "CCPA", "gif": "GIF", "gws": "Google Workspace",
    "hf": "Hugging Face", "saas": "SaaS", "ml": "ML", "dbt": "dbt", "rag": "RAG", "rfp": "RFP",
    "pci": "PCI", "dss": "DSS", "nda": "NDA", "pdf": "PDF", "ecs": "ECS", "aso": "ASO",
    "claude": "Claude", "appinsights": "Application Insights", "gitlab": "GitLab", "github": "GitHub",
    "langchain": "LangChain", "terraform": "Terraform", "stripe": "Stripe", "promql": "PromQL",
    "postgresql": "PostgreSQL", "dockerfile": "Dockerfile", "jenkinsfile": "Jenkinsfile",
    "opentelemetry": "OpenTelemetry", "figma": "Figma", "remotion": "Remotion", "cloudformation": "CloudFormation",
    "google": "Google", "azure": "Azure", "slack": "Slack", "amazon": "Amazon", "shopify": "Shopify",
    "react": "React", "huggingface": "Hugging Face", "json": "JSON", "vercel": "Vercel",
    "cli": "CLI", "helm": "Helm", "obsidian": "Obsidian", "gitops": "GitOps", "prometheus": "Prometheus"
}


def title(name):
    parts = name.split("-")
    return " ".join(TERMS.get(part, part.capitalize() if i == 0 else part) for i, part in enumerate(parts))


ROUTING = {
    "discovery-call-meddpicc": "Qualify a B2B deal using MEDDPICC on discovery transcripts, notes or buyer emails. Check CRM stage inflation, approval gaps and draft follow-up questions.",
    "terraform-blast-radius": "Review saved Terraform plan JSON offline for replacements, deletes, unknowns and impact. Never run Terraform.",
    "aws-ops-and-iam-review": "Review AWS IAM trust, access boundaries and evidence of operational use.",
    "stripe-best-practices": "Review Stripe integration and test-mode payment events for duplicate handling and safe recovery.",
    "postgresql-table-design": "Design PostgreSQL tables, constraints and indexes from workload and integrity requirements.",
    "spec-driven-prd": "Draft a product requirements document (PRD) from discovery evidence and trace requirements to acceptance cases.",
    "huggingface-vision-trainer": "Plan or run a bounded local Hugging Face vision experiment on an approved image dataset.",
    "train-sentence-transformers": "Evaluate or fine-tune a local Sentence Transformers encoder or reranker on labeled retrieval pairs.",
    "figma-add-prototyping": "Map Figma frames to interactive transitions or build a local clickable prototype from an authorized export.",
    "figma-generate-design": "Design a Figma-compatible local screen specification or mockup from an approved library export.",
    "appsec-diff-review": "Review a supplied code diff against defensive application security controls and propose regression tests.",
    "tdd-worktree-builder": "Plan test-driven development (TDD) in a Git worktree, or implement an authorized change in an isolated local sandbox.",
    "remotion-render": "Plan or render a trusted local Remotion composition into video, audio or stills and verify the export.",
    "skill-creator": "Draft enterprise SKILL.md packages and compare triggers and outcomes with an approved internal evaluation set.",
}

TRAINING = {
    "train-sentence-transformers": """Choose a bi-encoder for independent retrieval embeddings or a cross-encoder for ranking a bounded candidate set. For paired positives, exclude duplicate positives from in-batch negatives. Freeze the split, checkpoint, tokenizer and evaluation cutoff. For an authorized local run, start with one small batch to check shapes and loss, then train within the given step and time limits using an approved installed trainer. Save a new local checkpoint. Compare recall at K for retrieval or a rank metric for reranking, including per-query regressions.""",
    "huggingface-vision-trainer": """Use an approved local model and processor. Verify label IDs and inspect transformed boxes or masks alongside each image. Restrict augmentation to training. Run a one-batch sanity check, then train within the approved time and resource budget using a trusted installed trainer. Select the checkpoint on validation only. Report held-out classification F1, detection precision across overlap thresholds or segmentation IoU as appropriate, with per-class errors and a local artifact manifest.""",
}

SPECIAL = {
    "figma-add-prototyping": "If a clickable deliverable is requested, build a local HTML prototype with linked frame sections and accessible keyboard controls from authorized exports. Preserve state through Back and Cancel. Test every transition offline. Include a handoff table of Figma frame IDs, triggers and destinations. Never edit a shared Figma document.",
    "figma-generate-design": "For a requested draft, compose a local mockup from authorized assets. Include a component mapping and constraints for rebuilding the frame in Figma. Distinguish a mockup from a native frame. Never edit the shared design library.",
    "skill-creator": "For a requested package, create a new local folder matching a lowercase hyphenated name. Include name and description in SKILL.md, concrete boundaries, a referenced rubric, a result template and a deterministic local verifier. Keep tests and source records outside the installable folder. Never auto-install or overwrite another skill.",
    "build-dashboard": "For an interactive deliverable, create a local self-contained report using sanitized aggregates and no remote assets. Check filter combinations, totals, empty states and keyboard access. Do not publish.",
    "data-visualization": "If a chart is requested, render from the approved table locally with labeled units and a source caption. Compare plotted values with the table and provide a text equivalent.",
    "remotion-render": "Use the approved installed renderer and the exact audited composition ID. Check local assets and fonts, select codec and frame bounds, then produce a new local file. Never fetch missing media or execute arbitrary project hooks.",
    **TRAINING,
}
