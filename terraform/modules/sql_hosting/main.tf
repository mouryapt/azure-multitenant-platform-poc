# terraform/modules/sql_hosting/main.tf
# Azure SQL Server and Database module for tenant workloads
# Supports Azure SQL Database hosting (SSRS/SSIS data sources)

terraform {
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 3.80"
    }
  }
}

# Azure SQL Server per tenant
resource "azurerm_mssql_server" "tenant" {
  name                         = "sql-${var.tenant_name}-${var.environment}"
  resource_group_name          = var.resource_group_name
  location                     = var.location
  version                      = "12.0"
  administrator_login          = var.sql_admin_username
  administrator_login_password = var.sql_admin_password

  tags = {
    tenant      = var.tenant_name
    environment = var.environment
    managed_by  = "terraform"
  }
}

# Azure SQL Database
resource "azurerm_mssql_database" "tenant" {
  name           = "sqldb-${var.tenant_name}-${var.environment}"
  server_id      = azurerm_mssql_server.tenant.id
  collation      = "SQL_Latin1_General_CP1_CI_AS"
  license_type   = "LicenseIncluded"
  sku_name       = var.sql_sku

  tags = {
    tenant      = var.tenant_name
    environment = var.environment
    managed_by  = "terraform"
  }
}

# Firewall rule to allow Azure services
resource "azurerm_mssql_firewall_rule" "allow_azure_services" {
  name             = "AllowAzureServices"
  server_id        = azurerm_mssql_server.tenant.id
  start_ip_address = "0.0.0.0"
  end_ip_address   = "0.0.0.0"
}

# SQL Server auditing policy
resource "azurerm_mssql_server_extended_auditing_policy" "tenant" {
  server_id                               = azurerm_mssql_server.tenant.id
  retention_in_days                       = 30
  log_monitoring_enabled                  = true
}
