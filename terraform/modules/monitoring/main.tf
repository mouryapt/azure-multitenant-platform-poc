# terraform/modules/monitoring/main.tf
# Azure Monitor + Log Analytics workspace per tenant

terraform {
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 3.80"
    }
  }
}

# Log Analytics Workspace
resource "azurerm_log_analytics_workspace" "tenant" {
  name                = "law-${var.tenant_name}-${var.environment}"
  location            = var.location
  resource_group_name = var.resource_group_name
  sku                 = "PerGB2018"
  retention_in_days   = var.log_retention_days

  tags = {
    tenant      = var.tenant_name
    environment = var.environment
    managed_by  = "terraform"
  }
}

# Action Group for alerting
resource "azurerm_monitor_action_group" "platform_ops" {
  name                = "ag-${var.tenant_name}-${var.environment}-ops"
  resource_group_name = var.resource_group_name
  short_name          = "platformops"

  email_receiver {
    name                    = "Platform Operations"
    email_address           = var.ops_email
    use_common_alert_schema = true
  }
}

# Metric Alert — App Service 5xx errors
resource "azurerm_monitor_metric_alert" "app_5xx" {
  name                = "alert-${var.tenant_name}-app-5xx"
  resource_group_name = var.resource_group_name
  scopes              = [var.app_service_id]
  description         = "Alert when 5xx HTTP errors exceed threshold for tenant ${var.tenant_name}"
  severity            = 2
  frequency           = "PT5M"
  window_size         = "PT15M"

  criteria {
    metric_namespace = "Microsoft.Web/sites"
    metric_name      = "Http5xx"
    aggregation      = "Total"
    operator         = "GreaterThan"
    threshold        = var.http_5xx_threshold
  }

  action {
    action_group_id = azurerm_monitor_action_group.platform_ops.id
  }
}

# Metric Alert — App Service response time
resource "azurerm_monitor_metric_alert" "response_time" {
  name                = "alert-${var.tenant_name}-response-time"
  resource_group_name = var.resource_group_name
  scopes              = [var.app_service_id]
  description         = "Alert when average response time exceeds threshold for tenant ${var.tenant_name}"
  severity            = 3
  frequency           = "PT5M"
  window_size         = "PT15M"

  criteria {
    metric_namespace = "Microsoft.Web/sites"
    metric_name      = "AverageResponseTime"
    aggregation      = "Average"
    operator         = "GreaterThan"
    threshold        = var.response_time_threshold_seconds
  }

  action {
    action_group_id = azurerm_monitor_action_group.platform_ops.id
  }
}
