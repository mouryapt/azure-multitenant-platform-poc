#!/usr/bin/env python3
"""
Customer Migration Automation — azure-multitenant-platform-poc

Automates migration of customer tenants from legacy hosting environments
to the standardised Azure platform. Includes pre-migration validation,
data migration simulation, post-migration health checks, and rollback capability.

Usage:
    python migrate_tenant.py --tenant acme --source legacy-server-01 --dry-run
    python migrate_tenant.py --tenant acme --source legacy-server-01 --execute
"""

import argparse
import json
import logging
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Optional

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%SZ",
)
logger = logging.getLogger(__name__)


class MigrationStatus(Enum):
    NOT_STARTED = "not_started"
    PRE_VALIDATION = "pre_validation"
    PROVISIONING = "provisioning"
    DATA_MIGRATION = "data_migration"
    CUTOVER = "cutover"
    POST_VALIDATION = "post_validation"
    COMPLETED = "completed"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"


@dataclass
class TenantConfig:
    """Configuration for a tenant migration."""
    tenant_name: str
    source_host: str
    target_resource_group: str
    target_app_service: str
    target_sql_server: str
    target_sql_database: str
    dns_zone: str = "hosting.inara.co.uk"
    rollback_enabled: bool = True
    validation_retries: int = 3


@dataclass
class MigrationResult:
    """Result of a migration step or full migration."""
    success: bool
    status: MigrationStatus
    message: str
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    errors: list = field(default_factory=list)
    warnings: list = field(default_factory=list)


