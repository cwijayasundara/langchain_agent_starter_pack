# Secret Manager Module
# Manages secrets for the agent application

terraform {
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = ">= 5.0"
    }
  }
}

# Create secrets
resource "google_secret_manager_secret" "secrets" {
  for_each = var.secrets

  secret_id = each.key
  project   = var.project_id

  replication {
    auto {}
  }

  labels = merge(var.labels, {
    managed_by = "terraform"
  })
}

# Create secret versions (only if value provided)
resource "google_secret_manager_secret_version" "versions" {
  for_each = { for k, v in var.secrets : k => v if v.value != null }

  secret      = google_secret_manager_secret.secrets[each.key].id
  secret_data = each.value.value
}

# IAM bindings for secret accessors
resource "google_secret_manager_secret_iam_member" "accessors" {
  for_each = { for binding in local.secret_bindings : "${binding.secret_id}-${binding.member}" => binding }

  project   = var.project_id
  secret_id = google_secret_manager_secret.secrets[each.value.secret_id].secret_id
  role      = "roles/secretmanager.secretAccessor"
  member    = each.value.member
}

locals {
  secret_bindings = flatten([
    for secret_id, config in var.secrets : [
      for member in config.accessors : {
        secret_id = secret_id
        member    = member
      }
    ]
  ])
}
