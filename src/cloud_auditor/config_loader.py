from pathlib import Path
from typing import Any

import yaml

from cloud_auditor.config import AuditConfig


def load_config_file(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict):
        raise ValueError("Config file must contain a YAML mapping at the top level.")
    return data


def merge_config(base: AuditConfig, file_data: dict[str, Any]) -> AuditConfig:
    regions = file_data.get("regions")
    if isinstance(regions, str):
        regions = [item.strip() for item in regions.split(",") if item.strip()]

    return AuditConfig(
        profile=file_data.get("profile", base.profile),
        role_arn=file_data.get("role_arn", base.role_arn),
        role_session_name=file_data.get("role_session_name", base.role_session_name),
        regions=regions if regions is not None else base.regions,
        all_regions=file_data.get("all_regions", base.all_regions),
        cpu_threshold=float(file_data.get("cpu_threshold", base.cpu_threshold)),
        lookback_days=int(file_data.get("lookback_days", base.lookback_days)),
        ebs_price_per_gb=float(file_data.get("ebs_price_per_gb", base.ebs_price_per_gb)),
        eip_monthly_cost=float(file_data.get("eip_monthly_cost", base.eip_monthly_cost)),
        gcp_project=file_data.get("gcp_project", base.gcp_project),
    )


def default_config_template() -> str:
    return """# Cloud Infrastructure Auditor configuration
profile: my-aws-profile
# role_arn: arn:aws:iam::123456789012:role/AuditorRole
# gcp_project: my-gcp-project

cpu_threshold: 5.0
lookback_days: 14
ebs_price_per_gb: 0.08
eip_monthly_cost: 3.65

# regions:
#   - us-east-1
#   - eu-west-1
all_regions: false
"""
