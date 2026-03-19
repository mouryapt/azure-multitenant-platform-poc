# terraform/modules/sql_hosting/outputs.tf

output "sql_server_fqdn" {
  description = "Fully qualified domain name of the SQL Server"
  value       = azurerm_mssql_server.tenant.fully_qualified_domain_name
}

output "sql_database_name" {
  description = "Name of the Azure SQL Database"
  value       = azurerm_mssql_database.tenant.name
}

output "sql_server_id" {
  description = "Resource ID of the SQL Server"
  value       = azurerm_mssql_server.tenant.id
}

output "connection_string_template" {
  description = "Connection string template for the tenant SQL database"
  value       = "Server=${azurerm_mssql_server.tenant.fully_qualified_domain_name};Database=${azurerm_mssql_database.tenant.name};User Id=${var.sql_admin_username};Password=<password>;"
  sensitive   = true
}
