import csv
import json
from datetime import datetime, timezone
from pathlib import Path

from cloud_auditor.models.finding import Finding


def export_json(findings: list[Finding], output_path: Path, metadata: dict | None = None) -> None:
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "metadata": metadata or {},
        "total_findings": len(findings),
        "total_estimated_monthly_savings": round(
            sum(item.estimated_monthly_savings for item in findings), 2
        ),
        "findings": [item.to_dict() for item in findings],
    }
    output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def export_csv(findings: list[Finding], output_path: Path) -> None:
    fieldnames = [
        "resource_id",
        "resource_type",
        "region",
        "account_id",
        "status",
        "estimated_monthly_savings",
        "cleanup_action",
        "risk_level",
        "details",
    ]
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for finding in findings:
            row = finding.to_dict()
            row["details"] = json.dumps(row["details"])
            writer.writerow(row)
