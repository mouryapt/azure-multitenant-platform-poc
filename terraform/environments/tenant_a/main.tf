# terraform/environments/tenant_a/main.tf
# Customer A: Acme Corp — production environment

terraform {
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 3.80"
    }
  }

  backend "azurerm" {
    resource_group_name  = "rg-platform-tfstate"
    storage_account_name = "stplatformtfstate"
    container_name       = "tfstate"
    key                  = "tenant-a/terraform.tfstate"
  }
}

provider "azurerm" {
  features {}
}

module "tenant_env" {
  source = "../../modules/tenant_environment"

  tenant_name     = "acme"
  environment     = "prod"
  location        = "uksouth"
  vnet_cidr       = "10.10.0.0/16"
  app_subnet_cidr = "10.10.1.0/24"
  app_service_sku = "B2"
}

module "sql" {
  source = "../../modules/sql_hosting"

  tenant_name         = "acme"
  environment         = "prod"
  resource_group_name = module.tenant_env.resource_group_name
  location            = "uksouth"
  sql_admin_username  = var.sql_admin_username
  sql_admin_password  = var.sql_admin_password
  sql_sku             = "S1"
}

module "monitoring" {
  source = "../../modules/monitoring"

  tenant_name         = "acme"
  environment         = "prod"
  resource_group_name = module.tenant_env.resource_group_name
  location            = "uksouth"
  ops_email           = var.ops_email
  app_service_id      = "/subscriptions/${var.subscription_id}/resourceGroups/${module.tenant_env.resource_group_name}/providers/Microsoft.Web/sites/app-acme-prod"
}

variable "sql_admin_username" {
  type      = string
  sensitive = true
}

variable "sql_admin_password" {
  type      = string
  sensitive = true
}

variable "ops_email" {
  type = string
}

variable "subscription_id" {
  type = string
}
