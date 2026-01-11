# IAM Module Variables

variable "project_id" {
  description = "GCP project ID"
  type        = string
}

variable "project_name" {
  description = "Project name for descriptions"
  type        = string
}

variable "service_account_id" {
  description = "Service account ID"
  type        = string
}

variable "service_account_display_name" {
  description = "Service account display name"
  type        = string
  default     = "Agent Service Account"
}

variable "service_account_roles" {
  description = "IAM roles to grant to the service account"
  type        = list(string)
  default = [
    "roles/aiplatform.user",
    "roles/cloudsql.client",
    "roles/secretmanager.secretAccessor",
    "roles/storage.objectUser",
    "roles/logging.logWriter",
    "roles/cloudtrace.agent",
    "roles/monitoring.metricWriter",
  ]
}

variable "enable_workload_identity" {
  description = "Enable Workload Identity for GitHub Actions"
  type        = bool
  default     = true
}

variable "create_workload_identity_pool" {
  description = "Create Workload Identity Pool"
  type        = bool
  default     = true
}

variable "workload_identity_pool_id" {
  description = "Existing Workload Identity Pool ID"
  type        = string
  default     = null
}

variable "workload_identity_pool_name" {
  description = "Name for new Workload Identity Pool"
  type        = string
  default     = "github-actions-pool"
}

variable "github_repository" {
  description = "GitHub repository in format 'owner/repo'"
  type        = string
  default     = null
}

variable "create_cicd_service_account" {
  description = "Create separate service account for CI/CD"
  type        = bool
  default     = true
}

variable "cicd_roles" {
  description = "IAM roles for CI/CD service account"
  type        = list(string)
  default = [
    "roles/run.admin",
    "roles/artifactregistry.writer",
    "roles/cloudbuild.builds.builder",
    "roles/iam.serviceAccountUser",
  ]
}
