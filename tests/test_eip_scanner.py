import boto3
from moto import mock_aws

from cloud_auditor.config import AuditConfig
from cloud_auditor.scanners.eip import EIPScanner


@mock_aws
def test_eip_scanner_finds_unassociated_address(audit_config: AuditConfig):
    session = boto3.Session(region_name="us-east-1")
    ec2 = session.client("ec2", region_name="us-east-1")
    address = ec2.allocate_address(Domain="vpc")

    scanner = EIPScanner(session, audit_config, "123456789012")
    findings = scanner.scan(["us-east-1"])

    assert len(findings) == 1
    assert findings[0].resource_id == address["AllocationId"]
    assert findings[0].status == "unassociated"
    assert findings[0].estimated_monthly_savings == 3.65
