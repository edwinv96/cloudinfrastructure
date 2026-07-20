from datetime import datetime, timedelta, timezone

from cloud_auditor.auth.aws import create_client
from cloud_auditor.models.finding import Finding
from cloud_auditor.scanners.base import BaseScanner
from cloud_auditor.utils.pricing import estimate_ec2_monthly
from cloud_auditor.utils.retry import with_retry


class EC2IdleScanner(BaseScanner):
    name = "ec2_idle"

    def scan(self, regions: list[str]) -> list[Finding]:
        findings: list[Finding] = []
        end_time = datetime.now(timezone.utc)
        start_time = end_time - timedelta(days=self.config.lookback_days)

        for region in regions:
            ec2 = create_client(self.session, "ec2", region)
            cloudwatch = create_client(self.session, "cloudwatch", region)

            def _fetch_instances():
                paginator = ec2.get_paginator("describe_instances")
                instances = []
                for page in paginator.paginate(
                    Filters=[{"Name": "instance-state-name", "Values": ["running"]}]
                ):
                    for reservation in page.get("Reservations", []):
                        instances.extend(reservation.get("Instances", []))
                return instances

            instances = with_retry(_fetch_instances)
            for instance in instances:
                instance_id = instance["InstanceId"]
                instance_type = instance.get("InstanceType", "unknown")

                def _fetch_cpu(instance_id=instance_id):
                    response = cloudwatch.get_metric_statistics(
                        Namespace="AWS/EC2",
                        MetricName="CPUUtilization",
                        Dimensions=[{"Name": "InstanceId", "Value": instance_id}],
                        StartTime=start_time,
                        EndTime=end_time,
                        Period=86400,
                        Statistics=["Average"],
                    )
                    return response.get("Datapoints", [])

                datapoints = with_retry(_fetch_cpu)
                if not datapoints:
                    continue

                avg_cpu = sum(point["Average"] for point in datapoints) / len(datapoints)
                if avg_cpu >= self.config.cpu_threshold:
                    continue

                findings.append(
                    Finding(
                        resource_id=instance_id,
                        resource_type="ec2_idle",
                        region=region,
                        account_id=self.account_id,
                        status="underutilized",
                        estimated_monthly_savings=estimate_ec2_monthly(instance_type),
                        details={
                            "instance_type": instance_type,
                            "avg_cpu_percent": round(avg_cpu, 2),
                            "lookback_days": self.config.lookback_days,
                            "cpu_threshold": self.config.cpu_threshold,
                        },
                        cleanup_action="stop_instance",
                        risk_level="medium",
                    )
                )
        return findings
