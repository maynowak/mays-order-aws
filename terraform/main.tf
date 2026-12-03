terraform {
  required_version = ">= 1.5.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = ">= 6.0"
    }
    time = {
      source  = "hashicorp/time"
      version = "~> 0.11"
    }
  }
}

# Identity / provenance (erste sichere Installations-Schicht, T013).
# Trennung gemäß architecture/installation-concept.md:
#   Project     = var.project_name      → KONFIGURIERBAR (Ressourcen-Namen + "Project"-Tag)
#   Maker       = local.maker           → UNVERÄNDERLICH (Original-/Provenance-Identität,
#                                         nur als "Maker"-Tag, NIE in Ressourcen-Namen)
#   Environment = local.environment     → Governance-Tag (Policy-Gate Pflichtfeld).
#                                         Entwicklungs-/Prototyp-Stand "Development";
#                                         "Production" ist vom Developer-Gate gesperrt.
#   ManagedBy / CreatedBy               → optionale Deployment-Metadaten via var.tags
#                                         (keine eigenen Variablen in dieser Schicht)
# `Maker` ist bewusst ein neutraler Projekt-Slug (kein Personen-Name) und lebt nur
# als Tag, damit eine spätere Umbenennung von `project_name` die Provenance nicht
# verliert. Siehe terraform/README.md §9.
locals {
  maker       = "Maymilly Nowak"
  environment = "Development"
}

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = merge(
      {
        "Project"     = var.project_name
        "Maker"       = local.maker
        "Environment" = local.environment
      },
      var.tags
    )
  }
}

# T011-02 — DynamoDB-Tabelle + GSI1
# Fachquelle: database/dynamodb-design.md, database/access-patterns.md, ADR-002, ADR-007

module "dynamodb" {
  source                 = "./modules/dynamodb"
  project_name           = var.project_name
  tags                   = var.tags
  erasure_ledger_enabled = var.erasure_ledger_enabled
}

# T011-03 — IAM: Lambda Execution Role (Least Privilege)
# Fachquelle: security/iam-design.md §2.1 (mit Code synchronisiert, MODULARIZATION-01-PHASE2)
# Bewusst NICHT erlaubt: dynamodb:Scan/BatchWriteItem/CreateTable, s3:*, iam:*.
# DeleteItem: Erasure-Funktion. SQS:SendMessage: OPTIONAL, count-gated nur mit Queue.

# P00-E — optional privacy secret container. No secret value/version is
# managed by Terraform; the operator provisions the value out-of-band.
module "privacy_secret" {
  source       = "./modules/privacy_secret"
  count        = var.privacy_secret_enabled ? 1 : 0
  project_name = var.project_name
  tags         = var.tags
  kms_key_arn  = var.privacy_kms_key_arn
}

module "iam" {
  source                         = "./modules/iam"
  project_name                   = var.project_name
  tags                           = var.tags
  dynamodb_table_arn             = module.dynamodb.table_arn
  dynamodb_gsi1_arn              = module.dynamodb.gsi1_arn
  dynamodb_gsi2_arn              = module.dynamodb.gsi2_arn
  dynamodb_gsi3_arn              = module.dynamodb.gsi3_arn
  erasure_ledger_enabled         = var.erasure_ledger_enabled
  erasure_ledger_table_arn       = module.dynamodb.erasure_ledger_table_arn
  erasure_ledger_hmac_secret_arn = var.erasure_ledger_hmac_secret_arn
  sqs_queue_arn                  = module.sqs.queue_arn
  # GAP-06: plan-bekanntes Gate (Root erzeugt die Queue immer). Der ARN oben
  # ist beim Fresh-Plan noch unbekannt und bleibt Policy-Resource.
  sqs_enabled = true

  # P00-E: count-gated exact Secrets Manager/KMS permissions.
  privacy_secret_enabled = var.privacy_secret_enabled
  privacy_secret_arn     = try(module.privacy_secret[0].arn, "")
  privacy_kms_key_arn    = var.privacy_kms_key_arn
}

# T011-04 — Lambda: Order Handler (Zip-Build, Python 3.14)
# Fachquelle: ADR-001 (Serverless), api/endpoints.md, database/access-patterns.md (AP1..AP4)
# Execution Role: module.iam.role_arn. Zip-Build reproduzierbar via lambda/ (python3 build_zip.py).
# Migration: nodejs22.x → python3.14 (feature/lambda-python-314). Handler "index.handler" gilt für Python (index.py am ZIP-Root).
# API-GW→Lambda Invoke-Permission folgt in T011-06 (HTTP API + Routen + Authorizer).

module "lambda" {
  source                 = "./modules/lambda"
  project_name           = var.project_name
  tags                   = var.tags
  iam_role_arn           = module.iam.role_arn
  dynamodb_table_name    = module.dynamodb.table_name
  queue_url              = module.sqs.queue_url
  additional_environment = var.additional_environment
  monitoring_enabled     = var.monitoring_enabled
  log_retention_days     = var.log_retention_days
  filename               = "${path.root}/../lambda/dist/lambda.zip"
  runtime                = "python3.14"

