# Security policy

## Reporting a vulnerability

Use [GitHub private vulnerability reporting](https://github.com/QidarSarhan/schemaproof/security/advisories/new). Include your client, operating system, Python version and a minimal synthetic example.

We aim to acknowledge a report within 7 days and to publish a fix and a note in `CHANGELOG.md` for confirmed issues.
Only the latest release is supported.

## What this skill does and does not do

- The scripts under `skills/schemaproof/scripts/` use only the Python standard library.
- `tests/test_quality.py` statically checks for known imports and calls associated with network access, process execution and dynamic code.
- The CLI reads local inputs and writes reports to standard output.
- A skill is instructions plus scripts that your agent follows. Read `SKILL.md` before installing any skill, ours included.

## Verifying a download

The release workflow builds and uploads the bundles and their `SHA256SUMS` file. Use the checksum file to verify the downloaded bundles.

```bash
sha256sum -c SHA256SUMS            # Linux
shasum -a 256 -c SHA256SUMS        # macOS
```

On Windows PowerShell: `Get-FileHash .\schemaproof-skill.zip -Algorithm SHA256` and compare with the matching line.

## Out of scope

Weaknesses in the AI tool that runs the skill, in the third-party service the skill discusses, or in code that you
generated with the help of the skill. Review generated code yourself before production use.
