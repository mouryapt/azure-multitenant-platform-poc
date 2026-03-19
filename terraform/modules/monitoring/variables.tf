# terraform/modules/monitoring/variables.tf

variable "tenant_name" {
  description = "Customer tenant identifier"
  type        = string
}

variable "environment" {
  description = "Deployment environment"
  type        = string
  default     = "prod"
}

variable "resource_group_name" {
  description = "Resource group for monitoring resources"
  type        = string
}

variable "location" {
  description = "Azure region"
  type        = string
  default     = "uksouth"
}

variable "log_retention_days" {
  description = "Log Analytics workspace data retention in days"
  type        = number
  default     = 30
}

variable "ops_email" {
  description = "Email address for platform operations alerts"
  type        = string
}

variable "app_service_id" {
  description = "Resource ID of the App Service to monitor"
  type        = string
}

variable "http_5xx_threshold" {
  description = "HTTP 5xx error count threshold for alerting"
  type        = number
  default     = 10
}

variable "response_time_threshold_seconds" {
  description = "Average response time threshold in seconds"
  type        = number
  default     = 5
}
