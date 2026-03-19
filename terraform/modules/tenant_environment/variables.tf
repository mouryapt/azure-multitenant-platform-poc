# terraform/modules/tenant_environment/variables.tf

variable "tenant_name" {
  description = "Name of the customer tenant (e.g., 'acme', 'globex')"
  type        = string

  validation {
    condition     = can(regex("^[a-z0-9-]+$", var.tenant_name))
    error_message = "Tenant name must be lowercase alphanumeric with hyphens only."
  }
}

variable "environment" {
  description = "Environment tier (dev, staging, prod)"
  type        = string
  default     = "prod"

  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "Environment must be dev, staging, or prod."
  }
}

variable "location" {
  description = "Azure region for the tenant environment"
  type        = string
  default     = "uksouth"
}

variable "vnet_cidr" {
  description = "CIDR block for the tenant VNet"
  type        = string
  default     = "10.0.0.0/16"
}

variable "app_subnet_cidr" {
  description = "CIDR block for the application subnet"
  type        = string
  default     = "10.0.1.0/24"
}

variable "app_service_sku" {
  description = "App Service Plan SKU"
  type        = string
  default     = "B2"
}
