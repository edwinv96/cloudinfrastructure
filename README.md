# Cloud Infrastructure Auditor & Cost Optimizer (CLI)

A command-line tool for DevOps and FinOps teams to audit AWS infrastructure for orphaned, underutilized, or misconfigured resources and produce actionable cost-savings reports.

## Features

- AWS authentication via local CLI profiles or IAM role assumption
- Scanners for:
  - Unattached EBS volumes
  - Unassociated Elastic IPs
  - Underutilized EC2 instances (CloudWatch CPU < 5% over 14 days)
- Rich, color-coded terminal output
- CSV and JSON export
- Safe cleanup workflow:
  - **Dry-run by default**
  - Execute mode with per-resource or batch confirmation
- Moto-based unit tests (no real AWS spend in CI)
- PyInstaller packaging for standalone distribution

## Installation

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
```

## Usage

### Audit (read-only)

```bash
cloud-auditor audit --profile my-aws-profile --all-regions
```

### Export findings

```bash
cloud-auditor export --profile my-aws-profile --format json --output findings.json
cloud-auditor export --profile my-aws-profile --format csv --output findings.csv
```

### Cleanup (dry-run default)

```bash
cloud-auditor cleanup --profile my-aws-profile --finding-type ebs
```

### Cleanup (execute with confirmation)

```bash
cloud-auditor cleanup --profile my-aws-profile --execute --ids vol-abc123
cloud-auditor cleanup --profile my-aws-profile --execute --batch-confirm --finding-type eip
```

### Assume IAM role

```bash
cloud-auditor audit --role-arn arn:aws:iam::123456789012:role/AuditorRole
```

### Tune idle EC2 thresholds

```bash
cloud-auditor audit --cpu-threshold 10 --lookback-days 7
```

### GCP scanning

```bash
pip install cloud-infra-auditor[gcp]
cloud-auditor audit --cloud gcp --gcp-project my-gcp-project
cloud-auditor audit --cloud both --profile my-aws-profile --gcp-project my-gcp-project
```

### YAML configuration

```bash
cloud-auditor init-config
cloud-auditor audit --config cloud-auditor.yaml
```

## Commands

| Command | Description |
|---------|-------------|
| `audit` | Scan and display findings |
| `export` | Scan and export to CSV/JSON |
| `cleanup` | Dry-run or execute remediation |
| `init-config` | Create a starter YAML config file |
| `version` | Show version |

## Testing

```bash
pytest
```

Tests use [moto](https://github.com/getmoto/moto) to mock AWS APIs — no real cloud credentials or spend required.

## Build Standalone Executable

```bash
pip install pyinstaller
pyinstaller cloud-auditor.spec
```

The executable is written to `dist/cloud-auditor.exe` on Windows.

## Localhost demo (Streamlit)

For presentations without AWS credentials:

```bash
pip install -e ".[demo]"
streamlit run dashboard/app.py
```

Or on Windows:

```bash
scripts\run-demo.bat
```

Open **http://localhost:8501** in your browser. The demo loads sample findings by default; you can also upload a real `findings.json` from `cloud-auditor export`.

## Security Notes

- Credentials are never persisted by this tool
- Cleanup defaults to dry-run mode
- Execute mode requires explicit confirmation per resource (or one batch confirmation)
- Use read-only IAM permissions for audit-only workflows

## Project Structure

```
src/cloud_auditor/
├── cli.py              # Typer CLI entrypoint
├── auth/               # AWS session handling
├── scanners/           # EBS, EIP, EC2 idle scanners
├── reporting/          # Rich tables + export
├── cleanup/            # Dry-run and execute actions
└── utils/              # Regions, retry, pricing helpers
```

## License

MIT
