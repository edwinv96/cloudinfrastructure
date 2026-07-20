import boto3

from cloud_auditor.config import AuditConfig
from cloud_auditor.models.finding import Finding
from cloud_auditor.scanners.base import BaseScanner
from cloud_auditor.scanners.ebs import EBSScanner
from cloud_auditor.scanners.ec2_idle import EC2IdleScanner
from cloud_auditor.scanners.eip import EIPScanner

SCANNERS: dict[str, type[BaseScanner]] = {
    "ebs": EBSScanner,
    "eip": EIPScanner,
    "ec2_idle": EC2IdleScanner,
}


def run_all_scanners(
    session: boto3.Session,
    config: AuditConfig,
    account_id: str,
    regions: list[str],
    scanner_names: list[str] | None = None,
) -> list[Finding]:
    selected = scanner_names or list(SCANNERS.keys())
    findings: list[Finding] = []
    for name in selected:
        scanner_cls = SCANNERS.get(name)
        if not scanner_cls:
            continue
        scanner = scanner_cls(session, config, account_id)
        findings.extend(scanner.scan(regions))
    return findings
