# Offline MCP read profiles

[read-profiles.json](read-profiles.json) describes six client-neutral adapter contracts. Each profile is disabled. The file contains no executable server definitions, connection settings or credentials. Installing a skill cannot activate a profile.

The only proposed operation for each adapter is a count over an already approved population. The request chooses one grouping from the same row. These names belong to this repository. Each integration would need to map them to a reviewed provider operation.

| Profile | Allowed operation | Allowed `group_by` values | Scope supplied by the host |
| --- | --- | --- | --- |
| `salesforce` | `count_opportunities` | `stage`, `forecast_category` | One organization and the caller's permitted opportunities |
| `zendesk` | `count_tickets` | `status`, `priority` | One tenant and approved queues |
| `aws` | `count_ec2_instances` | `state`, `instance_type` | One account and region |
| `azure` | `count_virtual_machines` | `power_state`, `vm_size` | One subscription and resource group |
| `gcp` | `count_compute_instances` | `status`, `machine_type` | One project and approved zones |
| `kubernetes` | `count_deployments` | `readiness`, `replica_band` | One cluster and namespace |

## Check examples offline

Run these commands from the repository root with Python 3.10 or newer. The checker uses only the standard library.

```sh
python3 tooling/mcp_policy.py
python3 -m unittest discover -s tests -p 'test_mcp_policy.py'
```

This example checks the exact request shape using synthetic data.

```sh
python3 tooling/mcp_policy.py --check-request <<'JSON'
{"profile":"zendesk","operation":"count_tickets","arguments":{"group_by":"status"}}
JSON
```

Exit code zero means the manifest and any supplied example match the reviewed vocabulary. No request is sent or authorized. A validation failure returns a nonzero status. The checker reads one UTF-8 JSON object up to 1,024 bytes. Keys are case-sensitive. Duplicate keys, additional fields, free-form queries, shell commands, URLs, write operations and unknown values fail validation. Editing the manifest alone cannot expand the independent allowlist in [mcp_policy.py](../tooling/mcp_policy.py).

## Requirements for a live adapter

A live adapter requires a separate implementation and a scoped grant. Keep these templates offline. Before enabling a separate integration, its operator must do all of the following.

1. Authenticate the caller. Bind the tenant, resource scope, time window, maximum records and costs outside model input. Deny missing, ambiguous or unauthorized scope.
2. Enforce the operation and argument contract at the actual tool boundary on every call. Bind each accepted tuple to a fixed read-only operation. Do not interpolate user input into commands, queries or URLs. Disable unreviewed tools and redirects.
3. Use provider-enforced read grants limited to the approved resources and fields. Keep credentials in the host secret store. Never give the model a raw provider session or let a request select an identity.
4. Return only approved grouping labels, integer counts, a capture timestamp and a coverage indicator. Normalize unexpected labels to an approved fallback, suppress sensitive small groups and identify incomplete scans. Do not expose individual records, ticket bodies, secrets or raw errors.
5. Audit the caller, scope reference, operation, time and decision without logging sensitive payloads. Test denied cross-tenant access, writes, expired grants, partial reads and redaction against an isolated environment.

The offline checker exercises none of those runtime controls. A successful lint check gives no evidence of provider permissions, connectivity or production readiness.
