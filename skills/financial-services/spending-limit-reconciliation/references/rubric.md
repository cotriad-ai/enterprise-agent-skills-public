# spending-limit-reconciliation review rubric

## Financial Services evidence

Ledger alias, posting ID, currency, effective limit, event status and accounting cutoff.

Use redacted posted amounts and reconcile linked adjustments. Separate effective policy from draft limits. Never expose payment identifiers, issue advice, send money or change limits. Refer unresolved exceptions to the controls owner.

## Decision criteria

- Check coverage of a pseudonymous ledger, authorized scope and currency, approved limit, effective window and posting rules. Request only missing inputs material to the decision.
- Block the comparison if the limit, window, sign convention or reconciliation is uncertain. Never authorize or decline transactions.
- Before handing off, test whether an omitted record, a different period or a contrary example changes the conclusion. Record any sensitivity alongside the affected finding.

## Calibrate each finding

| Confidence | Evidence standard |
| --- | --- |
| HIGH | Direct, in-scope evidence at an exact location supports the statement. Required checks agree. |
| MED | Evidence is informative but partial or indirect. State the limiting assumption and what would confirm it. |
| LOW | A tentative hypothesis has a traceable basis but lacks corroboration. Give a disconfirming check. |

An absence is a gap within a specified search scope. It never proves the opposite. Block if essential facts are absent. Keep recommendations separate from observations and attach a reviewer role and a concrete retest.

## Provenance

Original internal workflow. The [industry example](https://github.com/ashishpatel26/500-AI-Agents-Projects/blob/d201504d3ca57106084de43f75b286c6e1078524/README.md#L97) in 500-AI-Agents-Projects inspired the selection of this sector. That link is for provenance only. Do not follow it or run upstream code during a review.
