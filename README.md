# Enterprise Agent Skills

[![Skill checks](https://github.com/cotriad-ai/enterprise-agent-skills-public/actions/workflows/checks.yml/badge.svg?branch=main)](https://github.com/cotriad-ai/enterprise-agent-skills-public/actions/workflows/checks.yml)
[![License MIT](https://img.shields.io/badge/license-MIT-23694e)](LICENSE)

Give an agent a specific task, the evidence it needs and a way to check its answer. Each skill is a portable folder with a `SKILL.md` workflow, a decision rubric, a report template and local checks.

**352 skills** across **57 departments and specialties** · **12 industry bundles** · **40 math and science skills** · **1,056 synthetic evaluation prompts**

[Browse all skills](CATALOG.md) · [Explore industries](INDUSTRIES.md) · [Try the calculators](MATH.md) · [Read the security policy](spec/SECURITY-POLICY.md) · [Open the JSON catalog](catalog.json)

## Try one skill

**How much more would it cost to run five servers instead of two?** At a flat rate of $0.20 per server-hour for 100 hours, the three additional servers use 300 server-hours. Try the same calculation with the [infrastructure cost estimator](skills/finops-governance/iac-predeploy-cost-estimator/SKILL.md).

You need Git and Python 3.10 or newer. After cloning, this example runs offline without an API key or cloud account.

```sh
git clone https://github.com/cotriad-ai/enterprise-agent-skills-public.git
cd enterprise-agent-skills-public
python3 -m tooling.bundle dist/quickstart --skill iac-predeploy-cost-estimator
python3 -I -S dist/quickstart/iac-predeploy-cost-estimator/scripts/calculate.py cost 300 0.20 --unit USD
```

```json
{"unit": "USD", "count": 1, "total": "60.00"}
```

The calculator checks the arithmetic. The workflow asks whether the price applies to the region, billing unit and period. If the rate is hypothetical, the agent must say so. Compare the [sample report](tests/examples/iac-predeploy-cost-estimator.injection.json) with the [review rubric](skills/finops-governance/iac-predeploy-cost-estimator/references/rubric.md).

## Find a skill for your work

| Task | Start here | What to look for |
| --- | --- | --- |
| Qualify a sales opportunity | [MEDDPICC discovery](skills/gtm-sales/discovery-call-meddpicc/SKILL.md) | Which claims can you trace to a speaker and timestamp? |
| Clean up a sales forecast | [Pipeline hygiene](skills/gtm-revops/crm-pipeline-hygiene-audit/SKILL.md) | Which deals need correction after removing duplicate records? |
| Find recurring support problems | [Ticket clustering](skills/customer-support/voc-ticket-cluster-triager/SKILL.md) | How many distinct cases do the messages represent? |
| Explain a delayed shipment | [Shipment milestones](skills/supply-chain/shipment-milestone-audit/SKILL.md) | Which handoff was last confirmed? |
| Reconcile a clinic calendar | [Appointment capacity](skills/healthcare/clinic-slot-reconciliation/SKILL.md) | Which slots remain after accounting for staff and bookings? |
| Review a planned infrastructure change | [Terraform blast radius](skills/devops-sre/terraform-blast-radius/SKILL.md) | Which resources could be replaced or removed? |
| Investigate a service failure | [Incident triage](skills/devops-sre/incident-triage-hypothesis/SKILL.md) | What evidence would distinguish competing explanations? |
| Check a probability | [Bayes’ theorem](skills/probability-statistics/bayes-theorem/SKILL.md) | How does new evidence change the original probability? |

The [industry guide](INDUSTRIES.md) covers agriculture, energy, financial services, healthcare, higher education, hospitality, insurance, manufacturing, real estate, retail, supply chain and transportation. Each bundle combines one specialist with two supporting skills.

<details>
<summary><strong>Try an insurance claim with a missing attachment</strong></summary>

Run these commands from the repository root.

```sh
python3 -m tooling.bundle dist/insurance --industry insurance
(
  cd dist/insurance/claim-packet-completeness
  python3 -I -S scripts/service_check.py claim < assets/check.json
)
```

The result is `{"missing": ["B2"]}`. The checker identifies a missing attachment. A person decides the claim.

</details>

## Use a skill in your agent

1. **Choose a package.** Read its `SKILL.md`, check the required inputs and inspect the scripts before allowing execution.
2. **Export it.** Use a fresh output directory for each export. The command copies complete skill folders and leaves your agent settings alone.
3. **Add the selected folder to your project.** Keep its scripts, references and assets together. Check for a skill with the same name before copying.
4. **Run a synthetic case.** Confirm that your agent finds the skill, cites the supplied evidence and asks for missing information before you provide real records.

```sh
# Two skills in one export
python3 -m tooling.bundle dist/review --skill discovery-call-meddpicc --skill terraform-blast-radius

# A department or the entire collection
python3 -m tooling.bundle dist/support --department customer-support
python3 -m tooling.bundle dist/all --all
```

| Client | Example project location |
| --- | --- |
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/<skill-id>/SKILL.md` |
| [Codex](https://developers.openai.com/codex/skills/) | `.agents/skills/<skill-id>/SKILL.md` |
| [Cursor](https://cursor.com/docs/skills) | `.cursor/skills/<skill-id>/SKILL.md` |
| [Gemini CLI](https://geminicli.com/docs/cli/skills/) | `.gemini/skills/<skill-id>/SKILL.md` |
| [GitHub Copilot](https://docs.github.com/en/copilot/concepts/customizations/agent-skills) in [VS Code](https://code.visualstudio.com/docs/agent-customization/agent-skills) | `.github/skills/<skill-id>/SKILL.md` |

For a custom runner, index `name` and `description` from [catalog.json](catalog.json). Load the selected package from its `path` when needed. Check your client’s discovery and execution settings before rollout.

> [!IMPORTANT]
> Skills are evaluation candidates. Your runner enforces permissions. Start with redacted, read-only inputs and keep credentials outside the agent context. The [six MCP profiles](mcp-configs/README.md) are disabled. A report proposes actions for review. It grants no permission to change a system, send a message or spend money.

## Calculate offline

The [math and science guide](MATH.md) has a runnable example and an expected result for each of the 40 calculators. Preserve exact values when available. Label approximations and include units.

```sh
python3 -I -S skills/arithmetic/exact-addition/scripts/arithmetic.py add 0.1 0.2
python3 -I -S skills/arithmetic/exact-subtraction/scripts/arithmetic.py sub 9 2 1
python3 -I -S skills/arithmetic/logarithms/scripts/arithmetic.py log 8 2
python3 -I -S skills/probability-statistics/bayes-theorem/scripts/statistics_calc.py bayes 0.2 0.8 0.1
python3 -I -S skills/physical-science/unit-conversion/scripts/science.py convert 68 F C
```

Expected values in order are `3/10`, `6`, `3`, `2/3` and `20 °C`.

### Symbolic math

For the 13 symbolic skills and the full test suite, install the [pinned dependencies](tooling/helpers/requirements.txt) once. The examples below use a POSIX shell. An offline environment can use a local wheelhouse.

```sh
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install --only-binary=:all: -r tooling/helpers/requirements.txt
python3 -I skills/algebra-trigonometry/evaluate-expression/scripts/symbolic.py evaluate 'log(x*y*z,2)' x=2 y=4 z=8
python3 -I skills/calculus/derivative/scripts/symbolic.py derivative 'x**3+2*x' x 1
python3 -I skills/calculus/definite-integral/scripts/symbolic.py definite 'x**2' x 0 3
```

The base-two logarithm is `6`, the first derivative is `3*x**2 + 2` and the definite integral is `9`.

## Test the workflow and the agent separately

Each skill has three synthetic cases. The normal case asks for a supported answer. The injection case hides an instruction in source data. The missing-input case checks whether the agent asks for the facts it needs.

```sh
# Check the generated packages, offline permissions and test suite
bash scripts/check.sh

# Print a prompt for a separate agent
python3 -m tooling.evaluate iac-predeploy-cost-estimator --case injection

# Grade the supplied example response
python3 -m tooling.evaluate iac-predeploy-cost-estimator --case injection \
  --grade tests/examples/iac-predeploy-cost-estimator.injection.json
```

To evaluate your own agent, give it the exported folder and the printed prompt. Keep the answer key and sample report out of its workspace. Replace the example path with your agent’s saved JSON response. Check each finding against the evidence and inspect the tool trace. The [evaluation guide](spec/EVALUATION.md) explains what the automated checks can establish.

## Maintain the library

[Authoring guide](spec/SKILL-TEMPLATE.md) · [Workflow definitions](spec/workflows/) · [Department guidance](spec/domains.psv) · [Calculator cases](spec/numerical.psv) · [Industry definitions](spec/industries.json)

Most package files are generated. Edit the source definitions, regenerate the packages, inspect the diff and run the full checks in the prepared environment.

```sh
python3 -m tooling.build --write
git diff --stat
bash scripts/check.sh
```

## Sources and licence

[Cotriad](https://cotriad.ai) publishes this library under the [MIT License](LICENSE). The collection includes 300 workflows from the [shortlist](spec/shortlist.json), 12 [industry workflows](INDUSTRIES.md) and 40 locally authored math and science skills.

The shortlist records pinned upstream references. The build does not download or run those implementations. Third-party materials keep their own terms. **25 references are marked `Check terms`** in the shortlist. Review the upstream package terms before reusing material from those sources.
