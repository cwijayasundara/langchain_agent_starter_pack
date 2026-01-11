# Monitoring Module Variables

variable "project_id" {
  description = "GCP project ID"
  type        = string
}

variable "service_name" {
  description = "Name of the Cloud Run service to monitor"
  type        = string
}

variable "service_host" {
  description = "Host of the Cloud Run service (for uptime checks)"
  type        = string
  default     = null
}

variable "health_check_path" {
  description = "Health check endpoint path"
  type        = string
  default     = "/health"
}

variable "notification_emails" {
  description = "Email addresses for alert notifications"
  type        = list(string)
  default     = []
}

variable "enable_uptime_check" {
  description = "Enable uptime check for the service"
  type        = bool
  default     = true
}

variable "error_rate_threshold" {
  description = "Error rate threshold for alerts (percentage)"
  type        = number
  default     = 5
}

variable "latency_threshold_ms" {
  description = "P95 latency threshold for alerts (milliseconds)"
  type        = number
  default     = 5000
}

variable "instance_count_threshold" {
  description = "Instance count threshold for alerts"
  type        = number
  default     = 8
}
