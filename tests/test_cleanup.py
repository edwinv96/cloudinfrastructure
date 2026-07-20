from unittest.mock import MagicMock, patch

import boto3
from moto import mock_aws

from cloud_auditor.cleanup.actions import describe_cleanup_action, execute_cleanup
from cloud_auditor.models.finding import Finding


def test_describe_cleanup_action(sample_finding: Finding):
    message = describe_cleanup_action(sample_finding)
    assert "Delete EBS volume vol-123" in message


@mock_aws
def test_execute_cleanup_dry_run(sample_finding: Finding):
    session = boto3.Session(region_name="us-east-1")
    console = MagicMock()
    actions = execute_cleanup(session, [sample_finding], dry_run=True, console=console)
    assert len(actions) == 1
    assert "Delete EBS volume vol-123" in actions[0]


@mock_aws
def test_execute_cleanup_execute_confirmed(sample_finding: Finding):
    session = boto3.Session(region_name="us-east-1")
    ec2 = session.client("ec2", region_name="us-east-1")
    volume = ec2.create_volume(Size=10, AvailabilityZone="us-east-1a")
    sample_finding.resource_id = volume["VolumeId"]

    console = MagicMock()
    console.input.return_value = "y"

    actions = execute_cleanup(session, [sample_finding], dry_run=False, console=console)
    assert len(actions) == 1

    remaining = ec2.describe_volumes()["Volumes"]
    assert all(item["VolumeId"] != volume["VolumeId"] for item in remaining)


@mock_aws
def test_execute_cleanup_cancelled(sample_finding: Finding):
    session = boto3.Session(region_name="us-east-1")
    console = MagicMock()
    console.input.return_value = "n"

    actions = execute_cleanup(session, [sample_finding], dry_run=False, console=console)
    assert actions == []
