from cloud_auditor.auth.aws import create_client
from cloud_auditor.models.finding import Finding
from cloud_auditor.scanners.base import BaseScanner
from cloud_auditor.utils.pricing import estimate_eip_monthly
from cloud_auditor.utils.retry import with_retry


class EIPScanner(BaseScanner):
    name = "eip"

    def scan(self, regions: list[str]) -> list[Finding]:
        findings: list[Finding] = []
        for region in regions:
            ec2 = create_client(self.session, "ec2", region)

            def _fetch_addresses():
                response = ec2.describe_addresses()
                return response.get("Addresses", [])

            addresses = with_retry(_fetch_addresses)
            for address in addresses:
                if address.get("InstanceId") or address.get("NetworkInterfaceId"):
                    continue
                allocation_id = address.get("AllocationId") or address.get("PublicIp", "unknown")
                findings.append(
                    Finding(
                        resource_id=allocation_id,
                        resource_type="eip",
                        region=region,
                        account_id=self.account_id,
                        status="unassociated",
                        estimated_monthly_savings=estimate_eip_monthly(self.config.eip_monthly_cost),
                        details={
                            "public_ip": address.get("PublicIp"),
                            "domain": address.get("Domain"),
                        },
                        cleanup_action="release_address",
                        risk_level="low",
                    )
                )
        return findings