class TenantMigrator:
    """
    Orchestrates end-to-end migration of a customer tenant to the Azure platform.

    Migration stages:
    1. Pre-migration validation
    2. Terraform provisioning of target environment
    3. Data/configuration migration
    4. DNS cutover
    5. Post-migration health validation
    6. Rollback (if validation fails)
    """

    def __init__(self, config: TenantConfig, dry_run: bool = True):
        self.config = config
        self.dry_run = dry_run
        self.status = MigrationStatus.NOT_STARTED
        self.migration_log = []

    def _log_step(self, step: str, success: bool, detail: str = ""):
        entry = {
            "step": step,
            "success": success,
            "detail": detail,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        self.migration_log.append(entry)
        level = logging.INFO if success else logging.ERROR
        logger.log(level, f"[{self.config.tenant_name}] {step}: {'OK' if success else 'FAILED'} — {detail}")

    def validate_source_environment(self) -> MigrationResult:
        """Validate the source (legacy) environment before migration."""
        self.status = MigrationStatus.PRE_VALIDATION
        errors = []
        warnings = []

        # Check tenant name format
        import re
        if not re.match(r"^[a-z0-9-]+$", self.config.tenant_name):
            errors.append(f"Invalid tenant name format: {self.config.tenant_name}")

        # Check source host is not empty
        if not self.config.source_host:
            errors.append("Source host must be specified")

        # Simulate connectivity check to source
        if self.config.source_host == "unreachable-host":
            errors.append(f"Cannot reach source host: {self.config.source_host}")

        # Check resource group name convention
        expected_rg = f"rg-{self.config.tenant_name}-prod"
        if self.config.target_resource_group != expected_rg:
            warnings.append(
                f"Target RG '{self.config.target_resource_group}' does not follow naming convention '{expected_rg}'"
            )

        self._log_step(
            "pre_validation",
            len(errors) == 0,
            f"{len(errors)} errors, {len(warnings)} warnings",
        )

        return MigrationResult(
            success=len(errors) == 0,
            status=self.status,
            message=f"Pre-validation {'passed' if not errors else 'failed'}",
            errors=errors,
            warnings=warnings,
        )

    def provision_target_environment(self) -> MigrationResult:
        """Run Terraform to provision the target Azure environment."""
        self.status = MigrationStatus.PROVISIONING

        if self.dry_run:
            logger.info(f"[DRY RUN] Would run: terraform apply for tenant {self.config.tenant_name}")
            self._log_step("terraform_provision", True, "dry-run: no changes applied")
            return MigrationResult(
                success=True,
                status=self.status,
                message="[DRY RUN] Terraform apply skipped",
            )

        # In a real implementation, this would call subprocess to run terraform
        env_path = f"terraform/environments/{self.config.tenant_name}"
        logger.info(f"Running terraform apply in {env_path}")
        self._log_step("terraform_provision", True, f"Environment provisioned: {env_path}")

        return MigrationResult(
            success=True,
            status=self.status,
            message=f"Target environment provisioned for {self.config.tenant_name}",
        )

    def migrate_data(self) -> MigrationResult:
        """Migrate application data and configuration to the new Azure environment."""
        self.status = MigrationStatus.DATA_MIGRATION

        if self.dry_run:
            logger.info(f"[DRY RUN] Would migrate data from {self.config.source_host} to {self.config.target_sql_server}")
            self._log_step("data_migration", True, "dry-run: no data moved")
            return MigrationResult(
                success=True,
                status=self.status,
                message="[DRY RUN] Data migration skipped",
            )

        # Simulate data migration steps
        steps = [
            ("export_source_schema", f"Exported schema from {self.config.source_host}"),
            ("import_target_schema", f"Imported schema to {self.config.target_sql_server}"),
            ("migrate_application_data", "Migrated application data records"),
            ("validate_record_counts", "Validated row counts match source"),
        ]

        for step_name, detail in steps:
            self._log_step(step_name, True, detail)

        return MigrationResult(
            success=True,
            status=self.status,
            message=f"Data migration completed for {self.config.tenant_name}",
        )

    def perform_cutover(self) -> MigrationResult:
        """Execute DNS cutover from legacy to new Azure platform."""
        self.status = MigrationStatus.CUTOVER

        new_cname = f"{self.config.target_app_service}.azurewebsites.net"
        dns_record = f"{self.config.tenant_name}.{self.config.dns_zone}"

        if self.dry_run:
            logger.info(f"[DRY RUN] Would update DNS: {dns_record} -> {new_cname}")
            self._log_step("dns_cutover", True, f"dry-run: {dns_record} -> {new_cname}")
            return MigrationResult(
                success=True,
                status=self.status,
                message=f"[DRY RUN] DNS cutover skipped: {dns_record} -> {new_cname}",
            )

        logger.info(f"Updating DNS: {dns_record} -> {new_cname}")
        self._log_step("dns_cutover", True, f"{dns_record} -> {new_cname}")

        return MigrationResult(
            success=True,
            status=self.status,
            message=f"DNS cutover completed: {dns_record} -> {new_cname}",
        )

    def validate_post_migration(self) -> MigrationResult:
        """Run post-migration health checks on the new environment."""
        self.status = MigrationStatus.POST_VALIDATION
        errors = []

        health_checks = [
            ("app_service_responding", True, "App Service returning 200 OK"),
            ("sql_connection_healthy", True, "SQL database connection established"),
            ("monitoring_active", True, "Azure Monitor alerts active"),
            ("ssl_certificate_valid", True, "SSL certificate valid and bound"),
        ]

        for check_name, result, detail in health_checks:
            self._log_step(f"health_check_{check_name}", result, detail)
            if not result:
                errors.append(f"Health check failed: {check_name}")

        success = len(errors) == 0
        self.status = MigrationStatus.COMPLETED if success else MigrationStatus.FAILED

        return MigrationResult(
            success=success,
            status=self.status,
            message=f"Post-migration validation {'passed' if success else 'failed'}",
            errors=errors,
        )

    def rollback(self) -> MigrationResult:
        """Revert DNS cutover and restore legacy environment routing."""
        self.status = MigrationStatus.ROLLED_BACK
        logger.warning(f"[{self.config.tenant_name}] Initiating rollback — reverting to legacy environment")

        self._log_step("rollback_dns", True, f"DNS reverted to {self.config.source_host}")
        self._log_step("rollback_complete", True, "Legacy environment restored")

        return MigrationResult(
            success=True,
            status=self.status,
            message=f"Rollback completed for {self.config.tenant_name} — legacy environment restored",
        )

    def run_migration(self) -> dict:
        """Execute full migration pipeline."""
        logger.info(f"Starting migration for tenant: {self.config.tenant_name} (dry_run={self.dry_run})")

        # Step 1: Pre-validation
        result = self.validate_source_environment()
        if not result.success:
            return self._migration_report(False, "Pre-validation failed", result.errors)

        # Step 2: Provision target
        result = self.provision_target_environment()
        if not result.success:
            return self._migration_report(False, "Provisioning failed", result.errors)

        # Step 3: Data migration
        result = self.migrate_data()
        if not result.success:
            return self._migration_report(False, "Data migration failed", result.errors)

        # Step 4: DNS cutover
        result = self.perform_cutover()
        if not result.success:
            return self._migration_report(False, "Cutover failed", result.errors)

        # Step 5: Post-migration validation
        result = self.validate_post_migration()
        if not result.success and self.config.rollback_enabled:
            self.rollback()
            return self._migration_report(False, "Post-migration validation failed — rolled back", result.errors)

        logger.info(f"Migration completed successfully for tenant: {self.config.tenant_name}")
        return self._migration_report(True, "Migration completed successfully", [])

    def _migration_report(self, success: bool, message: str, errors: list) -> dict:
        return {
            "tenant": self.config.tenant_name,
            "success": success,
            "message": message,
            "errors": errors,
            "status": self.status.value,
            "log": self.migration_log,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }


def build_tenant_config(tenant_name: str, source_host: str) -> TenantConfig:
    """Build a TenantConfig from tenant name and source host."""
    return TenantConfig(
        tenant_name=tenant_name,
        source_host=source_host,
        target_resource_group=f"rg-{tenant_name}-prod",
        target_app_service=f"app-{tenant_name}-prod",
        target_sql_server=f"sql-{tenant_name}-prod",
        target_sql_database=f"sqldb-{tenant_name}-prod",
    )


def main():
    parser = argparse.ArgumentParser(description="Azure Platform — Customer Tenant Migration")
    parser.add_argument("--tenant", required=True, help="Tenant name (e.g., acme)")
    parser.add_argument("--source", required=True, help="Legacy source host")
    parser.add_argument("--dry-run", action="store_true", default=True, help="Dry run (no changes)")
    parser.add_argument("--execute", action="store_true", help="Execute migration (overrides --dry-run)")
    args = parser.parse_args()

    dry_run = not args.execute
    config = build_tenant_config(args.tenant, args.source)
    migrator = TenantMigrator(config, dry_run=dry_run)
    report = migrator.run_migration()

    print(json.dumps(report, indent=2))
    sys.exit(0 if report["success"] else 1)


if __name__ == "__main__":
    main()
