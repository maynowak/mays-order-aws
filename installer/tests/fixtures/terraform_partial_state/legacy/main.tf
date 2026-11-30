# NEGATIVE control for MO-INSTALLER-LIFECYCLE-REMEDIATION-01D.
# Identical to ../hardened/main.tf but WITHOUT the try(..., null) guard.
# The refresh-only / partial-state scenario must fail here with "Invalid index";
# this proves the regression test is not vacuous.
terraform {
  required_version = ">= 1.5"
}

variable "enabled" {
  type = bool
}

variable "dashboard_enabled" {
  type = bool
}

resource "terraform_data" "handler" {
  count = var.enabled ? 1 : 0
  input = { name = "fixture-log-group" }
}

resource "terraform_data" "dashboard" {
  count = var.dashboard_enabled && var.enabled ? 1 : 0
  input = { name = "fixture-dashboard" }
}

output "log_group_name" {
  value = terraform_data.handler[0].id
}

output "dashboard_name" {
  value = var.dashboard_enabled && var.enabled ? terraform_data.dashboard[0].id : null
}
