# lot-defect-rate-review calculation

Count distinct failed units and distinct inspected units under the same disposition rule. Use a positive denominator. The output is an exact percentage, so a value of 5 means five percent. Preserve fractions when comparing with an acceptance limit.

Use UTF-8 JSON up to 64 KiB. Integer operands are nonnegative with at most nine digits. A delivery schedule supports up to 1,000 ordered stops.

## Worked example

Run this example from the package root. It reads a synthetic file and prints JSON.

```sh
python3 -I -S scripts/operations_check.py lot < assets/check.json
```

Expected output, independent of key order or whitespace

```json
{
  "percent": "10/3"
}
```

For a real review, pass only those fields from the approved snapshot, using the same keys and data types. Keep a redacted mapping from each input position to a source locator. Never pass a raw export or personal identifiers. Do not use the example values for missing data.

The helper checks the normalized inputs only. Verify source completeness, alignment, exclusions and governing rules before trusting its result. If the data exceed these limits, request a suitable scoped extract. Never silently discard rows. Refer unresolved exceptions to the quality engineering lead.
