from dataclasses import dataclass


@dataclass
class AuditConfig:
    profile: str | None = None
    role_arn: str | None = None
    role_session_name: str = "cloud-auditor"
    regions: list[str] | None = None
    all_regions: bool = False
    cpu_threshold: float = 5.0
    lookback_days: int = 14
    ebs_price_per_gb: float = 0.08
    eip_monthly_cost: float = 3.65
    gcp_project: str | None = None
