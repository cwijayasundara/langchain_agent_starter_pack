# IAM Module
# Manages service accounts and IAM bindings for the agent

terraform {
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = ">= 5.0"
    }
  }
}

# Service Account for Cloud Run
resource "google_service_account" "agent" {
  account_id   = var.service_account_id
  display_name = var.service_account_display_name
  description  = "Service account for ${var.project_name} agent"
  project      = var.project_id
}

# IAM roles for the service account
resource "google_project_iam_member" "agent_roles" {
  for_each = toset(var.service_account_roles)

  project = var.project_id
  role    = each.value
  member  = "serviceAccount:${google_service_account.agent.email}"
}

# Workload Identity binding for GitHub Actions
resource "google_service_account_iam_member" "workload_identity" {
  count = var.enable_workload_identity ? 1 : 0

  service_account_id = google_service_account.agent.name
  role               = "roles/iam.workloadIdentityUser"
  member             = "principalSet://iam.googleapis.com/${var.workload_identity_pool_id}/attribute.repository/${var.github_repository}"
}

# Workload Identity Pool for GitHub Actions
resource "google_iam_workload_identity_pool" "github" {
  count = var.create_workload_identity_pool ? 1 : 0

  workload_identity_pool_id = var.workload_identity_pool_name
  display_name              = "GitHub Actions Pool"
  description               = "Identity pool for GitHub Actions CI/CD"
  project                   = var.project_id
}

# Workload Identity Provider for GitHub
resource "google_iam_workload_identity_pool_provider" "github" {
  count = var.create_workload_identity_pool ? 1 : 0

  workload_identity_pool_id          = google_iam_workload_identity_pool.github[0].workload_identity_pool_id
  workload_identity_pool_provider_id = "github-provider"
  display_name                       = "GitHub Provider"
  project                            = var.project_id

  attribute_mapping = {
    "google.subject"       = "assertion.sub"
    "attribute.actor"      = "assertion.actor"
    "attribute.repository" = "assertion.repository"
    "attribute.ref"        = "assertion.ref"
  }

  attribute_condition = var.github_repository != null ? "assertion.repository == '${var.github_repository}'" : null

  oidc {
    issuer_uri = "https://token.actions.githubusercontent.com"
  }
}

# Service account for CI/CD
resource "google_service_account" "cicd" {
  count = var.create_cicd_service_account ? 1 : 0

  account_id   = "${var.service_account_id}-cicd"
  display_name = "CI/CD Service Account"
  description  = "Service account for CI/CD pipelines"
  project      = var.project_id
}

# CI/CD service account roles
resource "google_project_iam_member" "cicd_roles" {
  for_each = var.create_cicd_service_account ? toset(var.cicd_roles) : toset([])

  project = var.project_id
  role    = each.value
  member  = "serviceAccount:${google_service_account.cicd[0].email}"
}

# Allow CI/CD SA to impersonate agent SA
resource "google_service_account_iam_member" "cicd_impersonation" {
  count = var.create_cicd_service_account ? 1 : 0

  service_account_id = google_service_account.agent.name
  role               = "roles/iam.serviceAccountUser"
  member             = "serviceAccount:${google_service_account.cicd[0].email}"
}
