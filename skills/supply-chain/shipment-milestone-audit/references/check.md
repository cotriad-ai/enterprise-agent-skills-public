# shipment-milestone-audit calculation

Use a single matching leg, milestone and applicable promise. Supply dates and times as YYYY-MM-DDTHH:MM with Z or an explicit signed offset. Never invent a date or truncate seconds. Negative delay means early. Zero means exactly on time.

Use UTF-8 JSON up to 64 KiB. Integer operands are nonnegative with at most nine digits. A delivery schedule supports up to 1,000 ordered stops.

## Worked example

Run this example from the package root. It reads a synthetic file and prints JSON.

```sh
python3 -I -S scripts/operations_check.py shipment < assets/check.json
```

Expected output, independent of key order or whitespace

```json
{
  "delay_minutes": -5
}
```

For a real review, pass only those fields from the approved snapshot, using the same keys and data types. Keep a redacted mapping from each input position to a source locator. Never pass a raw export or personal identifiers. Do not use the example values for missing data.

The helper checks the normalized inputs only. Verify source completeness, alignment, exclusions and governing rules before trusting its result. If the data exceed these limits, request a suitable scoped extract. Never silently discard rows. Refer unresolved exceptions to the logistics operations analyst.
