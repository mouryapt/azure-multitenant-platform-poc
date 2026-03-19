# terraform/modules/sql_hosting/variables.tf

variable "tenant_name" {
  description = "Customer tenant identifier"
  type        = string
}

variable "environment" {
  description = "Deployment environment (dev, staging, prod)"
  type        = string
  default     = "prod"
}

variable "resource_group_name" {
  description = "Resource group to deploy SQL resources into"
  type        = string
}

variable "location" {
  description = "Azure region"
  type        = string
  default     = "uksouth"
}

variable "sql_admin_username" {
  description = "SQL Server administrator login"
  type        = string
  sensitive   = true
}

variable "sql_admin_password" {
  description = "SQL Server administrator password"
  type        = string
  sensitive   = true
}

variable "sql_sku" {
  description = "Azure SQL Database SKU (e.g., S1, GP_Gen5_2)"
  type        = string
  default     = "S1"
}
