from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import boto3
from moto import mock_aws

from cloud_auditor.config import AuditConfig
from cloud_auditor.scanners.ec2_idle import EC2IdleScanner


@mock_aws
def test_ec2_idle_scanner_flags_low_cpu_instance(audit_config: AuditConfig):
    session = boto3.Session(region_name="us-east-1")
    ec2 = session.client("ec2", region_name="us-east-1")
    instance = ec2.run_instances(
        ImageId="ami-12345678",
        InstanceType="t3.micro",
        MinCount=1,
        MaxCount=1,
    )["Instances"][0]

    end_time = datetime.now(timezone.utc)
    start_time = end_time - timedelta(days=14)
    datapoints = [
        {
            "Timestamp": start_time + timedelta(days=index),
            "Average": 2.0,
            "Unit": "Percent",
        }
        for index in range(5)
    ]

    with patch(
        "cloud_auditor.scanners.ec2_idle.with_retry",
        side_effect=[[instance], datapoints],
    ):
        findings = EC2IdleScanner(session, audit_config, "123456789012").scan(["us-east-1"])

    assert len(findings) == 1
    assert findings[0].resource_id == instance["InstanceId"]
    assert findings[0].status == "underutilized"


@mock_aws
def test_ec2_idle_scanner_ignores_busy_instance(audit_config: AuditConfig):
    session = boto3.Session(region_name="us-east-1")
    ec2 = session.client("ec2", region_name="us-east-1")
    instance = ec2.run_instances(
        ImageId="ami-12345678",
        InstanceType="t3.micro",
        MinCount=1,
        MaxCount=1,
    )["Instances"][0]

    end_time = datetime.now(timezone.utc)
    start_time = end_time - timedelta(days=14)
    datapoints = [
        {
            "Timestamp": start_time + timedelta(days=index),
            "Average": 45.0,
            "Unit": "Percent",
        }
        for index in range(5)
    ]

    with patch(
        "cloud_auditor.scanners.ec2_idle.with_retry",
        side_effect=[ [instance], datapoints ],
    ):
        findings = EC2IdleScanner(session, audit_config, "123456789012").scan(["us-east-1"])

    assert findings == []
