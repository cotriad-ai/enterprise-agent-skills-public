# Author a portable skill

Start with one decision the skill should help a person make. Identify the required evidence, the check that could overturn the conclusion and the output the reviewer needs. Edit the source records below. Regeneration replaces managed package files.

## 1. Register the skill

Choose a unique ID of at most 64 characters. Use lowercase letters and digits separated by single hyphens. The ID becomes the package folder and the frontmatter name.

| Source | What to supply |
| --- | --- |
| [shortlist.json](shortlist.json) | For a GitHub reference, record `id`, `category`, `purpose`, `gate`, `upstream`, `repo_license` and a `source` link to the exact `SKILL.md` at a 40-character commit. An optional `related` link follows the same rule. Write an original workflow and review licensing separately. |
| [numerical.psv](numerical.psv) | For a locally authored numerical skill, give the helper name without `.py`, arguments, JSON result key and expected value. Use a dot for a nested key. |
| [industries.json](industries.json) | For an industry skill, pin the sector directory revision and line, name the review owner, risk, two read-only companion IDs, helper mode and normalization rules. Supply a small synthetic input and exact expected JSON object. The sector link records inspiration only. |
| [domains.psv](domains.psv) | Supply one row per category with its slug, acceptable evidence and domain safeguards. Reuse an existing category when possible. |

```text
id|category|helper|purpose|gate|cli example|key|answer
```

For example, the kinematics record pairs `science` with `kinematics 2 3 4`, `displacement.value` and `32`. The workflow must also explain how to verify the signed displacement in metres.

## 2. Define the workflow

Add one row to a file in [workflows](workflows/). Numerical workflows use `numerical.psv`, `statistics.psv` and `science.psv` under that folder. Use UTF-8, a single line per record, no header, no empty fields and no embedded pipe characters.

```text
id|required inputs|method|verification|result labels|synthetic input|expected signal|gold explanation
```

- State concrete inputs. Give a task-specific method and a distinct verification step. Write the gate as a decision the agent must make when evidence is missing or contradictory.
- Choose three to five distinct, comma-separated result labels. These become the exact JSON result keys.
- Give the synthetic input enough information for a narrow, testable conclusion. Use a short expected signal and include it verbatim in the explanation. Keep the explanation out of the input.
- Check the [registry](../tooling/registry.py) for routing, risk and access rules. A new helper needs a reviewed implementation in [tooling/helpers](../tooling/helpers/), packaging logic and positive and negative tests.

## 3. Review the generated package

The [renderer](../tooling/render.py) generates `skills/<category-slug>/<id>/`. At discovery, index only the two frontmatter fields. For example, the [infrastructure cost estimator](../skills/finops-governance/iac-predeploy-cost-estimator/SKILL.md) starts with this metadata.

```yaml
---
name: iac-predeploy-cost-estimator
description: "IaC predeploy cost estimator. Estimate pre-deployment cost changes from infrastructure definitions. Use with before and after resource quantities, rate card with effective date, billing units, region and horizon."
---
```

On activation, `SKILL.md` defines authority, workflow, stop conditions and delivery. Load `references/rubric.md` for evidence and confidence rules. Use `assets/report.md` for human review or `assets/report.json` for machine review. The packaged `scripts/verify.py` checks the JSON contract. Keep references and helpers local to the exported folder.

If an essential input is missing, name it and stop. A blocked estimate might return this object.

```json
{
  "skill": "iac-predeploy-cost-estimator",
  "status": "blocked",
  "result": {},
  "findings": [],
  "proposals": [],
  "missing": ["Supply the applicable rate per instance-hour."],
  "side_effects": []
}
```

## 4. Rebuild and test

Run from the repository root in the prepared test environment.

```sh
python3 -m tooling.build --write
bash scripts/check.sh
git status --short
git diff --stat
```

Review generated files, including untracked additions. Confirm that the [security policy](SECURITY-POLICY.md) is preserved, then exercise all three [evaluation cases](EVALUATION.md) on an isolated runner. Record failures and untested behavior before recommending adoption.
