# T011-02 — DynamoDB-Outputs
output "table_name" {
  description = "Name der DynamoDB-Tabelle fuer May's Orders."
  value       = aws_dynamodb_table.orders.name
}

output "table_arn" {
  description = "ARN der DynamoDB-Tabelle fuer May's Orders."
  value       = aws_dynamodb_table.orders.arn
}

output "erasure_ledger_table_name" {
  description = "Independent erasure ledger table name, empty while the feature gate is disabled."
  value       = try(aws_dynamodb_table.erasure_ledger[0].name, "")
}

output "erasure_ledger_table_arn" {
  description = "Independent erasure ledger table ARN, empty while the feature gate is disabled."
  value       = try(aws_dynamodb_table.erasure_ledger[0].arn, "")
}

output "table_stream_arn" {
  description = "ARN des DynamoDB-Streams (falls aktiviert)."
  value       = aws_dynamodb_table.orders.stream_arn
}

output "gsi1_name" {
  description = "Name des Global Secondary Index (GSI1)."
  value       = "gsi1"
}

output "gsi1_arn" {
  description = "ARN des Global Secondary Index (GSI1)."
  value       = "${aws_dynamodb_table.orders.arn}/index/gsi1"
}

output "gsi2_name" {
  description = "Name des Global Secondary Index (GSI2)."
  value       = "gsi2"
}

output "gsi2_arn" {
  description = "ARN des Global Secondary Index (GSI2)."
  value       = "${aws_dynamodb_table.orders.arn}/index/gsi2"
}

output "gsi3_name" {
  description = "Name des Global Secondary Index (GSI3, aktive Processing-Claims)."
  value       = "gsi3"
}

output "gsi3_arn" {
  description = "ARN des Global Secondary Index (GSI3)."
  value       = "${aws_dynamodb_table.orders.arn}/index/gsi3"
}
