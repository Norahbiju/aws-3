output "application_url" {
  description = "Public URL of the retail application."
  value       = module.serverless_retail.application_url
}

output "github_actions_role_arn" {
  description = "Set this value as the repository variable AWS_ROLE_ARN after the bootstrap run."
  value       = module.serverless_retail.github_actions_role_arn
}

output "lambda_function_name" {
  value = module.serverless_retail.lambda_function_name
}

