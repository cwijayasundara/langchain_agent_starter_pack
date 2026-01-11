# Networking Module Outputs

output "network_name" {
  description = "Name of the VPC network"
  value       = google_compute_network.main.name
}

output "network_id" {
  description = "ID of the VPC network"
  value       = google_compute_network.main.id
}

output "network_self_link" {
  description = "Self-link of the VPC network"
  value       = google_compute_network.main.self_link
}

output "subnet_name" {
  description = "Name of the main subnet"
  value       = google_compute_subnetwork.main.name
}

output "subnet_id" {
  description = "ID of the main subnet"
  value       = google_compute_subnetwork.main.id
}

output "connector_name" {
  description = "Name of the VPC Serverless Connector"
  value       = google_vpc_access_connector.connector.name
}

output "connector_id" {
  description = "ID of the VPC Serverless Connector"
  value       = google_vpc_access_connector.connector.id
}
