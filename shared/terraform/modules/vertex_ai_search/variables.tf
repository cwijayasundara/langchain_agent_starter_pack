# Vertex AI Search Module Variables

variable "project_id" {
  description = "GCP project ID"
  type        = string
}

variable "location" {
  description = "Location for Vertex AI Search (global or us)"
  type        = string
  default     = "global"
}

variable "data_store_id" {
  description = "ID of the data store"
  type        = string
}

variable "data_store_display_name" {
  description = "Display name of the data store"
  type        = string
}

variable "search_engine_id" {
  description = "ID of the search engine"
  type        = string
}

variable "search_engine_display_name" {
  description = "Display name of the search engine"
  type        = string
}

variable "search_tier" {
  description = "Search tier (SEARCH_TIER_STANDARD or SEARCH_TIER_ENTERPRISE)"
  type        = string
  default     = "SEARCH_TIER_STANDARD"
}

variable "search_add_ons" {
  description = "Search add-ons to enable"
  type        = list(string)
  default     = ["SEARCH_ADD_ON_LLM"]
}

variable "company_name" {
  description = "Company name for the search engine"
  type        = string
  default     = null
}

variable "parsing_config_overrides" {
  description = "Parsing configuration overrides for specific file types"
  type = list(object({
    file_type = string
  }))
  default = []
}

variable "service_account_email" {
  description = "Service account email for agent access"
  type        = string
}

variable "create_staging_bucket" {
  description = "Create a GCS bucket for document staging"
  type        = bool
  default     = true
}

variable "bucket_location" {
  description = "Location for the staging bucket"
  type        = string
  default     = "US"
}

variable "bucket_force_destroy" {
  description = "Force destroy bucket on deletion"
  type        = bool
  default     = false
}

variable "staging_retention_days" {
  description = "Days to retain documents in staging bucket"
  type        = number
  default     = 30
}

variable "labels" {
  description = "Labels to apply"
  type        = map(string)
  default     = {}
}
