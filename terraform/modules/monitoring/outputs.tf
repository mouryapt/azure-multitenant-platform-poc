# terraform/modules/monitoring/outputs.tf

output "log_analytics_workspace_id" {
  description = "ID of the Log Analytics workspace"
  value       = azurerm_log_analytics_workspace.tenant.id
}

output "log_analytics_workspace_key" {
  description = "Primary shared key for the Log Analytics workspace"
  value       = azurerm_log_analytics_workspace.tenant.primary_shared_key
  sensitive   = true
}

output "action_group_id" {
  description = "ID of the platform ops action group"
  value       = azurerm_monitor_action_group.platform_ops.id
}
