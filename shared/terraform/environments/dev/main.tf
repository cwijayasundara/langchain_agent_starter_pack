# Dev Environment Configuration
# Terraform configuration for development environment

terraform {
  required_version = ">= 1.5"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = ">= 5.0"
    }
    random = {
      source  = "hashicorp/random"
      version = ">= 3.0"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

# Data source for project number
data "google_project" "current" {
  project_id = var.project_id
}

locals {
  env    = "dev"
  labels = {
    environment = local.env
    project     = var.project_name
    managed_by  = "terraform"
  }
}

# IAM Module
module "iam" {
  source = "../../modules/iam"

  project_id                   = var.project_id
  project_name                 = var.project_name
  service_account_id           = "${var.project_name}-${local.env}"
  service_account_display_name = "${var.project_name} ${local.env} Service Account"
  github_repository            = var.github_repository
}

# Networking Module
module "networking" {
  source = "../../modules/networking"

  project_id     = var.project_id
  region         = var.region
  network_name   = "${var.project_name}-${local.env}-vpc"
  connector_name = "${var.project_name}-${local.env}-connector"
}

# Database Module
module "database" {
  source = "../../modules/database"

  project_id          = var.project_id
  region              = var.region
  instance_name       = "${var.project_name}-${local.env}"
  tier                = "db-custom-1-3840"  # Smaller for dev
  availability_type   = "ZONAL"
  disk_size           = 10
  deletion_protection = false
  private_network     = module.networking.network_self_link
  labels              = local.labels

  depends_on = [module.networking]
}

# Artifact Registry Module
module "artifact_registry" {
  source = "../../modules/artifact_registry"

  project_id            = var.project_id
  project_number        = data.google_project.current.number
  project_name          = var.project_name
  region                = var.region
  repository_name       = "${var.project_name}-${local.env}"
  service_account_email = module.iam.service_account_email
  labels                = local.labels
}

# Secrets Module
module "secrets" {
  source = "../../modules/secrets"

  project_id = var.project_id
  labels     = local.labels

  secrets = {
    "${var.project_name}-${local.env}-langsmith-api-key" = {
      accessors = ["serviceAccount:${module.iam.service_account_email}"]
    }
    "${var.project_name}-${local.env}-anthropic-api-key" = {
      accessors = ["serviceAccount:${module.iam.service_account_email}"]
    }
    "${var.project_name}-${local.env}-openai-api-key" = {
      accessors = ["serviceAccount:${module.iam.service_account_email}"]
    }
  }
}

# Vertex AI Search (RAG) Module
module "vertex_ai_search" {
  source = "../../modules/vertex_ai_search"

  project_id                 = var.project_id
  data_store_id              = "${var.project_name}-${local.env}-datastore"
  data_store_display_name    = "${var.project_name} ${local.env} Data Store"
  search_engine_id           = "${var.project_name}-${local.env}-search"
  search_engine_display_name = "${var.project_name} ${local.env} Search Engine"
  service_account_email      = module.iam.service_account_email
  labels                     = local.labels
}

# Cloud Run Module
module "cloud_run" {
  source = "../../modules/cloud_run"

  project_id            = var.project_id
  region                = var.region
  service_name          = "${var.project_name}-${local.env}"
  container_image       = "${module.artifact_registry.image_prefix}/agent:latest"
  service_account_email = module.iam.service_account_email
  vpc_connector_name    = module.networking.connector_id
  min_instances         = 0
  max_instances         = 5
  cpu_limit             = "2"
  memory_limit          = "2Gi"
  allow_unauthenticated = true  # For dev testing

  environment_variables = {
    ENV                   = local.env
    PROJECT_ID            = var.project_id
    REGION                = var.region
    LANGSMITH_PROJECT     = "${var.project_name}-${local.env}"
    LANGSMITH_TRACING     = "true"
    SEARCH_ENGINE_ID      = module.vertex_ai_search.search_engine_id
    DB_CONNECTION_NAME    = module.database.instance_connection_name
  }

  secret_environment_variables = [
    {
      name      = "DATABASE_URL"
      secret_id = module.database.connection_string_secret_id
      version   = "latest"
    },
    {
      name      = "LANGSMITH_API_KEY"
      secret_id = "${var.project_name}-${local.env}-langsmith-api-key"
      version   = "latest"
    }
  ]

  labels = local.labels

  depends_on = [module.database, module.secrets]
}

# Monitoring Module
module "monitoring" {
  source = "../../modules/monitoring"

  project_id           = var.project_id
  service_name         = module.cloud_run.service_name
  service_host         = trimprefix(module.cloud_run.service_uri, "https://")
  notification_emails  = var.notification_emails
  enable_uptime_check  = false  # Disabled for dev

  depends_on = [module.cloud_run]
}
