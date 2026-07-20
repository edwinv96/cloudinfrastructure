from rich.console import Console
from rich.table import Table

from cloud_auditor.models.finding import Finding

RISK_STYLE = {
    "low": "green",
    "medium": "yellow",
    "high": "red bold",
}


def render_findings_table(findings: list[Finding], console: Console | None = None) -> None:
    console = console or Console()
    table = Table(title="Cloud Infrastructure Audit Findings", show_lines=True)
    table.add_column("Resource ID", style="cyan", no_wrap=True)
    table.add_column("Type")
    table.add_column("Region")
    table.add_column("Status")
    table.add_column("Est. Monthly Savings", justify="right")
    table.add_column("Risk")
    table.add_column("Details")

    if not findings:
        console.print("[green]No cost-wasting resources found.[/green]")
        return

    sorted_findings = sorted(
        findings,
        key=lambda item: item.estimated_monthly_savings,
        reverse=True,
    )
    for finding in sorted_findings:
        details = ", ".join(f"{key}={value}" for key, value in finding.details.items())
        table.add_row(
            finding.resource_id,
            finding.resource_type,
            finding.region,
            finding.status,
            f"${finding.estimated_monthly_savings:,.2f}",
            f"[{RISK_STYLE.get(finding.risk_level, 'white')}]{finding.risk_level}[/]",
            details,
        )

    total_savings = sum(item.estimated_monthly_savings for item in findings)
    console.print(table)
    console.print(
        f"\n[bold]Total findings:[/bold] {len(findings)}  "
        f"[bold]Estimated monthly savings:[/bold] ${total_savings:,.2f}"
    )


def render_summary_by_type(findings: list[Finding], console: Console | None = None) -> None:
    console = console or Console()
    if not findings:
        return

    summary: dict[str, dict[str, float | int]] = {}
    for finding in findings:
        bucket = summary.setdefault(
            finding.resource_type,
            {"count": 0, "savings": 0.0},
        )
        bucket["count"] = int(bucket["count"]) + 1
        bucket["savings"] = float(bucket["savings"]) + finding.estimated_monthly_savings

    table = Table(title="Summary by Resource Type")
    table.add_column("Resource Type")
    table.add_column("Count", justify="right")
    table.add_column("Est. Monthly Savings", justify="right")

    for resource_type, values in sorted(summary.items()):
        table.add_row(
            resource_type,
            str(values["count"]),
            f"${values['savings']:,.2f}",
        )

    console.print(table)
