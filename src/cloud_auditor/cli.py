from datetime import datetime, timezone
from enum import Enum
from pathlib import Path

import typer
from rich.console import Console

from cloud_auditor import __version__
from cloud_auditor.auth.aws import create_aws_session, get_account_id
from cloud_auditor.cleanup.actions import execute_cleanup
from cloud_auditor.config import AuditConfig
from cloud_auditor.config_loader import default_config_template, load_config_file, merge_config
from cloud_auditor.models.finding import Finding
from cloud_auditor.reporting.export import export_csv, export_json
from cloud_auditor.reporting.table import render_findings_table, render_summary_by_type
from cloud_auditor.scanners import run_all_scanners
from cloud_auditor.scanners.gcp import run_gcp_scanners
from cloud_auditor.utils.regions import get_target_regions

app = typer.Typer(
    name="cloud-auditor",
    help="Cloud Infrastructure Auditor & Cost Optimizer CLI",
    no_args_is_help=True,
)
console = Console()


class ExportFormat(str, Enum):
    csv = "csv"
    json = "json"


class CloudProvider(str, Enum):
    aws = "aws"
    gcp = "gcp"
    both = "both"


def _parse_list(value: str | None) -> list[str] | None:
    if not value:
        return None
    return [item.strip() for item in value.split(",") if item.strip()]


def _build_config(
    profile: str | None,
    role_arn: str | None,
    regions: str | None,
    all_regions: bool,
    cpu_threshold: float,
    lookback_days: int,
    gcp_project: str | None,
    config_file: Path | None,
) -> AuditConfig:
    config = AuditConfig(
        profile=profile,
        role_arn=role_arn,
        regions=_parse_list(regions),
        all_regions=all_regions,
        cpu_threshold=cpu_threshold,
        lookback_days=lookback_days,
        gcp_project=gcp_project,
    )
    if config_file:
        config = merge_config(config, load_config_file(config_file))
    return config


