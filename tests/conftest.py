import pytest

from cloud_auditor.config import AuditConfig
from cloud_auditor.models.finding import Finding


@pytest.fixture
def audit_config() -> AuditConfig:
    return AuditConfig(
        cpu_threshold=5.0,
        lookback_days=14,
        ebs_price_per_gb=0.08,
        eip_monthly_cost=3.65,
    )


@pytest.fixture
def sample_finding() -> Finding:
    return Finding(
        resource_id="vol-123",
        resource_type="ebs",
        region="us-east-1",
        account_id="123456789012",
        status="unattached",
        estimated_monthly_savings=8.0,
        details={"size_gb": 100},
        cleanup_action="delete_volume",
        risk_level="low",
    )
