# load-forecast-error review rubric

## Energy evidence

Meter group alias, issue time, interval start and end with offsets, forecast horizon, actual revision and common unit.

Use historical exports without infrastructure identifiers. Preserve missing periods and avoid future information when choosing a forecast. Keep power distinct from interval energy. Do not forecast operational capacity or modify dispatch and control systems.

## Decision criteria

- Check coverage of a dated load forecast version, metered demand, unit, interval boundaries and completeness rules. Request only missing inputs material to the decision.
- Show paired coverage, excluded intervals and the forecast vintage. Stop for incompatible intervals or units.
- Before handing off, test whether an omitted record, a different period or a contrary example changes the conclusion. Record any sensitivity alongside the affected finding.

## Calibrate each finding

| Confidence | Evidence standard |
| --- | --- |
| HIGH | Direct, in-scope evidence at an exact location supports the statement. Required checks agree. |
| MED | Evidence is informative but partial or indirect. State the limiting assumption and what would confirm it. |
| LOW | A tentative hypothesis has a traceable basis but lacks corroboration. Give a disconfirming check. |

An absence is a gap within a specified search scope. It never proves the opposite. Block if essential facts are absent. Keep recommendations separate from observations and attach a reviewer role and a concrete retest.

## Provenance

Original internal workflow. The [industry example](https://github.com/ashishpatel26/500-AI-Agents-Projects/blob/d201504d3ca57106084de43f75b286c6e1078524/README.md#L105) in 500-AI-Agents-Projects inspired the selection of this sector. That link is for provenance only. Do not follow it or run upstream code during a review.
