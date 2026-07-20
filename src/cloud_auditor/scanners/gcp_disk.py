from cloud_auditor.config import AuditConfig
from cloud_auditor.models.finding import Finding
from cloud_auditor.utils.pricing import estimate_ebs_monthly


class GCPDiskScanner:
    name = "gcp_disk"

    def __init__(self, clients: dict, config: AuditConfig, project_id: str):
        self.clients = clients
        self.config = config
        self.project_id = project_id

    def scan(self, regions: list[str]) -> list[Finding]:
        findings: list[Finding] = []
        disks_client = self.clients["disks"]

        for region in regions:
            request = disks_client.list(project=self.project_id, region=region)
            for disk in request:
                if disk.users:
                    continue
                size_gb = int(disk.size_gb or 0)
                findings.append(
                    Finding(
                        resource_id=disk.name,
                        resource_type="gcp_disk",
                        region=region,
                        account_id=self.project_id,
                        status="unattached",
                        estimated_monthly_savings=estimate_ebs_monthly(
                            size_gb, self.config.ebs_price_per_gb
                        ),
                        details={
                            "size_gb": size_gb,
                            "disk_type": disk.type_.split("/")[-1] if disk.type_ else "unknown",
                            "zone": disk.zone.split("/")[-1] if disk.zone else region,
                        },
                        cleanup_action="delete_disk",
                        risk_level="low",
                    )
                )
        return findings
