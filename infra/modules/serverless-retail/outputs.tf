output "application_url" {
  value = aws_apigatewayv2_api.app.api_endpoint
}

output "github_actions_role_arn" {
  value = aws_iam_role.github_actions.arn
}

output "lambda_function_name" {
  value = aws_lambda_function.app.function_name
}
