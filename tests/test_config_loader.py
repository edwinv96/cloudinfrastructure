from pathlib import Path

import pytest

from cloud_auditor.config import AuditConfig
from cloud_auditor.config_loader import load_config_file, merge_config


def test_merge_config_from_yaml(tmp_path: Path):
    config_path = tmp_path / "cloud-auditor.yaml"
    config_path.write_text(
        """
cpu_threshold: 8.0
lookback_days: 7
regions:
  - us-west-2
gcp_project: demo-project
""".strip(),
        encoding="utf-8",
    )

    base = AuditConfig()
    merged = merge_config(base, load_config_file(config_path))

    assert merged.cpu_threshold == 8.0
    assert merged.lookback_days == 7
    assert merged.regions == ["us-west-2"]
    assert merged.gcp_project == "demo-project"
