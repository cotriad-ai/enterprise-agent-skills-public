# delivery-window-review calculation

Use only for permitted waiting and inclusive service windows. Express first arrival, openings and closings as whole minutes from one origin. Each stop gives open, close, service duration and travel to the next stop in minutes. End with zero travel. A positive overrun indicates minutes past the window at service completion.

Use UTF-8 JSON up to 64 KiB. Integer operands are nonnegative with at most nine digits. A delivery schedule supports up to 1,000 ordered stops.

## Worked example

Run this example from the package root. It reads a synthetic file and prints JSON.

```sh
python3 -I -S scripts/operations_check.py delivery < assets/check.json
```

Expected output, independent of key order or whitespace

```json
{
  "overrun_minutes": [
    0,
    5
  ]
}
```

For a real review, pass only those fields from the approved snapshot, using the same keys and data types. Keep a redacted mapping from each input position to a source locator. Never pass a raw export or personal identifiers. Do not use the example values for missing data.

The helper checks the normalized inputs only. Verify source completeness, alignment, exclusions and governing rules before trusting its result. If the data exceed these limits, request a suitable scoped extract. Never silently discard rows. Refer unresolved exceptions to the transport planning analyst.
