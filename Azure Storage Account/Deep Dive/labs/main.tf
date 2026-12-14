# Secure-by-default storage account (Lab 12 starting point)
# export ARM_SUBSCRIPTION_ID=$(az account show --query id -o tsv)   # never commit this
# terraform init && terraform plan -var="rg_name=rg-storage-lab"

terraform {
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.0"
    }
    random = {
      source = "hashicorp/random"
    }
  }
}

provider "azurerm" {
  features {}
  storage_use_azuread = true # manage containers with Entra ID because shared key is disabled
}

variable "rg_name" {
  type    = string
  default = "rg-storage-lab"
}

variable "location" {
  type    = string
  default = "australiaeast"
}

variable "replication" {
  type    = string
  default = "LRS" # LRS | ZRS | GRS | GZRS | RAGRS | RAGZRS
}

data "azurerm_resource_group" "rg" {
  name = var.rg_name
}

resource "random_string" "suffix" {
  length  = 8
  upper   = false
  special = false
}

resource "azurerm_storage_account" "sa" {
  name                     = "stlab${random_string.suffix.result}"
  resource_group_name      = data.azurerm_resource_group.rg.name
  location                 = var.location
  account_kind             = "StorageV2"
  account_tier             = "Standard"
  account_replication_type = var.replication
  access_tier              = "Hot"

  min_tls_version                   = "TLS1_2"
  https_traffic_only_enabled        = true
  allow_nested_items_to_be_public   = false
  shared_access_key_enabled         = false
  cross_tenant_replication_enabled  = false
  default_to_oauth_authentication   = true

  blob_properties {
    versioning_enabled = true
    delete_retention_policy {
      days = 7
    }
    container_delete_retention_policy {
      days = 7
    }
  }

  tags = {
    env   = "lab"
    owner = "platform"
  }
}

resource "azurerm_storage_container" "images" {
  name                  = "images"
  storage_account_id    = azurerm_storage_account.sa.id
  container_access_type = "private"
}

output "blob_endpoint" {
  value = azurerm_storage_account.sa.primary_blob_endpoint
}
