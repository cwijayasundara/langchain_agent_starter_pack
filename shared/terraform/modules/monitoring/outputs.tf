# Monitoring Module Outputs

output "dashboard_id" {
  description = "ID of the monitoring dashboard"
  value       = google_monitoring_dashboard.agent.id
}

output "uptime_check_id" {
  description = "ID of the uptime check"
  value       = var.enable_uptime_check ? google_monitoring_uptime_check_config.agent[0].uptime_check_id : null
}

output "notification_channel_ids" {
  description = "IDs of notification channels"
  value       = [for ch in google_monitoring_notification_channel.email : ch.id]
}

output "alert_policy_ids" {
  description = "IDs of alert policies"
  value = {
    error_rate     = google_monitoring_alert_policy.error_rate.id
    latency        = google_monitoring_alert_policy.latency.id
    instance_count = google_monitoring_alert_policy.instance_count.id
  }
}
