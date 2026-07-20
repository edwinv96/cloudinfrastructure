from cloud_auditor.config import AuditConfig
from cloud_auditor.models.finding import Finding
from cloud_auditor.utils.pricing import estimate_eip_monthly


class GCPIPScanner:
    name = "gcp_ip"

    def __init__(self, clients: dict, config: AuditConfig, project_id: str):
        self.clients = clients
        self.config = config
        self.project_id = project_id

    def scan(self, regions: list[str]) -> list[Finding]:
        findings: list[Finding] = []
        addresses_client = self.clients["addresses"]

        for region in regions:
            request = addresses_client.list(project=self.project_id, region=region)
            for address in request:
                if address.users or address.status != "RESERVED":
                    continue
                findings.append(
                    Finding(
                        resource_id=address.name,
                        resource_type="gcp_ip",
                        region=region,
                        account_id=self.project_id,
                        status="unassociated",
                        estimated_monthly_savings=estimate_eip_monthly(self.config.eip_monthly_cost),
                        details={
                            "address": address.address,
                            "address_type": address.address_type,
                        },
                        cleanup_action="release_address",
                        risk_level="low",
                    )
                )
        return findings
