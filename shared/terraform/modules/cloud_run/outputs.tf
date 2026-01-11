# Cloud Run Module Outputs

output "service_name" {
  description = "Name of the Cloud Run service"
  value       = google_cloud_run_v2_service.agent.name
}

output "service_uri" {
  description = "URI of the Cloud Run service"
  value       = google_cloud_run_v2_service.agent.uri
}

output "service_id" {
  description = "ID of the Cloud Run service"
  value       = google_cloud_run_v2_service.agent.id
}

output "latest_revision" {
  description = "Latest revision of the service"
  value       = google_cloud_run_v2_service.agent.latest_ready_revision
}

output "custom_domain_url" {
  description = "Custom domain URL if configured"
  value       = var.custom_domain != null ? "https://${var.custom_domain}" : null
}
