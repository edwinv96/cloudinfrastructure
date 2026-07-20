import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

from cloud_auditor.config import AuditConfig


def build_boto_config() -> Config:
    return Config(
        retries={"max_attempts": 10, "mode": "adaptive"},
        connect_timeout=10,
        read_timeout=60,
    )


def create_aws_session(config: AuditConfig) -> boto3.Session:
    session_kwargs: dict = {}
    if config.profile:
        session_kwargs["profile_name"] = config.profile

    base_session = boto3.Session(**session_kwargs)

    if not config.role_arn:
        return base_session

    sts = base_session.client("sts", config=build_boto_config())
    response = sts.assume_role(
        RoleArn=config.role_arn,
        RoleSessionName=config.role_session_name,
    )
    credentials = response["Credentials"]
    return boto3.Session(
        aws_access_key_id=credentials["AccessKeyId"],
        aws_secret_access_key=credentials["SecretAccessKey"],
        aws_session_token=credentials["SessionToken"],
    )


def get_account_id(session: boto3.Session) -> str:
    sts = session.client("sts", config=build_boto_config())
    return sts.get_caller_identity()["Account"]


def create_client(session: boto3.Session, service: str, region: str):
    return session.client(service, region_name=region, config=build_boto_config())


def is_throttling_error(error: ClientError) -> bool:
    code = error.response.get("Error", {}).get("Code", "")
    return code in {
        "Throttling",
        "ThrottlingException",
        "RequestLimitExceeded",
        "TooManyRequestsException",
        "ProvisionedThroughputExceededException",
    }
