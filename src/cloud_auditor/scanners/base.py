from abc import ABC, abstractmethod

import boto3

from cloud_auditor.config import AuditConfig
from cloud_auditor.models.finding import Finding


class BaseScanner(ABC):
    name: str = "base"

    def __init__(self, session: boto3.Session, config: AuditConfig, account_id: str):
        self.session = session
        self.config = config
        self.account_id = account_id

    @abstractmethod
    def scan(self, regions: list[str]) -> list[Finding]:
        raise NotImplementedError
