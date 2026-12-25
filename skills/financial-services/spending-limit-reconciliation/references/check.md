# spending-limit-reconciliation calculation

Use one currency and period. Enter the nonnegative limit and deduplicated posted amounts as decimal strings. Charges are positive and linked reversals negative. A positive difference is over the supplied cap. Do not pass credentials or account identifiers.

Use UTF-8 JSON up to 64 KiB and at most 1,000 entries. Stock counts are nonnegative integers. All other measurements are plain decimal strings. Use up to 18 digits per value. Exact ratios appear as integer or fraction strings. Round only for display.

## Worked example

Run this example from the package root. It reads a synthetic file and prints JSON.

```sh
python3 -I -S scripts/commercial_check.py spend < assets/check.json
```

Expected output, independent of key order or whitespace

```json
{
  "net": "441/4",
  "difference": "41/4"
}
```

For a real review, pass only those fields from the approved snapshot, using the same keys and data types. Keep a redacted mapping from each input position to a source locator. Never pass a raw export or personal identifiers. Do not use the example values for missing data.

The helper checks the normalized inputs only. Verify source completeness, alignment, exclusions and governing rules before trusting its result. If the data exceed these limits, request a suitable scoped extract. Never silently discard rows. Refer unresolved exceptions to the payments controls analyst.
