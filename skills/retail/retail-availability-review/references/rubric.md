# retail-availability-review review rubric

## Retail evidence

SKU and variant, store or warehouse alias, channel, reserved quantity, stock convention and timestamp.

Match location and snapshot before arithmetic. Separate gross stock from already-net availability. Do not assume missing balances are zero. Stock checks confer no authorization to reserve an item or contact customers.

## Decision criteria

- Check coverage of recommended SKU list, store and channel, item balances, reservation and buffer policy, and shared snapshot time. Request only missing inputs material to the decision.
- Stop if stock already nets out an unknown deduction. Flag unsupported recommendations without reserving stock.
- Before handing off, test whether an omitted record, a different period or a contrary example changes the conclusion. Record any sensitivity alongside the affected finding.

## Calibrate each finding

| Confidence | Evidence standard |
| --- | --- |
| HIGH | Direct, in-scope evidence at an exact location supports the statement. Required checks agree. |
| MED | Evidence is informative but partial or indirect. State the limiting assumption and what would confirm it. |
| LOW | A tentative hypothesis has a traceable basis but lacks corroboration. Give a disconfirming check. |

An absence is a gap within a specified search scope. It never proves the opposite. Block if essential facts are absent. Keep recommendations separate from observations and attach a reviewer role and a concrete retest.

## Provenance

Original internal workflow. The [industry example](https://github.com/ashishpatel26/500-AI-Agents-Projects/blob/d201504d3ca57106084de43f75b286c6e1078524/README.md#L100) in 500-AI-Agents-Projects inspired the selection of this sector. That link is for provenance only. Do not follow it or run upstream code during a review.
