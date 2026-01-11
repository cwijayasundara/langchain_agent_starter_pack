# Vertex AI Search Module
# Data store and search application for RAG

terraform {
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = ">= 5.0"
    }
  }
}

# Vertex AI Search Data Store
resource "google_discovery_engine_data_store" "main" {
  location                    = var.location
  data_store_id               = var.data_store_id
  display_name                = var.data_store_display_name
  industry_vertical           = "GENERIC"
  content_config              = "CONTENT_REQUIRED"
  solution_types              = ["SOLUTION_TYPE_SEARCH"]
  create_advanced_site_search = false
  project                     = var.project_id

  document_processing_config {
    default_parsing_config {
      digital_parsing_config {}
    }

    dynamic "parsing_config_overrides" {
      for_each = var.parsing_config_overrides
      content {
        file_type = parsing_config_overrides.value.file_type
        digital_parsing_config {}
      }
    }
  }
}

# Vertex AI Search Engine (Search Application)
resource "google_discovery_engine_search_engine" "main" {
  engine_id      = var.search_engine_id
  collection_id  = "default_collection"
  location       = var.location
  display_name   = var.search_engine_display_name
  data_store_ids = [google_discovery_engine_data_store.main.data_store_id]
  project        = var.project_id

  search_engine_config {
    search_tier    = var.search_tier
    search_add_ons = var.search_add_ons
  }

  common_config {
    company_name = var.company_name
  }
}

# GCS Bucket for document staging (optional)
resource "google_storage_bucket" "documents" {
  count = var.create_staging_bucket ? 1 : 0

  name          = "${var.project_id}-${var.data_store_id}-documents"
  location      = var.bucket_location
  project       = var.project_id
  force_destroy = var.bucket_force_destroy

  uniform_bucket_level_access = true

  lifecycle_rule {
    condition {
      age = var.staging_retention_days
    }
    action {
      type = "Delete"
    }
  }

  labels = var.labels
}

# IAM: Allow service account to access the data store
resource "google_project_iam_member" "discovery_engine_user" {
  project = var.project_id
  role    = "roles/discoveryengine.editor"
  member  = "serviceAccount:${var.service_account_email}"
}

# Cloud Function for document ingestion (placeholder)
# In production, you would deploy a Cloud Function to process and ingest documents