  # P00-E: only references, never a secret value.
  privacy_secret_enabled         = var.privacy_secret_enabled
  privacy_secret_id              = try(module.privacy_secret[0].arn, "")
  privacy_kms_key_arn            = var.privacy_kms_key_arn
  erasure_ledger_enabled         = var.erasure_ledger_enabled
  erasure_ledger_table_name      = module.dynamodb.erasure_ledger_table_name
  erasure_ledger_hmac_secret_arn = var.erasure_ledger_hmac_secret_arn
}

# T011-05 — Cognito: User Pool + App Client + Gruppe `staff`
# Fachquelle: security/authentication-decision.md (ADR-003), F002, security/iam-design.md
# Scope T011-05: nur Pool, Client, Gruppe. API Gateway / JWT-Authorizer / Lambda
# Invoke-Permission folgen in T011-06 (HTTP API + Routen + Authorizer).
# Kein user_pool_domain: Login via USER_PASSWORD_AUTH (kein Hosted-UI/OAuth-Redirect nötig,
# siehe terraform/README.md — Domain nur "falls nötig").

module "cognito" {
  source       = "./modules/cognito"
  project_name = var.project_name
  tags         = var.tags
}

# T011-06 — API Gateway HTTP API + Routen + JWT Authorizer
# Fachquelle: ADR-004 (HTTP API V2), api/endpoints.md, api/api-documentation.md,
# security/authentication-decision.md (JWT-Flow §3), security/iam-design.md §3.
# Scope: HTTP API + Stage, Lambda-Integration (Payload v2), vier dokumentierte
# Routen, JWT-Authorizer (Cognito), Lambda-Invoke-Permission.

module "api" {
  source                      = "./modules/api"
  project_name                = var.project_name
  tags                        = var.tags
  lambda_invoke_arn           = module.lambda.invoke_arn
  lambda_function_name        = module.lambda.function_name
  cognito_user_pool_endpoint  = module.cognito.user_pool_endpoint
  cognito_user_pool_client_id = module.cognito.user_pool_client_id
}

# DynamoDB-Beispiel-Daten-Seed (opt-in) — siehe docs/reports/DYNAMODB-SEED-DEMO-50.md
# Läuft NUR wenn var.seed_example_data = true. Trigger ist der SHA256 der
# Seed-Datei + Tabellenname: bei unveränderter Datei KEIN Re-Run bei jedem apply
# (der Importer selbst ist zusätzlich idempotent). Standardmäßig (count = 0)
# bleibt der Plan unverändert (kein Beispiel-Import).
resource "terraform_data" "seed_orders" {
  count = var.seed_example_data ? 1 : 0

  input = {
    seed_file_sha256 = filebase64sha256("${path.module}/../${var.seed_file_path}")
    table_name       = module.dynamodb.table_name
  }

  provisioner "local-exec" {
    command = "python3 ${path.module}/../scripts/seed_orders.py --table ${module.dynamodb.table_name} --file ${path.module}/../${var.seed_file_path}"
  }

  depends_on = [module.dynamodb]
}

# T011-11 — CloudWatch Monitoring (Dashboard + Alarme)
# Fachquelle: monitoring/monitoring-design.md, cost/cost-analysis.md §2
# Scope T011-11: Dashboard + 6 Alarme (API, Lambda, DynamoDB). Kein SNS, keine Log-Group.
# Log-Group ist im Lambda-Modul.

# T011 — CloudTrail Audit Layer (Account-Audit, KEINE Anwendungs-Business-Logik)
# Fachquelle: security/cloudtrail-design.md
# Scope: Trail (multi-region, Management Events Read+Write) + dedizierter S3-Bucket
# (SSE-S3 at rest, Public-Access-Block, CloudTrail-Bucket-Policy) + Log-Validierung.
# Kein Consumer-Modul → keine neuen Root-Inputs/-Outputs. Bewusst eigenes kleines
# Child-Modul (analog module.monitoring). CloudWatch bleibt getrennt für operational
# monitoring; CloudTrail ist der AWS-API-Audit-Trail.

module "cloudtrail" {
  source       = "./modules/cloudtrail"
  project_name = var.project_name
  tags         = var.tags
}

module "monitoring" {
  source                       = "./modules/monitoring"
  project_name                 = var.project_name
  tags                         = var.tags
  monitoring_enabled           = var.monitoring_enabled
  dashboard_enabled            = var.dashboard_enabled
  aws_region                   = var.aws_region
  alarm_period_seconds         = var.alarm_period_seconds
  alarm_evaluation_periods     = var.alarm_evaluation_periods
  api_5xx_threshold            = var.api_5xx_threshold
  api_4xx_threshold            = var.api_4xx_threshold
  lambda_error_threshold       = var.lambda_error_threshold
  lambda_duration_threshold_ms = var.lambda_duration_threshold_ms
  lambda_throttle_threshold    = var.lambda_throttle_threshold
  dynamodb_throttled_threshold = var.dynamodb_throttled_threshold

