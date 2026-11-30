variable "project_name" {
  description = "Name des Projekts; wird als Prefix fuer Ressourcen-Namen verwendet."
  type        = string
}

variable "tags" {
  description = "Zusaetzliche Tags, die den IAM-Ressourcen mitgegeben werden."
  type        = map(string)
  default     = {}
}

variable "dynamodb_table_arn" {
  description = "ARN der DynamoDB-Tabelle fuer DynamoDB-Berechtigungen in der IAM-Policy."
  type        = string
}

variable "dynamodb_gsi1_arn" {
  description = "ARN des GSI1-Index fuer DynamoDB-Berechtigungen in der IAM-Policy."
  type        = string
}

variable "dynamodb_gsi3_arn" {
  description = "ARN des DynamoDB GSI3 (Processing-Recovery, MO-RC4-P02I-B2)."
  type        = string
}

variable "dynamodb_gsi2_arn" {
  description = "ARN des GSI2-Index fuer DynamoDB-Berechtigungen in der IAM-Policy."
  type        = string
}

variable "sqs_queue_arn" {
  description = "ARN der SQS Queue fuer SQS-Berechtigungen in der IAM-Policy."
  type        = string
  default     = ""
}

variable "sqs_enabled" {
  description = <<-EOT
    Plan-bekanntes Gate fuer die SQS-IAM-Berechtigung (GAP-06).
    true  = Handler-Policy mit sqs:SendMessage auf sqs_queue_arn wird erzeugt;
            ein leerer sqs_queue_arn ist dann ein harter Fehler (Precondition).
    false = keine SQS-bezogenen IAM-Ressourcen (Standard, z. B. synchroner Betrieb).
    Der Wert muss vor der Queue-Erstellung bekannt sein; er darf NICHT vom
    berechneten Queue-ARN abgeleitet werden.
  EOT
  type        = bool
  default     = false
}

variable "privacy_secret_enabled" {
  description = "Enables exact GetSecretValue on the privacy secret ARN. Default false."
  type        = bool
  default     = false
}

variable "privacy_secret_arn" {
  description = "Exact ARN of the approved privacy secret; required when privacy_secret_enabled=true."
  type        = string
  default     = ""
}

variable "privacy_kms_key_arn" {
  description = "Optional exact customer-managed KMS key ARN. DescribeSecret and kms:Decrypt are granted only when set."
  type        = string
  default     = ""
}

variable "erasure_ledger_enabled" {
  description = "Enables exact-ARN permissions for atomic order/ledger transactions."
  type        = bool
  default     = false
}

variable "erasure_ledger_table_arn" {
  description = "Exact ARN of the independent erasure-ledger table."
  type        = string
  default     = ""
}

variable "erasure_ledger_hmac_secret_arn" {
  description = "Exact ARN of the separately managed HMAC key secret."
  type        = string
  default     = ""
}
