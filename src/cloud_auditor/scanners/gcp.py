from cloud_auditor.auth.gcp import create_compute_clients, get_gcp_project
from cloud_auditor.config import AuditConfig
from cloud_auditor.models.finding import Finding
from cloud_auditor.scanners.gcp_disk import GCPDiskScanner
from cloud_auditor.scanners.gcp_ip import GCPIPScanner

GCP_SCANNERS: dict[str, type] = {
    "gcp_disk": GCPDiskScanner,
    "gcp_ip": GCPIPScanner,
}

DEFAULT_GCP_REGIONS = ["us-central1", "us-east1", "europe-west1"]


def get_gcp_regions(clients: dict, config: AuditConfig) -> list[str]:
    if config.regions:
        return config.regions
    if not config.all_regions:
        return DEFAULT_GCP_REGIONS.copy()

    regions_client = clients["regions"]
    request = regions_client.list(project=clients["project"])
    return sorted(item.name for item in request if item.status == "UP")


def run_gcp_scanners(
    config: AuditConfig,
    project_id: str | None = None,
    scanner_names: list[str] | None = None,
) -> tuple[list[Finding], dict]:
    resolved_project = get_gcp_project(project_id)
    clients = create_compute_clients(resolved_project)
    regions = get_gcp_regions(clients, config)

    selected = scanner_names or list(GCP_SCANNERS.keys())
    findings: list[Finding] = []
    for name in selected:
        scanner_cls = GCP_SCANNERS.get(name)
        if not scanner_cls:
            continue
        scanner = scanner_cls(clients, config, resolved_project)
        findings.extend(scanner.scan(regions))

    metadata = {
        "project_id": resolved_project,
        "regions": regions,
        "scanners": selected,
        "provider": "gcp",
    }
    return findings, metadata
