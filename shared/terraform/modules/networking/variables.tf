# Networking Module Variables

variable "project_id" {
  description = "GCP project ID"
  type        = string
}

variable "region" {
  description = "GCP region"
  type        = string
  default     = "us-central1"
}

variable "network_name" {
  description = "Name of the VPC network"
  type        = string
}

variable "subnet_cidr" {
  description = "CIDR range for the main subnet"
  type        = string
  default     = "10.0.0.0/24"
}

variable "connector_subnet_cidr" {
  description = "CIDR range for the VPC connector subnet"
  type        = string
  default     = "10.0.1.0/28"
}

variable "connector_name" {
  description = "Name of the VPC Serverless Connector"
  type        = string
}

variable "connector_ip_range" {
  description = "IP range for the VPC connector"
  type        = string
  default     = "10.8.0.0/28"
}

variable "connector_min_instances" {
  description = "Minimum instances for VPC connector"
  type        = number
  default     = 2
}

variable "connector_max_instances" {
  description = "Maximum instances for VPC connector"
  type        = number
  default     = 10
}

variable "connector_machine_type" {
  description = "Machine type for VPC connector"
  type        = string
  default     = "e2-micro"
}

variable "enable_private_services" {
  description = "Enable private service connection for Cloud SQL"
  type        = bool
  default     = true
}
