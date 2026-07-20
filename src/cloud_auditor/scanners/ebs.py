from cloud_auditor.auth.aws import create_client
from cloud_auditor.config import AuditConfig
from cloud_auditor.models.finding import Finding
from cloud_auditor.scanners.base import BaseScanner
from cloud_auditor.utils.pricing import estimate_ebs_monthly
from cloud_auditor.utils.retry import with_retry


class EBSScanner(BaseScanner):
    name = "ebs"

    def scan(self, regions: list[str]) -> list[Finding]:
        findings: list[Finding] = []
        for region in regions:
            ec2 = create_client(self.session, "ec2", region)

            def _fetch_volumes():
                paginator = ec2.get_paginator("describe_volumes")
                volumes = []
                for page in paginator.paginate(Filters=[{"Name": "status", "Values": ["available"]}]):
                    volumes.extend(page.get("Volumes", []))
                return volumes

            volumes = with_retry(_fetch_volumes)
            for volume in volumes:
                size_gb = volume.get("Size", 0)
                findings.append(
                    Finding(
                        resource_id=volume["VolumeId"],
                        resource_type="ebs",
                        region=region,
                        account_id=self.account_id,
                        status="unattached",
                        estimated_monthly_savings=estimate_ebs_monthly(
                            size_gb, self.config.ebs_price_per_gb
                        ),
                        details={
                            "size_gb": size_gb,
                            "volume_type": volume.get("VolumeType", "gp2"),
                            "create_time": str(volume.get("CreateTime", "")),
                        },
                        cleanup_action="delete_volume",
                        risk_level="low",
                    )
                )
        return findings
