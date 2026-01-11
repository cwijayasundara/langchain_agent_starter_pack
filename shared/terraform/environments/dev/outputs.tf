# Dev Environment Outputs

output "service_url" {
  description = "URL of the deployed Cloud Run service"
  value       = module.cloud_run.service_uri
}

output "service_name" {
  description = "Name of the Cloud Run service"
  value       = module.cloud_run.service_name
}

output "service_account_email" {
  description = "Service account email"
  value       = module.iam.service_account_email
}

output "database_connection_name" {
  description = "Cloud SQL connection name"
  value       = module.database.instance_connection_name
}

output "artifact_registry_url" {
  description = "Artifact Registry URL"
  value       = module.artifact_registry.repository_url
}

output "search_engine_id" {
  description = "Vertex AI Search engine ID"
  value       = module.vertex_ai_search.search_engine_id
}

output "workload_identity_provider" {
  description = "Workload Identity Provider for GitHub Actions"
  value       = module.iam.workload_identity_provider
}
