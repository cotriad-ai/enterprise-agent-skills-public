# shipment-milestone-audit review rubric

## Supply Chain evidence

Shipment and leg aliases, promise revision, milestone event ID, timestamp with offset and snapshot completeness.

A scan and a custody confirmation may represent different events. Verify event semantics before computing lateness. Preserve the effective promise and both time offsets. Never change bookings, reroute freight or claim compensation.

## Decision criteria

- Check coverage of shipment and leg IDs, versioned handoff commitments, event IDs and types, timestamps with offsets and the agreed handoff rule. Request only missing inputs material to the decision.
- Qualify the event and promise version before reporting delay. An absent scan does not prove a missed handoff.
- Before handing off, test whether an omitted record, a different period or a contrary example changes the conclusion. Record any sensitivity alongside the affected finding.

## Calibrate each finding

| Confidence | Evidence standard |
| --- | --- |
| HIGH | Direct, in-scope evidence at an exact location supports the statement. Required checks agree. |
| MED | Evidence is informative but partial or indirect. State the limiting assumption and what would confirm it. |
| LOW | A tentative hypothesis has a traceable basis but lacks corroboration. Give a disconfirming check. |

An absence is a gap within a specified search scope. It never proves the opposite. Block if essential facts are absent. Keep recommendations separate from observations and attach a reviewer role and a concrete retest.

## Provenance

Original internal workflow. The [industry example](https://github.com/ashishpatel26/500-AI-Agents-Projects/blob/d201504d3ca57106084de43f75b286c6e1078524/README.md#L113) in 500-AI-Agents-Projects inspired the selection of this sector. That link is for provenance only. Do not follow it or run upstream code during a review.
