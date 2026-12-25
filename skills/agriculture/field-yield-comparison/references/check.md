# field-yield-comparison calculation

For each comparable portion use net metric tonnes and actual harvested hectares. Divide kilograms by 1000 and square metres by 10000. Supply both as unsigned decimal strings with at most 18 digits and a positive area. The result is an exact fraction.

Use UTF-8 JSON up to 64 KiB. Integer operands are nonnegative with at most nine digits. A delivery schedule supports up to 1,000 ordered stops.

## Worked example

Run this example from the package root. It reads a synthetic file and prints JSON.

```sh
python3 -I -S scripts/operations_check.py yield < assets/check.json
```

Expected output, independent of key order or whitespace

```json
{
  "tonnes_per_hectare": "12/5"
}
```

For a real review, pass only those fields from the approved snapshot, using the same keys and data types. Keep a redacted mapping from each input position to a source locator. Never pass a raw export or personal identifiers. Do not use the example values for missing data.

The helper checks the normalized inputs only. Verify source completeness, alignment, exclusions and governing rules before trusting its result. If the data exceed these limits, request a suitable scoped extract. Never silently discard rows. Refer unresolved exceptions to the farm operations analyst.
