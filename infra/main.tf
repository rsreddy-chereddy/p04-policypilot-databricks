# Azure resources for PolicyPilot: resource group, Premium Databricks workspace (needed for Unity Catalog),
# ADLS Gen2 account + access connector for UC managed storage.
# terraform init && terraform apply -var="prefix=policypilot" -var="location=centralindia"
terraform {
  required_providers {
    azurerm = { source = "hashicorp/azurerm", version = "~> 4.0" }
  }
}
provider "azurerm" {
  features {}
}

variable "prefix" { default = "policypilot" }
variable "location" { default = "centralindia" }

resource "azurerm_resource_group" "rg" {
  name     = "${var.prefix}-rg"
  location = var.location
}

resource "azurerm_databricks_workspace" "ws" {
  name                = "${var.prefix}-ws"
  resource_group_name = azurerm_resource_group.rg.name
  location            = var.location
  sku                 = "premium"
}

resource "azurerm_storage_account" "uc" {
  name                     = replace("${var.prefix}ucstore", "-", "")
  resource_group_name      = azurerm_resource_group.rg.name
  location                 = var.location
  account_tier             = "Standard"
  account_replication_type = "LRS"
  is_hns_enabled           = true
}

resource "azurerm_storage_container" "uc" {
  name               = "unity-catalog"
  storage_account_id = azurerm_storage_account.uc.id
}

resource "azurerm_databricks_access_connector" "uc" {
  name                = "${var.prefix}-uc-connector"
  resource_group_name = azurerm_resource_group.rg.name
  location            = var.location
  identity { type = "SystemAssigned" }
}

resource "azurerm_role_assignment" "uc_blob" {
  scope                = azurerm_storage_account.uc.id
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = azurerm_databricks_access_connector.uc.identity[0].principal_id
}

output "workspace_url" { value = "https://${azurerm_databricks_workspace.ws.workspace_url}" }
output "uc_storage_root" {
  value = "abfss://${azurerm_storage_container.uc.name}@${azurerm_storage_account.uc.name}.dfs.core.windows.net/"
}
output "access_connector_id" { value = azurerm_databricks_access_connector.uc.id }
