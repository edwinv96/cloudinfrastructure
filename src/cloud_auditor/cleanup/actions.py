import boto3
from rich.console import Console

from cloud_auditor.auth.aws import create_client
from cloud_auditor.models.finding import Finding
from cloud_auditor.utils.retry import with_retry


def describe_cleanup_action(finding: Finding) -> str:
    action_map = {
        "delete_volume": f"Delete EBS volume {finding.resource_id} in {finding.region}",
        "release_address": f"Release Elastic IP {finding.resource_id} in {finding.region}",
        "stop_instance": f"Stop EC2 instance {finding.resource_id} in {finding.region}",
        "delete_disk": f"Delete GCP disk {finding.resource_id} in {finding.region}",
        "release_address_gcp": f"Release GCP static IP {finding.resource_id} in {finding.region}",
    }
    if finding.resource_type == "gcp_ip":
        return f"Release GCP static IP {finding.resource_id} in {finding.region}"
    return action_map.get(finding.cleanup_action, f"Apply {finding.cleanup_action} to {finding.resource_id}")


def execute_cleanup(
    session: boto3.Session,
    findings: list[Finding],
    *,
    dry_run: bool = True,
    batch: bool = False,
    console: Console | None = None,
) -> list[str]:
    console = console or Console()
    if not findings:
        console.print("[green]No findings selected for cleanup.[/green]")
        return []

    actions = [describe_cleanup_action(finding) for finding in findings]

    if dry_run:
        console.print("[bold yellow]Dry-run mode (default): no changes will be made.[/bold yellow]")
        for action in actions:
            console.print(f"  [dim]WOULD[/dim] {action}")
        return actions

    confirmed_findings = _confirm_findings(findings, batch=batch, console=console)
    if not confirmed_findings:
        console.print("[yellow]Cleanup cancelled.[/yellow]")
        return []

    completed: list[str] = []
    for finding in confirmed_findings:
        action = describe_cleanup_action(finding)
        try:
            _apply_cleanup(session, finding)
            completed.append(action)
            console.print(f"[green]DONE[/green] {action}")
        except Exception as exc:
            console.print(f"[red]FAILED[/red] {action}: {exc}")
    return completed


def _confirm_findings(
    findings: list[Finding],
    *,
    batch: bool,
    console: Console,
) -> list[Finding]:
    if batch:
        console.print("[bold]The following actions will be executed:[/bold]")
        for finding in findings:
            console.print(f"  - {describe_cleanup_action(finding)}")
        if not console.input("\nProceed with batch cleanup? [y/N]: ").strip().lower().startswith("y"):
            return []
        return findings

    confirmed: list[Finding] = []
    for finding in findings:
        prompt = f"{describe_cleanup_action(finding)}. Proceed? [y/N]: "
        if console.input(prompt).strip().lower().startswith("y"):
            confirmed.append(finding)
    return confirmed


def _apply_cleanup(session: boto3.Session, finding: Finding) -> None:
    ec2 = create_client(session, "ec2", finding.region)
    if finding.cleanup_action == "delete_volume":
        with_retry(lambda: ec2.delete_volume(VolumeId=finding.resource_id))
    elif finding.cleanup_action == "release_address":
        if finding.resource_id.startswith("eipalloc-"):
            with_retry(lambda: ec2.release_address(AllocationId=finding.resource_id))
        else:
            with_retry(lambda: ec2.release_address(PublicIp=finding.details.get("public_ip")))
    elif finding.cleanup_action == "stop_instance":
        with_retry(lambda: ec2.stop_instances(InstanceIds=[finding.resource_id]))
    else:
        raise ValueError(f"Unsupported cleanup action: {finding.cleanup_action}")