def _collect_aws_findings(
    config: AuditConfig,
    scanner_filter: list[str] | None = None,
) -> tuple[list[Finding], dict]:
    session = create_aws_session(config)
    account_id = get_account_id(session)
    regions = get_target_regions(session, config.regions, config.all_regions)
    console.print(f"[bold]Scanning AWS account[/bold] {account_id} across {len(regions)} region(s)...")

    findings = run_all_scanners(session, config, account_id, regions, scanner_filter)
    metadata = {
        "provider": "aws",
        "account_id": account_id,
        "regions": regions,
        "scanners": scanner_filter or ["ebs", "eip", "ec2_idle"],
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
    return findings, metadata


def _collect_findings(
    config: AuditConfig,
    provider: CloudProvider,
    scanner_filter: list[str] | None = None,
) -> tuple[list[Finding], dict]:
    findings: list[Finding] = []
    metadata: dict = {"generated_at": datetime.now(timezone.utc).isoformat(), "providers": []}

    if provider in {CloudProvider.aws, CloudProvider.both}:
        aws_findings, aws_metadata = _collect_aws_findings(config, scanner_filter)
        findings.extend(aws_findings)
        metadata["providers"].append("aws")
        metadata["aws"] = aws_metadata

    if provider in {CloudProvider.gcp, CloudProvider.both}:
        try:
            gcp_findings, gcp_metadata = run_gcp_scanners(config, config.gcp_project, scanner_filter)
        except ImportError:
            console.print(
                "[red]GCP support requires google-cloud-compute.[/red] "
                "Install with: pip install cloud-infra-auditor[gcp]"
            )
            raise typer.Exit(code=1) from None
        console.print(
            f"[bold]Scanning GCP project[/bold] {gcp_metadata['project_id']} "
            f"across {len(gcp_metadata['regions'])} region(s)..."
        )
        findings.extend(gcp_findings)
        metadata["providers"].append("gcp")
        metadata["gcp"] = gcp_metadata

    metadata["total_findings"] = len(findings)
    return findings, metadata


def _filter_findings(
    findings: list[Finding],
    resource_ids: list[str] | None,
    resource_type: str | None,
) -> list[Finding]:
    filtered = findings
    if resource_type:
        filtered = [item for item in filtered if item.resource_type == resource_type]
    if resource_ids:
        id_set = set(resource_ids)
        filtered = [item for item in filtered if item.resource_id in id_set]
    return filtered



@app.command("audit")
def audit(
    profile: str | None = typer.Option(None, help="AWS CLI profile name"),
    role_arn: str | None = typer.Option(None, help="IAM role ARN to assume"),
    regions: str | None = typer.Option(None, help="Comma-separated regions"),
    all_regions: bool = typer.Option(False, "--all-regions", help="Scan all enabled regions"),
    cpu_threshold: float = typer.Option(5.0, help="EC2 idle CPU threshold percent"),
    lookback_days: int = typer.Option(14, help="CloudWatch lookback window in days"),
    gcp_project: str | None = typer.Option(None, help="GCP project ID"),
    config_file: Path | None = typer.Option(None, "--config", "-c", help="YAML config file path"),
    cloud: CloudProvider = typer.Option(CloudProvider.aws, "--cloud", help="Cloud provider to scan"),
    export_format: ExportFormat | None = typer.Option(None, "--export", help="Export findings format"),
    output: Path | None = typer.Option(None, "--output", "-o", help="Export output file path"),
    scanners: str | None = typer.Option(None, help="Comma-separated scanner names"),
) -> None:
    """Scan cloud infrastructure and display cost-saving findings."""
    config = _build_config(
        profile, role_arn, regions, all_regions, cpu_threshold, lookback_days, gcp_project, config_file
    )
    scanner_filter = _parse_list(scanners)
    findings, metadata = _collect_findings(config, cloud, scanner_filter)

    render_findings_table(findings, console)
    render_summary_by_type(findings, console)

    if export_format and output:
        if export_format == ExportFormat.json:
            export_json(findings, output, metadata)
        else:
            export_csv(findings, output)
        console.print(f"[green]Exported findings to[/green] {output}")


@app.command("export")
def export(
    profile: str | None = typer.Option(None, help="AWS CLI profile name"),
    role_arn: str | None = typer.Option(None, help="IAM role ARN to assume"),
    regions: str | None = typer.Option(None, help="Comma-separated regions"),
    all_regions: bool = typer.Option(False, "--all-regions", help="Scan all enabled regions"),
    cpu_threshold: float = typer.Option(5.0, help="EC2 idle CPU threshold percent"),
    lookback_days: int = typer.Option(14, help="CloudWatch lookback window in days"),
    gcp_project: str | None = typer.Option(None, help="GCP project ID"),
    config_file: Path | None = typer.Option(None, "--config", "-c", help="YAML config file path"),
    cloud: CloudProvider = typer.Option(CloudProvider.aws, "--cloud", help="Cloud provider to scan"),
    export_format: ExportFormat = typer.Option(ExportFormat.json, "--format", "-f"),
    output: Path = typer.Option(Path("findings.json"), "--output", "-o"),
    scanners: str | None = typer.Option(None, help="Comma-separated scanner names"),
) -> None:
    """Run an audit and export findings to CSV or JSON."""
    config = _build_config(
        profile, role_arn, regions, all_regions, cpu_threshold, lookback_days, gcp_project, config_file
    )
    scanner_filter = _parse_list(scanners)
    findings, metadata = _collect_findings(config, cloud, scanner_filter)

    if export_format == ExportFormat.json:
        export_json(findings, output, metadata)
    else:
        export_csv(findings, output)
    console.print(
        f"[green]Exported {len(findings)} finding(s) to[/green] {output} "
        f"(${sum(item.estimated_monthly_savings for item in findings):,.2f}/mo potential savings)"
    )


@app.command("cleanup")
def cleanup(
    profile: str | None = typer.Option(None, help="AWS CLI profile name"),
    role_arn: str | None = typer.Option(None, help="IAM role ARN to assume"),
    regions: str | None = typer.Option(None, help="Comma-separated regions"),
    all_regions: bool = typer.Option(False, "--all-regions", help="Scan all enabled regions"),
    cpu_threshold: float = typer.Option(5.0, help="EC2 idle CPU threshold percent"),
    lookback_days: int = typer.Option(14, help="CloudWatch lookback window in days"),
    gcp_project: str | None = typer.Option(None, help="GCP project ID"),
    config_file: Path | None = typer.Option(None, "--config", "-c", help="YAML config file path"),
    cloud: CloudProvider = typer.Option(CloudProvider.aws, "--cloud", help="Cloud provider to scan"),
    execute: bool = typer.Option(False, "--execute", help="Execute cleanup (requires confirmation)"),
    batch: bool = typer.Option(False, "--batch-confirm", help="Use one confirmation for all resources"),
    ids: str | None = typer.Option(None, help="Comma-separated resource IDs to clean up"),
    finding_type: str | None = typer.Option(None, "--finding-type", help="Filter by resource type"),
    scanners: str | None = typer.Option(None, help="Comma-separated scanner names"),
) -> None:
    """Run cleanup in dry-run mode by default, or execute with confirmation."""
    if cloud != CloudProvider.aws and execute:
        console.print("[yellow]Execute cleanup is AWS-only in v1. Running AWS cleanup scan.[/yellow]")
        cloud = CloudProvider.aws

    config = _build_config(
        profile, role_arn, regions, all_regions, cpu_threshold, lookback_days, gcp_project, config_file
    )
    scanner_filter = _parse_list(scanners)
    findings, _metadata = _collect_findings(config, cloud, scanner_filter)
    selected = _filter_findings(findings, _parse_list(ids), finding_type)

    aws_findings = [item for item in selected if not item.resource_type.startswith("gcp_")]
    if execute and cloud == CloudProvider.both and any(item.resource_type.startswith("gcp_") for item in selected):
        console.print("[yellow]Skipping GCP resources for execute cleanup (AWS-only in v1).[/yellow]")

    session = create_aws_session(config)
    execute_cleanup(
        session,
        aws_findings,
        dry_run=not execute,
        batch=batch,
        console=console,
    )


@app.command("init-config")
def init_config(
    output: Path = typer.Option(Path("cloud-auditor.yaml"), "--output", "-o", help="Config file path"),
    force: bool = typer.Option(False, "--force", help="Overwrite an existing config file"),
) -> None:
    """Write a starter YAML configuration file."""
    if output.exists() and not force:
        console.print(f"[red]Config file already exists:[/red] {output}. Use --force to overwrite.")
        raise typer.Exit(code=1)
    output.write_text(default_config_template(), encoding="utf-8")
    console.print(f"[green]Created config template at[/green] {output}")


@app.command("version")
def version() -> None:
    """Show tool version."""
    console.print(f"cloud-auditor {__version__}")


if __name__ == "__main__":
    app()
