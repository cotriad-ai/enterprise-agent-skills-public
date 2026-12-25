# admissions-document-check calculation

Group receipts with the same inclusive deadline. Use anonymous requirement codes and integer minutes from one shared origin. Select the governing receipt event first. The output gives minutes late for supplied items. Identify missing or waived requirements separately.

Use UTF-8 JSON up to 256 KiB, at most 4,096 entries per collection and nonnegative integer counts or minutes up to one billion. Codes are case-sensitive, 1 to 64 ASCII letters or digits with optional dots, underscores and hyphens after the first character.

## Worked example

Run this example from the package root. It reads a synthetic file and prints JSON.

```sh
python3 -I -S scripts/service_check.py admissions < assets/check.json
```

Expected output, independent of key order or whitespace

```json
{
  "late_by": {
    "D4": 8
  }
}
```

For a real review, pass only those fields from the approved snapshot, using the same keys and data types. Keep a redacted mapping from each input position to a source locator. Never pass a raw export or personal identifiers. Do not use the example values for missing data.

The helper checks the normalized inputs only. Verify source completeness, alignment, exclusions and governing rules before trusting its result. If the data exceed these limits, request a suitable scoped extract. Never silently discard rows. Refer unresolved exceptions to the admissions records lead.
