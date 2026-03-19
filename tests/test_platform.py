#!/usr/bin/env python3
"""
pytest test suite for azure-multitenant-platform-poc

Tests cover:
- Tenant migration automation (TenantMigrator)
- Self-service provisioning (TenantProvisioner)
- Platform naming convention validation
- CIDR allocation logic
- Terraform config generation
- Multi-tenant isolation validation

Run with: pytest tests/test_platform.py -v
"""

import json
import sys
import tempfile
from pathlib import Path

import pytest

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from migration.migrate_tenant import (
    TenantConfig,
    TenantMigrator,
    MigrationStatus,
    build_tenant_config,
)
from self_service.provision_tenant import (
    TenantProvisioner,
    ProvisionRequest,
    VALID_APP_SKUS,
    VALID_SQL_SKUS,
    RESERVED_TENANT_NAMES,
)


# ─── Fixtures ────────────────────────────────────────────────────────────────

@pytest.fixture
def sample_config():
    """Standard tenant config for testing."""
    return build_tenant_config("acme", "legacy-host-01")


@pytest.fixture
def dry_run_migrator(sample_config):
    """Migrator in dry-run mode."""
    return TenantMigrator(sample_config, dry_run=True)


@pytest.fixture
def provisioner_with_registry(tmp_path):
    """Provisioner backed by a temporary registry file."""
    registry = tmp_path / "tenant_registry.json"
    return TenantProvisioner(registry_path=registry)


# ─── Test 1: Tenant name format validation ───────────────────────────────────

def test_tenant_name_format_valid(provisioner_with_registry):
    """Valid tenant names should pass validation."""
    valid_names = ["acme", "globex-corp", "tenant123", "uk-brand"]
    for name in valid_names:
        is_valid, errors = provisioner_with_registry.validate_request(
            name, "prod", "B2", "S1", "ops@inara.co.uk"
        )
        assert is_valid, f"Expected '{name}' to be valid, got errors: {errors}"


# ─── Test 2: Reserved tenant name rejection ───────────────────────────────────

def test_reserved_tenant_name_rejected(provisioner_with_registry):
    """Reserved names should be rejected."""
    for reserved in RESERVED_TENANT_NAMES:
        is_valid, errors = provisioner_with_registry.validate_request(
            reserved, "prod", "B2", "S1", "ops@inara.co.uk"
        )
        assert not is_valid, f"Reserved name '{reserved}' should be rejected"
        assert any("reserved" in e for e in errors), f"Expected 'reserved' in errors for '{reserved}'"


# ─── Test 3: Invalid tenant name format ───────────────────────────────────────

def test_invalid_tenant_name_format(provisioner_with_registry):
    """Uppercase and special characters in tenant names should be rejected."""
    invalid_names = ["Acme", "GLOBEX", "tenant_name", "tenant name", "ten@nt"]
    for name in invalid_names:
        is_valid, errors = provisioner_with_registry.validate_request(
            name, "prod", "B2", "S1", "ops@inara.co.uk"
        )
        assert not is_valid, f"Expected '{name}' to be invalid"


# ─── Test 4: Invalid App Service SKU rejection ───────────────────────────────

def test_invalid_app_service_sku_rejected(provisioner_with_registry):
    """Invalid App Service SKUs should be rejected."""
    is_valid, errors = provisioner_with_registry.validate_request(
        "mytenant", "prod", "INVALID_SKU", "S1", "ops@inara.co.uk"
    )
    assert not is_valid
    assert any("App Service SKU" in e for e in errors)


# ─── Test 5: Invalid SQL SKU rejection ───────────────────────────────────────

def test_invalid_sql_sku_rejected(provisioner_with_registry):
    """Invalid SQL SKUs should be rejected."""
    is_valid, errors = provisioner_with_registry.validate_request(
        "mytenant", "prod", "B2", "ULTRA_MAX", "ops@inara.co.uk"
    )
    assert not is_valid
    assert any("SQL SKU" in e for e in errors)


# ─── Test 6: CIDR allocation produces non-overlapping blocks ─────────────────

def test_cidr_allocation_no_overlap(provisioner_with_registry):
    """Multiple sequential allocations should not overlap."""
    allocated = set()
    for i in range(5):
        vnet_cidr, subnet_cidr = provisioner_with_registry.allocate_cidr()
        assert vnet_cidr not in allocated, f"CIDR {vnet_cidr} was allocated twice"
        allocated.add(vnet_cidr)
        # Register it to simulate real allocation
        provisioner_with_registry._registry.setdefault("cidr_allocations", []).append(vnet_cidr)


# ─── Test 7: Duplicate tenant registration prevented ─────────────────────────

def test_duplicate_tenant_rejected(provisioner_with_registry):
    """Registering the same tenant twice should be rejected."""
    provisioner_with_registry._registry["tenants"] = [{"name": "existing-tenant"}]

    is_valid, errors = provisioner_with_registry.validate_request(
        "existing-tenant", "prod", "B2", "S1", "ops@inara.co.uk"
    )
    assert not is_valid
    assert any("already exists" in e for e in errors)


# ─── Test 8: Terraform config generation includes tenant name ─────────────────

def test_terraform_config_contains_tenant(provisioner_with_registry):
    """Generated Terraform config must reference the correct tenant name."""
    from datetime import datetime, timezone
    request = ProvisionRequest(
        tenant_name="mytestclient",
        environment="prod",
        location="uksouth",
        app_service_sku="B2",
        sql_sku="S1",
        ops_email="ops@inara.co.uk",
        vnet_cidr="10.50.0.0/16",
        app_subnet_cidr="10.50.1.0/24",
        requested_by="test-runner",
        requested_at=datetime.now(timezone.utc).isoformat(),
    )
    config = provisioner_with_registry.generate_terraform_config(request)
    assert "mytestclient" in config
    assert "10.50.0.0/16" in config
    assert "B2" in config
    assert "S1" in config
    assert 'backend "azurerm"' in config


