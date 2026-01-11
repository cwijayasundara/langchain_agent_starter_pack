# Vertex AI Search Module Outputs

output "data_store_id" {
  description = "ID of the data store"
  value       = google_discovery_engine_data_store.main.data_store_id
}

output "data_store_name" {
  description = "Full resource name of the data store"
  value       = google_discovery_engine_data_store.main.name
}

output "search_engine_id" {
  description = "ID of the search engine"
  value       = google_discovery_engine_search_engine.main.engine_id
}

output "search_engine_name" {
  description = "Full resource name of the search engine"
  value       = google_discovery_engine_search_engine.main.name
}

output "staging_bucket_name" {
  description = "Name of the document staging bucket"
  value       = var.create_staging_bucket ? google_storage_bucket.documents[0].name : null
}

output "staging_bucket_url" {
  description = "URL of the document staging bucket"
  value       = var.create_staging_bucket ? google_storage_bucket.documents[0].url : null
}
