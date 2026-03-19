# azure-multitenant-platform-poc

A proof-of-concept demonstrating a scalable, multi-tenant Azure hosting platform built with Terraform, automated customer migration pipelines, platform standardisation patterns, and full observability via Azure Monitor.

## Architecture Overview

This POC simulates the Inara replatforming scenario: replacing fragmented, manually-configured hosting environments with a standardised, IaC-driven Azure platform that supports multiple customer tenants.

```
azure-multitenant-platform-poc/
├── terraform/
│   ├── modules/
│   │   ├── tenant_environment/   # Standardised per-tenant Azure resources
│   │   ├── sql_hosting/          # Azure SQL + SQL Server VM hosting
│   │   └── monitoring/           # Azure Monitor + Log Analytics
│   └── environments/
│       ├── tenant_a/             # Customer A environment
│       └── tenant_b/             # Customer B environment
├── migration/
│   ├── migrate_tenant.py         # Customer migration automation
│   └── migration_runbook.md      # Runbook for cut-over process
├── self_service/
│   └── provision_tenant.py       # Self-service tenant provisioning
├── monitoring/
│   └── alert_rules.json          # Azure Monitor alert definitions
├── tests/
│   └── test_platform.py          # pytest test suite (10+ tests)
└── README.md
```

## Key Capabilities Demonstrated

1. **Multi-Tenant Terraform Modules** — Reusable modules for Azure VMs, App Services, Azure SQL, and VNet per tenant
2. **Customer Migration Automation** — Python-driven migration pipeline with validation and rollback
3. **Platform Standardisation** — Enforced naming conventions, tagging, RBAC, and NSG policies
4. **Self-Service Provisioning** — Tenant onboarding in minutes via parameterised pipeline
5. **Observability Stack** — Azure Monitor alerts and Log Analytics workspace per tenant

## Running the Tests

```bash
pip install pytest pytest-mock
pytest tests/ -v
```

## Technologies

- Terraform (Azure Provider)
- Python 3.11
- Azure VMs, App Services, Azure SQL, VNet, NSG
- Azure Monitor, Log Analytics
- Packer (VM image automation)
- Azure DevOps / GitHub Actions CI/CD
- PowerShell, Bash
