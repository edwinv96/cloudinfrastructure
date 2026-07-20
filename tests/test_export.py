import json
from pathlib import Path

from cloud_auditor.models.finding import Finding
from cloud_auditor.reporting.export import export_csv, export_json


def test_export_json(tmp_path: Path, sample_finding: Finding):
    output = tmp_path / "findings.json"
    export_json([sample_finding], output, metadata={"account_id": "123456789012"})

    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload["total_findings"] == 1
    assert payload["metadata"]["account_id"] == "123456789012"
    assert payload["findings"][0]["resource_id"] == "vol-123"


def test_export_csv(tmp_path: Path, sample_finding: Finding):
    output = tmp_path / "findings.csv"
    export_csv([sample_finding], output)

    content = output.read_text(encoding="utf-8")
    assert "resource_id" in content
    assert "vol-123" in content
