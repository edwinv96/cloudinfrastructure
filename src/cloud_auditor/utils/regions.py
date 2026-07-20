import boto3

from cloud_auditor.auth.aws import build_boto_config, create_client
from cloud_auditor.utils.retry import with_retry

DEFAULT_REGIONS = ["us-east-1", "us-west-2", "eu-west-1"]


def get_target_regions(session: boto3.Session, regions: list[str] | None, all_regions: bool) -> list[str]:
    if regions:
        return regions
    if not all_regions:
        return DEFAULT_REGIONS.copy()

    ec2 = session.client("ec2", region_name="us-east-1", config=build_boto_config())

    def _fetch() -> list[str]:
        response = ec2.describe_regions(AllRegions=False)
        return sorted(item["RegionName"] for item in response["Regions"])

    return with_retry(_fetch)
