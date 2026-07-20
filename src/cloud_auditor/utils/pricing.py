EC2_HOURLY_RATES = {
    "t2.micro": 0.0116,
    "t2.small": 0.023,
    "t2.medium": 0.0464,
    "t3.micro": 0.0104,
    "t3.small": 0.0208,
    "t3.medium": 0.0416,
    "m5.large": 0.096,
    "m5.xlarge": 0.192,
}


def estimate_ebs_monthly(size_gb: int, price_per_gb: float) -> float:
    return round(size_gb * price_per_gb, 2)


def estimate_eip_monthly(monthly_cost: float) -> float:
    return round(monthly_cost, 2)


def estimate_ec2_monthly(instance_type: str) -> float:
    hourly = EC2_HOURLY_RATES.get(instance_type, 0.05)
    return round(hourly * 730, 2)
