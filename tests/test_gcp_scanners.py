from unittest.mock import MagicMock

from cloud_auditor.config import AuditConfig
from cloud_auditor.scanners.gcp_disk import GCPDiskScanner
from cloud_auditor.scanners.gcp_ip import GCPIPScanner


def _disk(name: str, size_gb: int, users=None):
    disk = MagicMock()
    disk.name = name
    disk.size_gb = size_gb
    disk.users = users or []
    disk.type_ = "projects/demo/zones/us-central1-a/diskTypes/pd-standard"
    disk.zone = "projects/demo/zones/us-central1-a"
    return disk


def _address(name: str, ip: str, users=None, status: str = "RESERVED"):
    address = MagicMock()
    address.name = name
    address.address = ip
    address.users = users or []
    address.status = status
    address.address_type = "EXTERNAL"
    return address


def test_gcp_disk_scanner_finds_unattached_disk(audit_config: AuditConfig):
    disks_client = MagicMock()
    disks_client.list.return_value = [_disk("orphan-disk", 100)]

    clients = {"disks": disks_client}
    scanner = GCPDiskScanner(clients, audit_config, "demo-project")
    findings = scanner.scan(["us-central1"])

    assert len(findings) == 1
    assert findings[0].resource_id == "orphan-disk"
    assert findings[0].resource_type == "gcp_disk"
    assert findings[0].estimated_monthly_savings == 8.0


def test_gcp_ip_scanner_finds_unassociated_address(audit_config: AuditConfig):
    addresses_client = MagicMock()
    addresses_client.list.return_value = [_address("idle-ip", "203.0.113.10")]

    clients = {"addresses": addresses_client}
    scanner = GCPIPScanner(clients, audit_config, "demo-project")
    findings = scanner.scan(["us-central1"])

    assert len(findings) == 1
    assert findings[0].resource_id == "idle-ip"
    assert findings[0].resource_type == "gcp_ip"
