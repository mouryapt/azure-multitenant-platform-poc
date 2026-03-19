# terraform/modules/tenant_environment/outputs.tf

output "resource_group_name" {
  description = "Name of the tenant resource group"
  value       = azurerm_resource_group.tenant.name
}

output "vnet_id" {
  description = "ID of the tenant Virtual Network"
  value       = azurerm_virtual_network.tenant.id
}

output "app_service_url" {
  description = "Default hostname of the tenant App Service"
  value       = azurerm_windows_web_app.tenant.default_hostname
}

output "storage_account_name" {
  description = "Name of the tenant storage account"
  value       = azurerm_storage_account.tenant.name
}

output "nsg_id" {
  description = "ID of the tenant Network Security Group"
  value       = azurerm_network_security_group.tenant.id
}
