"""AWS evidence collector (boto3, read only).

Requires `pip install boto3` and credentials with read access, for example the AWS
managed policy SecurityAudit. Each probe is independent: a permission error on one
service is recorded and the related checks report "not_collected".
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


class AWSCollector:
    name = "aws"

    def __init__(self, region: str | None = None, profile: str | None = None):
        try:
            import boto3  # noqa: PLC0415
        except ImportError as exc:  # pragma: no cover - depends on optional extra
            raise RuntimeError("boto3 is required for the AWS collector: pip install 'ai-grc[aws]'") from exc
        self.session = boto3.Session(profile_name=profile, region_name=region)
        self.evidence: dict[str, Any] = {}
        self.errors: dict[str, str] = {}

    def _probe(self, keys: list[str], fn) -> None:
        try:
            fn()
        except Exception as exc:  # noqa: BLE001 - any API or permission error
            for k in keys:
                self.errors[k] = f"{type(exc).__name__}: {exc}"

    def collect(self) -> dict[str, Any]:
        account = self.session.client("sts").get_caller_identity()["Account"]
        iam = self.session.client("iam")

        def account_summary():
            m = iam.get_account_summary()["SummaryMap"]
            self.evidence["aws.iam.root_mfa_enabled"] = m.get("AccountMFAEnabled", 0) == 1
            self.evidence["aws.iam.root_access_keys_present"] = m.get("AccountAccessKeysPresent", 0) > 0

        def password_policy():
            try:
                p = iam.get_account_password_policy()["PasswordPolicy"]
                self.evidence["aws.iam.password_min_length"] = p.get("MinimumPasswordLength", 0)
            except iam.exceptions.NoSuchEntityException:
                self.evidence["aws.iam.password_min_length"] = 0  # no policy: AWS default applies

        def users():
            now = datetime.now(timezone.utc)
            no_mfa = stale = 0
            for page in iam.get_paginator("list_users").paginate():
                for u in page["Users"]:
                    name = u["UserName"]
                    try:
                        iam.get_login_profile(UserName=name)
                        has_console = True
                    except iam.exceptions.NoSuchEntityException:
                        has_console = False
                    if has_console and not iam.list_mfa_devices(UserName=name)["MFADevices"]:
                        no_mfa += 1
                    for k in iam.list_access_keys(UserName=name)["AccessKeyMetadata"]:
                        if k["Status"] == "Active" and (now - k["CreateDate"]).days > 90:
                            stale += 1
            self.evidence["aws.iam.console_users_without_mfa"] = no_mfa
            self.evidence["aws.iam.stale_access_keys"] = stale

        def cloudtrail():
            ct = self.session.client("cloudtrail")
            trails = ct.describe_trails(includeShadowTrails=False)["trailList"]
            logging_mr = any(t.get("IsMultiRegionTrail") and ct.get_trail_status(Name=t["TrailARN"])["IsLogging"]
                             for t in trails)
            self.evidence["aws.cloudtrail.multi_region_logging"] = logging_mr
            self.evidence["aws.cloudtrail.log_file_validation"] = bool(trails) and all(
                t.get("LogFileValidationEnabled") for t in trails)

        def guardduty():
            gd = self.session.client("guardduty")
            ids = gd.list_detectors()["DetectorIds"]
            self.evidence["aws.guardduty.enabled"] = any(
                gd.get_detector(DetectorId=i)["Status"] == "ENABLED" for i in ids)

        def s3_bpa():
            s3c = self.session.client("s3control")
            try:
                c = s3c.get_public_access_block(AccountId=account)["PublicAccessBlockConfiguration"]
                self.evidence["aws.s3.account_public_access_block"] = all(
                    c.get(k) for k in ("BlockPublicAcls", "IgnorePublicAcls", "BlockPublicPolicy", "RestrictPublicBuckets"))
            except s3c.exceptions.NoSuchPublicAccessBlockConfiguration:
                self.evidence["aws.s3.account_public_access_block"] = False

        def ebs():
            ec2 = self.session.client("ec2")
            self.evidence["aws.ec2.ebs_encryption_default"] = ec2.get_ebs_encryption_by_default()["EbsEncryptionByDefault"]

        def config():
            st = self.session.client("config").describe_configuration_recorder_status()["ConfigurationRecordersStatus"]
            self.evidence["aws.config.recording"] = any(s.get("recording") for s in st)

        def securityhub():
            sh = self.session.client("securityhub")
            try:
                sh.describe_hub()
                self.evidence["aws.securityhub.enabled"] = True
            except sh.exceptions.InvalidAccessException:
                self.evidence["aws.securityhub.enabled"] = False

        def backup():
            plans = self.session.client("backup").list_backup_plans()["BackupPlansList"]
            self.evidence["aws.backup.plan_count"] = len(plans)

        self._probe(["aws.iam.root_mfa_enabled", "aws.iam.root_access_keys_present"], account_summary)
        self._probe(["aws.iam.password_min_length"], password_policy)
        self._probe(["aws.iam.console_users_without_mfa", "aws.iam.stale_access_keys"], users)
        self._probe(["aws.cloudtrail.multi_region_logging", "aws.cloudtrail.log_file_validation"], cloudtrail)
        self._probe(["aws.guardduty.enabled"], guardduty)
        self._probe(["aws.s3.account_public_access_block"], s3_bpa)
        self._probe(["aws.ec2.ebs_encryption_default"], ebs)
        self._probe(["aws.config.recording"], config)
        self._probe(["aws.securityhub.enabled"], securityhub)
        self._probe(["aws.backup.plan_count"], backup)
        return {"evidence": self.evidence, "errors": self.errors,
                "subject": {"aws_account": account, "aws_region": self.session.region_name}}
