# Artifact Registry Module Variables

variable "project_id" {
  description = "GCP project ID"
  type        = string
}

variable "project_number" {
  description = "GCP project number (for Cloud Build service account)"
  type        = string
}

variable "project_name" {
  description = "Project name for descriptions"
  type        = string
}

variable "region" {
  description = "GCP region"
  type        = string
  default     = "us-central1"
}

variable "repository_name" {
  description = "Name of the Artifact Registry repository"
  type        = string
}

variable "service_account_email" {
  description = "Service account email for Cloud Run"
  type        = string
}

variable "enable_cloudbuild_access" {
  description = "Enable Cloud Build access to push images"
  type        = bool
  default     = true
}

variable "keep_count" {
  description = "Number of recent image versions to keep"
  type        = number
  default     = 10
}

variable "retention_days" {
  description = "Days to retain untagged images"
  type        = number
  default     = 30
}

variable "reader_members" {
  description = "Additional IAM members with reader access"
  type        = list(string)
  default     = []
}

variable "writer_members" {
  description = "Additional IAM members with writer access"
  type        = list(string)
  default     = []
}

variable "labels" {
  description = "Labels to apply"
  type        = map(string)
  default     = {}
}
