# IAM Module Outputs

output "service_account_email" {
  description = "Email of the agent service account"
  value       = google_service_account.agent.email
}

output "service_account_id" {
  description = "ID of the agent service account"
  value       = google_service_account.agent.id
}

output "service_account_name" {
  description = "Name of the agent service account"
  value       = google_service_account.agent.name
}

output "cicd_service_account_email" {
  description = "Email of the CI/CD service account"
  value       = var.create_cicd_service_account ? google_service_account.cicd[0].email : null
}

output "workload_identity_pool_id" {
  description = "Workload Identity Pool ID"
  value       = var.create_workload_identity_pool ? google_iam_workload_identity_pool.github[0].workload_identity_pool_id : var.workload_identity_pool_id
}

output "workload_identity_provider" {
  description = "Workload Identity Provider name"
  value       = var.create_workload_identity_pool ? google_iam_workload_identity_pool_provider.github[0].name : null
}