  # MO-RC4-P02I-B2: DLQ-Alarm
  dlq_name             = module.sqs.dlq_name
  lambda_function_name = module.lambda.function_name
  api_id               = module.api.api_id
  api_stage_name       = module.api.api_stage_name
  dynamodb_table_name  = module.dynamodb.table_name
}

# SQS Queue for async order processing
# This module will be imported to manage existing AWS resources
module "sqs" {
  source       = "./modules/sqs"
  project_name = var.project_name
  tags         = var.tags
  queue_name   = "${var.project_name}-orders-queue"

  # MO-RC4-P02C: DLQ + konfigurierbare Ablaufzeiten
  visibility_timeout_seconds    = var.sqs_visibility_timeout_seconds
  message_retention_seconds     = var.sqs_message_retention_seconds
  dlq_message_retention_seconds = var.sqs_dlq_message_retention_seconds
  max_receive_count             = var.sqs_max_receive_count
}

# SQS Worker Lambda - processes messages from SQS queue
# This module will be imported to manage existing AWS resources
module "sqs_worker" {
  source                    = "./modules/sqs-worker"
  project_name              = var.project_name
  tags                      = var.tags
  sqs_queue_arn             = module.sqs.queue_arn
  sqs_queue_name            = module.sqs.queue_name
  dynamodb_table_name       = module.dynamodb.table_name
  dynamodb_table_arn        = module.dynamodb.table_arn
  filename                  = "${path.root}/../lambda/dist/lambda.zip"
  monitoring_enabled        = var.monitoring_enabled
  log_retention_days        = var.log_retention_days
  lambda_execution_boundary = var.lambda_execution_boundary
}

# PENDING-Recovery (MO-RC4-P02F): ruft den bestehenden Handler periodisch auf.
# Opt-in (recovery_enabled=false), keine Ressource ohne Aktivierung.
module "recovery" {
  source       = "./modules/recovery"
  enabled      = var.recovery_enabled
  project_name = var.project_name
  tags         = var.tags
  function_arn = module.lambda.function_arn

  schedule_expression = var.recovery_schedule_expression
  window_minutes      = var.recovery_window_minutes
  min_age_seconds     = var.recovery_min_age_seconds
  limit               = var.recovery_limit
  lease_seconds       = var.recovery_lease_seconds

  # MO-RC4-P02I-B2: Processing-Recovery (separat, default aus).
  processing_enabled               = var.processing_recovery_enabled
  processing_schedule_expression   = var.processing_recovery_schedule_expression
  processing_limit                 = var.processing_recovery_limit
  processing_safety_margin_seconds = var.processing_recovery_safety_margin_seconds
}

# Cognito User Data Backup Storage (optional via var.enable_cognito_backup,
# Standard true = bisheriges Verhalten; moved-Block erhält bestehenden State).
module "cognito_backup" {
  count        = var.enable_cognito_backup ? 1 : 0
  source       = "./modules/cognito_backup"
  project_name = var.project_name
  environment  = "Development"
  tags         = var.tags
}

moved {
  from = module.cognito_backup
  to   = module.cognito_backup[0]
}

# Cognito Backup Automation (optional; niemals aktiv ohne Backup-Modul).
module "cognito_backup_automation" {
  count              = (var.enable_cognito_backup && var.enable_cognito_backup_automation) ? 1 : 0
  source             = "./modules/cognito_backup_automation"
  project_name       = var.project_name
  environment        = "Development"
  aws_region         = var.aws_region
  user_pool_id       = module.cognito.user_pool_id
  user_pool_name     = "${var.project_name}-users"
  bucket_name        = try(module.cognito_backup[0].bucket_name, "")
  bucket_arn         = try(module.cognito_backup[0].bucket_arn, null)
  tags               = var.tags
  notification_email = var.notification_email
}

moved {
  from = module.cognito_backup_automation
  to   = module.cognito_backup_automation[0]
}

module "agent_transport" {
  count  = var.enable_agent_transport ? 1 : 0
  source = "./modules/agent_transport"

  project_name                  = var.project_name
  tags                          = var.tags
  ris_result_producer_role_arns = var.ris_result_producer_role_arns
  lambda_execution_boundary     = var.lambda_execution_boundary == null ? "" : var.lambda_execution_boundary
  lambda_zip_path               = "${path.root}/../lambda/dist/lambda.zip"
  orders_table_name             = module.dynamodb.table_name
  orders_table_arn              = module.dynamodb.table_arn
}
