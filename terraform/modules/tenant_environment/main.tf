# terraform/modules/tenant_environment/main.tf
# Standardised per-tenant Azure environment module
# Provisions: Resource Group, VNet, Subnet, NSG, App Service Plan, App Service, Storage Account

terraform {
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 3.80"
    }
  }
}

# Resource Group per tenant
resource "azurerm_resource_group" "tenant" {
  name     = "rg-${var.tenant_name}-${var.environment}"
  location = var.location

  tags = {
    tenant      = var.tenant_name
    environment = var.environment
    managed_by  = "terraform"
    platform    = "inara-hosting"
  }
}

# Virtual Network per tenant
resource "azurerm_virtual_network" "tenant" {
  name                = "vnet-${var.tenant_name}-${var.environment}"
  address_space       = [var.vnet_cidr]
  location            = azurerm_resource_group.tenant.location
  resource_group_name = azurerm_resource_group.tenant.name

  tags = azurerm_resource_group.tenant.tags
}

# Subnet for application workloads
resource "azurerm_subnet" "app" {
  name                 = "snet-app-${var.tenant_name}"
  resource_group_name  = azurerm_resource_group.tenant.name
  virtual_network_name = azurerm_virtual_network.tenant.name
  address_prefixes     = [var.app_subnet_cidr]
}

# Network Security Group with standard rules
resource "azurerm_network_security_group" "tenant" {
  name                = "nsg-${var.tenant_name}-${var.environment}"
  location            = azurerm_resource_group.tenant.location
  resource_group_name = azurerm_resource_group.tenant.name

  security_rule {
    name                       = "AllowHTTPS"
    priority                   = 100
    direction                  = "Inbound"
    access                     = "Allow"
    protocol                   = "Tcp"
    source_port_range          = "*"
    destination_port_range     = "443"
    source_address_prefix      = "*"
    destination_address_prefix = "*"
  }

  security_rule {
    name                       = "DenyAllInbound"
    priority                   = 4096
    direction                  = "Inbound"
    access                     = "Deny"
    protocol                   = "*"
    source_port_range          = "*"
    destination_port_range     = "*"
    source_address_prefix      = "*"
    destination_address_prefix = "*"
  }

  tags = azurerm_resource_group.tenant.tags
}

resource "azurerm_subnet_network_security_group_association" "app" {
  subnet_id                 = azurerm_subnet.app.id
  network_security_group_id = azurerm_network_security_group.tenant.id
}

# App Service Plan
resource "azurerm_service_plan" "tenant" {
  name                = "asp-${var.tenant_name}-${var.environment}"
  resource_group_name = azurerm_resource_group.tenant.name
  location            = azurerm_resource_group.tenant.location
  os_type             = "Windows"
  sku_name            = var.app_service_sku

  tags = azurerm_resource_group.tenant.tags
}

# App Service
resource "azurerm_windows_web_app" "tenant" {
  name                = "app-${var.tenant_name}-${var.environment}"
  resource_group_name = azurerm_resource_group.tenant.name
  location            = azurerm_resource_group.tenant.location
  service_plan_id     = azurerm_service_plan.tenant.id

  site_config {
    always_on = true
  }

  app_settings = {
    TENANT_NAME = var.tenant_name
    ENVIRONMENT = var.environment
  }

  tags = azurerm_resource_group.tenant.tags
}

# Storage Account for tenant assets
resource "azurerm_storage_account" "tenant" {
  name                     = "st${replace(var.tenant_name, "-", "")}${var.environment}"
  resource_group_name      = azurerm_resource_group.tenant.name
  location                 = azurerm_resource_group.tenant.location
  account_tier             = "Standard"
  account_replication_type = "LRS"

  tags = azurerm_resource_group.tenant.tags
}
