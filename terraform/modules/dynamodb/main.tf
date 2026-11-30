# T011-02 — DynamoDB-Tabelle + GSI1
# Fachquelle: database/dynamodb-design.md, database/access-patterns.md, ADR-002, ADR-007
#
# ⚠️ UPGRADE NOTE — DATA TRANSFORMATION REQUIRED
# Änderungen an bestehendem DynamoDB Datenmodell, Schema,
# Partition-/Sort-Key-Struktur oder inkompatiblen Attributmodellen
# können eine versionierte Datenmigration/Transformation erfordern.
# PITR/Backup schützt Daten vor Verlust, ersetzt aber keine
# Schema-/Datenmigration.
#
resource "aws_dynamodb_table" "orders" {
  name         = var.project_name
  billing_mode = "PAY_PER_REQUEST" # ADR-007: On-Demand
  hash_key     = "pk"
  range_key    = "sk"

  attribute {
    name = "pk"
    type = "S"
  }

  attribute {
    name = "sk"
    type = "S"
  }

  attribute {
    name = "gsi1pk"
    type = "S"
  }

  attribute {
    name = "gsi1sk"
    type = "S"
  }

  attribute {
    name = "gsi2pk"
    type = "S"
  }

  attribute {
    name = "gsi2sk"
    type = "S"
  }

  # MO-RC4-P02I-B2: Index fuer aktive Processing-Claims (KEYS_ONLY, keine PII).
  attribute {
    name = "gsi3pk"
    type = "S"
  }

  attribute {
    name = "gsi3sk"
    type = "S"
  }

  global_secondary_index {
    name               = "gsi1"
    projection_type    = "INCLUDE"
    non_key_attributes = ["orderId", "status", "customer", "totalAmount", "createdAt", "updatedAt"]

    key_schema {
      attribute_name = "gsi1pk"
      key_type       = "HASH"
    }

    key_schema {
      attribute_name = "gsi1sk"
      key_type       = "RANGE"
    }
  }

  global_secondary_index {
    name               = "gsi2"
    projection_type    = "INCLUDE"
    non_key_attributes = ["orderId", "subjectId", "version", "createdAt", "status", "updatedAt", "customer", "totalAmount", "currency"]

    key_schema {
      attribute_name = "gsi2pk"
      key_type       = "HASH"
    }

    key_schema {
      attribute_name = "gsi2sk"
      key_type       = "RANGE"
    }
  }

  # Nur aktive Claims: Attribute werden beim Claim gesetzt und bei
  # Completion/Release entfernt (siehe sqs_handler). KEYS_ONLY -> keine
  # personenbezogenen Daten im Index; Details per GetItem.
  global_secondary_index {
    name            = "gsi3"
    projection_type = "KEYS_ONLY"

    key_schema {
      attribute_name = "gsi3pk"
      key_type       = "HASH"
    }

    key_schema {
      attribute_name = "gsi3sk"
      key_type       = "RANGE"
    }
  }

  point_in_time_recovery {
    enabled = true
  }

  tags = merge({ "Project" = var.project_name }, var.tags)
}

# Independent event ledger. Disabled by default; enable only after owner/legal
# approval of retention and key lifecycle. The ledger has no TTL by design.
resource "aws_dynamodb_table" "erasure_ledger" {
  count        = var.erasure_ledger_enabled ? 1 : 0
  name         = "${var.project_name}-erasure-ledger"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "pk"
  range_key    = "sk"

  attribute {
    name = "pk"
    type = "S"
  }

  attribute {
    name = "sk"
    type = "S"
  }

  point_in_time_recovery {
    enabled = true
  }

  server_side_encryption {
    enabled = true
  }

  lifecycle {
    prevent_destroy = true
  }

  tags = merge({ "Project" = var.project_name, "DataClass" = "ErasureLedger" }, var.tags)
}
