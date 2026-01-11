# Dev Environment Variables

variable "project_id" {
  description = "GCP project ID"
  type        = string
}

variable "project_name" {
  description = "Project name (used for resource naming)"
  type        = string
  default     = "my-agent"
}

variable "region" {
  description = "GCP region"
  type        = string
  default     = "us-central1"
}

variable "github_repository" {
  description = "GitHub repository in format 'owner/repo'"
  type        = string
  default     = null
}

variable "notification_emails" {
  description = "Email addresses for alert notifications"
  type        = list(string)
  default     = []
}
