output "bucket_id" {
  description = "Name (ID) of the provisioned S3 bucket."
  value       = aws_s3_bucket.this.id
}

output "bucket_arn" {
  description = "ARN of the provisioned S3 bucket."
  value       = aws_s3_bucket.this.arn
}

output "bucket_domain_name" {
  description = "Regional domain name of the S3 bucket."
  value       = aws_s3_bucket.this.bucket_regional_domain_name
}

output "applied_tags" {
  description = "Complete tag map applied to the bucket."
  value       = local.common_tags
}
