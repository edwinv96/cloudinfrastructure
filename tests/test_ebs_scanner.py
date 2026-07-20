import boto3
from moto import mock_aws

from cloud_auditor.config import AuditConfig
from cloud_auditor.scanners.ebs import EBSScanner


@mock_aws
def test_ebs_scanner_finds_unattached_volume(audit_config: AuditConfig):
    session = boto3.Session(region_name="us-east-1")
    ec2 = session.client("ec2", region_name="us-east-1")
    volume = ec2.create_volume(Size=100, AvailabilityZone="us-east-1a")

    scanner = EBSScanner(session, audit_config, "123456789012")
    findings = scanner.scan(["us-east-1"])

    assert len(findings) == 1
    assert findings[0].resource_id == volume["VolumeId"]
    assert findings[0].status == "unattached"
    assert findings[0].estimated_monthly_savings == 8.0


@mock_aws
def test_ebs_scanner_ignores_attached_volume(audit_config: AuditConfig):
    session = boto3.Session(region_name="us-east-1")
    ec2 = session.client("ec2", region_name="us-east-1")
    volume = ec2.create_volume(Size=50, AvailabilityZone="us-east-1a")
    ec2.attach_volume(
        VolumeId=volume["VolumeId"],
        InstanceId=ec2.run_instances(
            ImageId="ami-12345678",
            MinCount=1,
            MaxCount=1,
        )["Instances"][0]["InstanceId"],
        Device="/dev/sdh",
    )

    scanner = EBSScanner(session, audit_config, "123456789012")
    findings = scanner.scan(["us-east-1"])

    assert findings == []