# ─── Test 9: Pre-migration validation passes for valid config ─────────────────

def test_pre_migration_validation_passes(dry_run_migrator):
    """Valid migration config should pass pre-validation."""
    result = dry_run_migrator.validate_source_environment()
    assert result.success, f"Pre-validation should pass, got errors: {result.errors}"


# ─── Test 10: Pre-migration validation fails for unreachable source ───────────

def test_pre_migration_validation_fails_unreachable_host():
    """Unreachable source host should fail pre-validation."""
    config = TenantConfig(
        tenant_name="test-tenant",
        source_host="unreachable-host",
        target_resource_group="rg-test-tenant-prod",
        target_app_service="app-test-tenant-prod",
        target_sql_server="sql-test-tenant-prod",
        target_sql_database="sqldb-test-tenant-prod",
    )
    migrator = TenantMigrator(config, dry_run=True)
    result = migrator.validate_source_environment()
    assert not result.success
    assert len(result.errors) > 0
    assert any("unreachable" in e.lower() or "reach" in e.lower() for e in result.errors)


# ─── Test 11: Full dry-run migration completes successfully ──────────────────

def test_full_dry_run_migration_succeeds(sample_config):
    """A full dry-run migration pipeline should succeed end-to-end."""
    migrator = TenantMigrator(sample_config, dry_run=True)
    report = migrator.run_migration()
    assert report["success"], f"Migration should succeed in dry-run, got: {report}"
    assert report["status"] == MigrationStatus.COMPLETED.value
    assert len(report["log"]) > 0


# ─── Test 12: Migration log records all steps ────────────────────────────────

def test_migration_log_completeness(dry_run_migrator):
    """Migration log should record all pipeline steps."""
    dry_run_migrator.run_migration()
    log_steps = {entry["step"] for entry in dry_run_migrator.migration_log}
    expected_steps = {
        "pre_validation",
        "terraform_provision",
        "data_migration",
        "dns_cutover",
    }
    assert expected_steps.issubset(log_steps), (
        f"Expected steps {expected_steps} not all found in log: {log_steps}"
    )


# ─── Test 13: Rollback changes status to ROLLED_BACK ────────────────────────

def test_rollback_sets_correct_status(dry_run_migrator):
    """Rollback should set migration status to ROLLED_BACK."""
    result = dry_run_migrator.rollback()
    assert result.success
    assert result.status == MigrationStatus.ROLLED_BACK
    assert dry_run_migrator.status == MigrationStatus.ROLLED_BACK


# ─── Test 14: build_tenant_config generates correct resource names ─────────

def test_build_tenant_config_naming():
    """build_tenant_config should generate correct Azure resource names."""
    config = build_tenant_config("newclient", "old-server-01")
    assert config.target_resource_group == "rg-newclient-prod"
    assert config.target_app_service == "app-newclient-prod"
    assert config.target_sql_server == "sql-newclient-prod"
    assert config.target_sql_database == "sqldb-newclient-prod"
    assert config.tenant_name == "newclient"
    assert config.source_host == "old-server-01"


# ─── Test 15: Provisioner dry-run does not write files ───────────────────────

def test_dry_run_does_not_write_files(provisioner_with_registry, tmp_path):
    """Dry-run provisioning should not write Terraform config files."""
    result = provisioner_with_registry.provision(
        tenant_name="drytest",
        ops_email="ops@inara.co.uk",
        dry_run=True,
    )
    assert result["success"]
    assert result["dry_run"] is True
    # No terraform directory should be created
    env_dir = tmp_path / "terraform" / "environments" / "drytest"
    assert not env_dir.exists(), "Dry-run should not create terraform directories"


# ─── Test 16: Alert rules JSON is valid and complete ─────────────────────────

def test_alert_rules_json_valid():
    """Alert rules JSON should be parseable and contain required fields."""
    alert_path = Path(__file__).parent.parent / "monitoring" / "alert_rules.json"
    assert alert_path.exists(), f"Alert rules file not found: {alert_path}"

    with open(alert_path) as f:
        data = json.load(f)

    assert "alert_rules" in data
    assert len(data["alert_rules"]) >= 5, "Should have at least 5 alert rules"

    required_fields = {"name", "description", "metric_namespace", "metric_name", "threshold", "severity"}
    for rule in data["alert_rules"]:
        missing = required_fields - set(rule.keys())
        assert not missing, f"Alert rule '{rule.get('name')}' missing fields: {missing}"


# ─── Test 17: Invalid environment in provision request ───────────────────────

def test_invalid_environment_rejected(provisioner_with_registry):
    """Invalid environment values should fail validation."""
    is_valid, errors = provisioner_with_registry.validate_request(
        "validtenant", "production", "B2", "S1", "ops@inara.co.uk"
    )
    assert not is_valid
    assert any("environment" in e.lower() for e in errors)


# ─── Test 18: Multi-tenant CIDR isolation (no overlap between tenants) ────────

def test_multi_tenant_cidr_isolation(provisioner_with_registry):
    """Tenants should receive non-overlapping CIDR blocks."""
    allocated_vnets = []
    for i in range(10):
        vnet, subnet = provisioner_with_registry.allocate_cidr()
        assert vnet not in allocated_vnets, f"CIDR overlap detected: {vnet}"
        allocated_vnets.append(vnet)
        provisioner_with_registry._registry.setdefault("cidr_allocations", []).append(vnet)

    # Verify all VNets are unique
    assert len(set(allocated_vnets)) == len(allocated_vnets)
