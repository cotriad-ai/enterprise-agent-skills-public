# logarithms review rubric

## Arithmetic evidence

Original ordered operands, units, calculator operation, exact fraction and decimal precision.

Accept decimal literals, scientific notation and integer fractions. Use --precision for 1 to 100 significant digits (28 by default, ties to even). The approximate flag applies to the displayed decimal. Keep the exact fraction when present and never feed rounded intermediate values into the next step.

## Decision criteria

- Check coverage of a positive argument, explicit base or natural-log request, and precision if specified. Request only missing inputs material to the decision.
- Confirm the base and check that raising it to the result recovers the input within stated precision.
- Check the sign, units, domain and precision of the result. Try an inverse or boundary case. State any conditions needed for the answer to hold.

## Calibrate each finding

| Confidence | Evidence standard |
| --- | --- |
| HIGH | Direct, in-scope evidence at an exact location supports the statement. Required checks agree. |
| MED | Evidence is informative but partial or indirect. State the limiting assumption and what would confirm it. |
| LOW | A tentative hypothesis has a traceable basis but lacks corroboration. Give a disconfirming check. |

An absence is a gap within a specified search scope. It never proves the opposite. Block if essential facts are absent. Keep recommendations separate from observations and attach a reviewer role and a concrete retest.

## Provenance

This calculator and workflow were authored in this repository. Use the bundled helper and check the calculation against the stated model.
