from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class Finding:
    resource_id: str
    resource_type: str
    region: str
    account_id: str
    status: str
    estimated_monthly_savings: float
    details: dict[str, Any] = field(default_factory=dict)
    cleanup_action: str = ""
    risk_level: str = "low"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @property
    def unique_key(self) -> str:
        return f"{self.region}:{self.resource_type}:{self.resource_id}"
