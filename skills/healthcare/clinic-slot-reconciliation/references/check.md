# clinic-slot-reconciliation calculation

Use one resource and constant staffed capacity per run. Deduplicate by booking ID and clip each active booking to this window. Express start and exclusive end as minute offsets from one origin. Distinct bookings with identical times count separately. Each output interval gives start, end and excess bookings.

Use UTF-8 JSON up to 256 KiB, at most 4,096 entries per collection and nonnegative integer counts or minutes up to one billion. Codes are case-sensitive, 1 to 64 ASCII letters or digits with optional dots, underscores and hyphens after the first character.

## Worked example

Run this example from the package root. It reads a synthetic file and prints JSON.

```sh
python3 -I -S scripts/service_check.py clinic < assets/check.json
```

Expected output, independent of key order or whitespace

```json
{
  "over_capacity": [
    [
      15,
      20,
      1
    ]
  ]
}
```

For a real review, pass only those fields from the approved snapshot, using the same keys and data types. Keep a redacted mapping from each input position to a source locator. Never pass a raw export or personal identifiers. Do not use the example values for missing data.

The helper checks the normalized inputs only. Verify source completeness, alignment, exclusions and governing rules before trusting its result. If the data exceed these limits, request a suitable scoped extract. Never silently discard rows. Refer unresolved exceptions to the clinic scheduling lead.
