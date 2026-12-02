# Offline fixture for MO-INSTALLER-LIFECYCLE-REMEDIATION-01D.
# Mirrors the count-guarded output expressions of terraform/modules/lambda and
# terraform/modules/monitoring using the built-in terraform_data provider.
# No AWS provider, no remote backend, no network access.
terraform {
  required_version = ">= 1.5"
}

variable "enabled" {
  type        = bool
  description = "Simulates var.monitoring_enabled (resource count guard)."
}

variable "dashboard_enabled" {
  type        = bool
  description = "Simulates var.dashboard_enabled (dashboard count guard)."
}

resource "terraform_data" "handler" {
  count = var.enabled ? 1 : 0
  input = { name = "fixture-log-group" }
}

resource "terraform_data" "dashboard" {
  count = var.dashboard_enabled && var.enabled ? 1 : 0
  input = { name = "fixture-dashboard" }
}

# Mirrors modules/lambda/outputs.tf log_group_name (hardened).
output "log_group_name" {
  value = try(terraform_data.handler[0].id, null)
}

# Mirrors modules/monitoring/outputs.tf dashboard_name (hardened).
output "dashboard_name" {
  value = try(var.dashboard_enabled && var.enabled ? terraform_data.dashboard[0].id : null, null)
}
